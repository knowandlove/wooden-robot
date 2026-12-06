import assert from "node:assert/strict";
import { spawn, type ChildProcess } from "node:child_process";
import { EventEmitter } from "node:events";
import { readFileSync } from "node:fs";
import { PassThrough } from "node:stream";
import { test } from "node:test";
import {
  parseLightingIdentity,
  queryLightingPackage,
  resolveInstalledYogaLighting,
  validateLightingPackage,
} from "../lib/yoga-lighting-package";

// Synthetic registration and process data only; no helper or package is run.
const identity = parseLightingIdentity({
  packageName: "jamilack.RobotYogaLighting",
  publisher: "CN=E1721C7A-A0D9-415B-942A-1CB9EED68876",
  packageFamilyName: "jamilack.RobotYogaLighting_n3nvykww8j8dj",
  applicationId: "LightHelper",
  executable: "RobotYogaLighting.exe",
  version: "0.1.0.0",
})!;
const fullName = "jamilack.RobotYogaLighting_0.1.0.0_x64__n3nvykww8j8dj";
const record = {
  name: identity.packageName,
  publisher: identity.publisher,
  family: identity.packageFamilyName,
  fullName,
  version: identity.version,
  architecture: "X64",
  signatureKind: "Store",
  status: "Ok",
  development: false,
  framework: false,
  resource: false,
  partiallyStaged: false,
  installLocation: `C:\\Program Files\\WindowsApps\\${fullName}`,
  manifestName: identity.packageName,
  manifestPublisher: identity.publisher,
  manifestVersion: identity.version,
  applicationCount: 1,
  applicationId: "LightHelper",
  executable: "RobotYogaLighting.exe",
  entryPoint: "",
  runtimeBehavior: "packagedClassicApp",
  trustLevel: "mediumIL",
  aliasCount: 1,
  aliasExecutable: "RobotYogaLighting.exe",
  aliasEntryPoint: "Windows.FullTrustApplication",
  aliasSubsystem: "console",
  lightingExtensionCount: 1,
  externalContent: false,
  localData: "C:\\Users\\Fixture\\AppData\\Local",
  aliasExists: true,
  aliasIsReparsePoint: true,
};

test("identity accepts public Store metadata but never a custom executable or command", () => {
  assert.ok(identity);
  for (const change of [
    { packageName: "package'; Invoke-Expression 'bad" },
    { packageName: "package*" },
    { packageFamilyName: "other_n3nvykww8j8dj" },
    { publisher: "CN=test\ncommand" },
    { applicationId: "AnotherApp" },
    { executable: "..\\helper.exe" },
    { executable: "C:\\untrusted.exe" },
    { version: "65536.0.0.0" },
  ])
    assert.equal(parseLightingIdentity({ ...identity, ...change }), null);
});

test("only the exact healthy signed main package resolves to its package-specific alias", () => {
  assert.deepEqual(validateLightingPackage(identity, { packages: [record] }), {
    state: "resolved",
    executable: `C:\\Users\\Fixture\\AppData\\Local\\Microsoft\\WindowsApps\\${identity.packageFamilyName}\\RobotYogaLighting.exe`,
  });
  assert.deepEqual(validateLightingPackage(identity, { packages: [] }), {
    state: "not-installed",
  });
  assert.deepEqual(
    validateLightingPackage(identity, { packages: [record, record] }),
    { state: "identity-required" },
  );
  for (const signatureKind of ["Developer", "Enterprise"])
    assert.equal(
      validateLightingPackage(identity, {
        packages: [{ ...record, signatureKind }],
      }).state,
      "resolved",
      "Windows decides signed-package trust, including certification packages",
    );
  for (const data of [null, "not metadata", {}, { packages: null }])
    assert.deepEqual(validateLightingPackage(identity, data), {
      state: "error",
    });
});

test("wrong identity, dev/sparse packages and escaped paths cannot select a launch target", () => {
  for (const change of [
    { name: "OtherPackage" },
    { publisher: "CN=OtherPublisher" },
    { family: "other_n3nvykww8j8dj" },
    { fullName: "different" },
    { version: "0.2.0.0" },
    { architecture: "X86" },
    { signatureKind: "None" },
    { signatureKind: "System" },
    { status: "Modified" },
    { development: true },
    { framework: true },
    { resource: true },
    { partiallyStaged: true },
    { externalContent: true },
    { manifestName: "OtherPackage" },
    { manifestPublisher: "CN=Other" },
    { manifestVersion: "0.2.0.0" },
    { applicationCount: 2 },
    { applicationId: "OtherApp" },
    { executable: "other.exe" },
    { entryPoint: "Other.EntryPoint" },
    { runtimeBehavior: "windowsApp" },
    { trustLevel: "appContainer" },
    { aliasCount: 0 },
    { aliasExecutable: "Other.exe" },
    { aliasEntryPoint: "Other.EntryPoint" },
    { aliasSubsystem: "windows" },
    { lightingExtensionCount: 0 },
    { aliasExists: false },
    { aliasIsReparsePoint: false },
    { installLocation: `C:\\private\\${fullName}` },
    { installLocation: `\\\\server\\WindowsApps\\${fullName}` },
    { installLocation: `C:\\Program Files\\WindowsApps\\..\\${fullName}` },
    { localData: "\\\\server\\share" },
    { localData: "C:\\Fixture\\..\\Elsewhere" },
    { localData: "C:\\Fixture:stream" },
  ])
    assert.deepEqual(
      validateLightingPackage(identity, {
        packages: [{ ...record, ...change }],
      }),
      { state: "identity-required" },
      JSON.stringify(change),
    );
  // A second configured MSIX volume is allowed; user-writable external content is not.
  assert.equal(
    validateLightingPackage(identity, {
      packages: [
        { ...record, installLocation: `D:\\WindowsApps\\${fullName}` },
      ],
    }).state,
    "resolved",
  );
});

test("missing identity and cancelled discovery never inspect packages; lookup errors are sanitized", async () => {
  let queries = 0;
  const query = async () => {
    queries++;
    return { packages: [] };
  };
  const controller = new AbortController();
  for (const value of [null, {}, { ...identity, executable: "other.exe" }])
    assert.deepEqual(
      await resolveInstalledYogaLighting(
        controller.signal,
        async () => value,
        query,
      ),
      { state: "identity-required" },
    );
  assert.equal(queries, 0);
  controller.abort();
  assert.deepEqual(
    await resolveInstalledYogaLighting(
      controller.signal,
      async () => identity,
      query,
    ),
    { state: "error" },
  );
  assert.equal(queries, 0);
  assert.deepEqual(
    await resolveInstalledYogaLighting(
      new AbortController().signal,
      async () => identity,
      async () => {
        throw new Error("private native path");
      },
    ),
    { state: "error" },
  );
});

function queryHarness() {
  const child = new EventEmitter() as ChildProcess;
  const input = new PassThrough();
  const output = new PassThrough();
  let stdin = "";
  let kills = 0;
  let call:
    | { executable: string; args: string[]; options: Record<string, unknown> }
    | undefined;
  input.on("data", (chunk) => {
    stdin += chunk.toString();
  });
  child.stdin = input;
  child.stdout = output;
  child.kill = () => {
    kills++;
    return true;
  };
  const run = ((
    executable: string,
    args: string[],
    options: Record<string, unknown>,
  ) => {
    call = { executable, args, options };
    return child;
  }) as unknown as typeof spawn;
  const controller = new AbortController();
  return {
    child,
    input,
    output,
    controller,
    run,
    call: () => call!,
    stdin: () => stdin,
    kills: () => kills,
  };
}

test("registration query is bounded, read-only and sends identity as stdin data with no inherited secrets", async () => {
  const f = queryHarness();
  const result = queryLightingPackage(identity, f.controller.signal, f.run);
  const call = f.call();
  assert.equal(
    call.executable,
    "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe",
  );
  assert.deepEqual(call.args.slice(0, 4), [
    "-NoLogo",
    "-NoProfile",
    "-NonInteractive",
    "-Command",
  ]);
  assert.doesNotMatch(
    call.args.join(" "),
    /ExecutionPolicy|Set-ExecutionPolicy|Add-Appx|AllUsers|jamilack|Invoke-Expression/,
  );
  assert.match(call.args.at(-1)!, /Get-AppxPackage/);
  assert.deepEqual(JSON.parse(f.stdin()), identity);
  assert.deepEqual(call.options.env, {
    NODE_ENV: "production",
    SystemRoot: "C:\\Windows",
    WINDIR: "C:\\Windows",
  });
  assert.equal(call.options.windowsHide, true);
  assert.deepEqual(call.options.stdio, ["pipe", "pipe", "ignore"]);
  f.output.emit("data", '{"packages":[]}');
  f.child.emit("close", 0);
  assert.deepEqual(await result, { packages: [] });
  assert.equal(f.output.destroyed, true);
  assert.equal(f.input.destroyed, true);
});

test("metadata query cancellation, timeout, errors and oversized output clean up without returning private text", async (context) => {
  context.mock.timers.enable({ apis: ["setTimeout"] });
  for (const reason of [
    "abort",
    "timeout",
    "error",
    "exit",
    "malformed",
    "oversized",
  ] as const) {
    const f = queryHarness();
    const result = queryLightingPackage(identity, f.controller.signal, f.run);
    const rejected = assert.rejects(result, (error: Error) => {
      assert.doesNotMatch(error.message, /private|native failure/);
      return true;
    });
    if (reason === "abort") f.controller.abort();
    if (reason === "timeout") context.mock.timers.tick(3001);
    if (reason === "error")
      f.child.emit("error", new Error("private native failure"));
    if (reason === "exit") f.child.emit("close", 1);
    if (reason === "malformed") {
      f.output.emit("data", "private text");
      f.child.emit("close", 0);
    }
    if (reason === "oversized") f.output.emit("data", "x".repeat(16_385));
    await rejected;
    assert.equal(f.kills(), 1);
    assert.equal(f.output.destroyed, true);
    assert.equal(f.input.destroyed, true);
  }
});

test(
  "package metadata extraction accepts the actual modern application manifest",
  { skip: process.platform !== "win32" },
  async () => {
    // Run only the metadata extractor against synthetic PowerShell cmdlets. No
    // installed-package query, native helper, sensor, or lighting API is invoked.
    const fixture = Buffer.from(
      JSON.stringify({
        manifest: readFileSync(
          new URL("../native/yoga-lighting/AppxManifest.xml", import.meta.url),
          "utf8",
        ),
        identity,
        package: {
          Name: record.name,
          Publisher: record.publisher,
          PackageFamilyName: record.family,
          PackageFullName: record.fullName,
          Version: record.version,
          Architecture: record.architecture,
          SignatureKind: record.signatureKind,
          Status: record.status,
          IsDevelopmentMode: false,
          IsFramework: false,
          IsResourcePackage: false,
          IsPartiallyStaged: false,
          InstallLocation: record.installLocation,
        },
      }),
      "utf8",
    ).toString("base64");
    const prefix = `
$script:LightingFixture = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('${fixture}')) | ConvertFrom-Json
function Get-AppxPackage { param($Name, $PackageTypeFilter) $script:LightingFixture.package }
function Get-AppxPackageManifest {
  param($Package)
  [xml]$document = $script:LightingFixture.manifest
  $document.Package.Identity.SetAttribute('Name', $script:LightingFixture.identity.packageName)
  $document.Package.Identity.SetAttribute('Publisher', $script:LightingFixture.identity.publisher)
  $document.Package.Identity.SetAttribute('Version', $script:LightingFixture.identity.version)
  return $document
}
function Get-Item { param($LiteralPath, [switch]$Force, $ErrorAction) [pscustomobject]@{ Attributes = [IO.FileAttributes]::ReparsePoint } }
`;
    const run = ((executable: string, args: string[], options: object) =>
      spawn(
        executable,
        [...args.slice(0, -1), prefix + args.at(-1)],
        options,
      )) as typeof spawn;
    const metadata = await queryLightingPackage(
      identity,
      new AbortController().signal,
      run,
    );
    assert.equal(validateLightingPackage(identity, metadata).state, "resolved");
  },
);
