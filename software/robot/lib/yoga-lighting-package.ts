import { spawn } from "node:child_process";
import { readFile } from "node:fs/promises";
import path from "node:path";

export const LIGHTING_EXECUTABLE = "RobotYogaLighting.exe";
export const LIGHTING_APPLICATION_ID = "LightHelper";
const WINDOWS_POWERSHELL =
  "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe";

export type LightingIdentity = {
  packageName: string;
  publisher: string;
  packageFamilyName: string;
  applicationId: typeof LIGHTING_APPLICATION_ID;
  executable: typeof LIGHTING_EXECUTABLE;
  version: string;
};
export type LightingResolution =
  | { state: "resolved"; executable: string }
  | { state: "not-installed" | "identity-required" | "error" };

export function parseLightingIdentity(value: unknown): LightingIdentity | null {
  if (!value || typeof value !== "object") return null;
  const v = value as Record<string, unknown>;
  if (
    typeof v.packageName !== "string" ||
    !/^[A-Za-z0-9][A-Za-z0-9.-]{2,49}$/.test(v.packageName) ||
    typeof v.publisher !== "string" ||
    !/^CN=[A-Za-z0-9 -]{1,200}$/.test(v.publisher) ||
    typeof v.packageFamilyName !== "string" ||
    !v.packageFamilyName.startsWith(`${v.packageName}_`) ||
    !/^[a-z0-9]{13}$/.test(
      v.packageFamilyName.slice(v.packageName.length + 1),
    ) ||
    v.applicationId !== LIGHTING_APPLICATION_ID ||
    v.executable !== LIGHTING_EXECUTABLE ||
    typeof v.version !== "string" ||
    !/^\d{1,5}(?:\.\d{1,5}){3}$/.test(v.version) ||
    v.version.split(".").some((part) => Number(part) > 65535)
  )
    return null;
  return {
    packageName: v.packageName,
    publisher: v.publisher,
    packageFamilyName: v.packageFamilyName,
    applicationId: LIGHTING_APPLICATION_ID,
    executable: LIGHTING_EXECUTABLE,
    version: v.version,
  };
}

// No values are interpolated into this command. The public identity is JSON on
// stdin; it is data for the package cmdlets, never PowerShell source. This only
// inspects the current user's package registration and manifest, not hardware.
const PACKAGE_QUERY = String.raw`
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$WarningPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$identity = [Console]::In.ReadLine() | ConvertFrom-Json
$packages = @(Get-AppxPackage -Name $identity.packageName -PackageTypeFilter Main | Where-Object { $_.Name -ceq $identity.packageName })
$records = @()
foreach ($package in $packages) {
  $manifest = Get-AppxPackageManifest -Package $package.PackageFullName
  $apps = @($manifest.Package.Applications.Application | Where-Object { $_.Id -ceq $identity.applicationId })
  $app = if ($apps.Count -eq 1) { $apps[0] } else { $null }
  $aliases = @()
  $lighting = @()
  if ($app) {
    $aliases = @($app.SelectNodes(".//*[local-name()='Extension' and @Category='windows.appExecutionAlias']/*[local-name()='AppExecutionAlias']/*[local-name()='ExecutionAlias' and @Alias='RobotYogaLighting.exe']"))
    $lighting = @($app.SelectNodes(".//*[local-name()='AppExtension' and @Name='com.microsoft.windows.lighting']"))
  }
  $aliasNode = if ($aliases.Count -eq 1) { $aliases[0] } else { $null }
  $aliasExtension = if ($aliasNode) { $aliasNode.ParentNode.ParentNode } else { $null }
  $external = @($manifest.SelectNodes("//*[local-name()='AllowExternalContent']") | Where-Object { $_.InnerText -ne 'false' })
  $localData = [Environment]::GetFolderPath('LocalApplicationData')
  $aliasPath = Join-Path (Join-Path (Join-Path $localData 'Microsoft\WindowsApps') $package.PackageFamilyName) 'RobotYogaLighting.exe'
  $alias = Get-Item -LiteralPath $aliasPath -Force -ErrorAction SilentlyContinue
  $records += [ordered]@{
    name = [string]$package.Name
    publisher = [string]$package.Publisher
    family = [string]$package.PackageFamilyName
    fullName = [string]$package.PackageFullName
    version = [string]$package.Version
    architecture = [string]$package.Architecture
    signatureKind = [string]$package.SignatureKind
    status = [string]$package.Status
    development = [bool]$package.IsDevelopmentMode
    framework = [bool]$package.IsFramework
    resource = [bool]$package.IsResourcePackage
    partiallyStaged = [bool]$package.IsPartiallyStaged
    installLocation = [string]$package.InstallLocation
    manifestName = [string]$manifest.Package.Identity.Name
    manifestPublisher = [string]$manifest.Package.Identity.Publisher
    manifestVersion = [string]$manifest.Package.Identity.Version
    applicationCount = $apps.Count
    applicationId = [string]$app.Id
    executable = [string]$app.Executable
    entryPoint = [string]$app.EntryPoint
    runtimeBehavior = $(if ($app) { $app.GetAttribute('RuntimeBehavior', 'http://schemas.microsoft.com/appx/manifest/uap/windows10/10') } else { '' })
    trustLevel = $(if ($app) { $app.GetAttribute('TrustLevel', 'http://schemas.microsoft.com/appx/manifest/uap/windows10/10') } else { '' })
    aliasCount = $aliases.Count
    aliasExecutable = [string]$aliasExtension.Executable
    aliasEntryPoint = [string]$aliasExtension.EntryPoint
    aliasSubsystem = $(if ($aliasNode) { $aliasNode.ParentNode.GetAttribute('Subsystem', 'http://schemas.microsoft.com/appx/manifest/uap/windows10/10') } else { '' })
    lightingExtensionCount = $lighting.Count
    externalContent = ($external.Count -ne 0)
    localData = $localData
    aliasExists = ($null -ne $alias)
    aliasIsReparsePoint = ($null -ne $alias -and ($alias.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)
  }
}
ConvertTo-Json -InputObject ([ordered]@{ packages = $records }) -Depth 4 -Compress
`;

export function queryLightingPackage(
  identity: LightingIdentity,
  signal: AbortSignal,
  run = spawn,
): Promise<unknown> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) return reject(new Error("Package lookup cancelled"));
    let settled = false;
    let output = "";
    let child: ReturnType<typeof spawn>;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const finish = (value?: unknown, failed = false) => {
      if (settled) return;
      settled = true;
      if (timer) clearTimeout(timer);
      signal.removeEventListener("abort", abort);
      child?.stdout?.destroy();
      child?.stdin?.destroy();
      child?.kill();
      if (failed)
        reject(new Error("Unable to verify installed lighting package"));
      else resolve(value);
    };
    const abort = () => finish(undefined, true);
    try {
      child = run(
        WINDOWS_POWERSHELL,
        ["-NoLogo", "-NoProfile", "-NonInteractive", "-Command", PACKAGE_QUERY],
        {
          windowsHide: true,
          stdio: ["pipe", "pipe", "ignore"],
          env: {
            NODE_ENV: "production",
            SystemRoot: "C:\\Windows",
            WINDIR: "C:\\Windows",
          },
        },
      );
      child.stdout?.setEncoding("utf8");
      child.stdout?.on("data", (chunk: string) => {
        output += chunk;
        if (output.length > 16_384) finish(undefined, true);
      });
      child.on("error", abort);
      child.stdin?.on("error", abort);
      child.on("close", (code) => {
        if (code !== 0) return finish(undefined, true);
        try {
          finish(JSON.parse(output.replace(/^\uFEFF/, "")));
        } catch {
          finish(undefined, true);
        }
      });
      timer = setTimeout(abort, 3000);
      timer.unref();
      signal.addEventListener("abort", abort, { once: true });
      if (signal.aborted) return abort();
      child.stdin?.end(`${JSON.stringify(identity)}\n`);
    } catch {
      finish(undefined, true);
    }
  });
}

function localAbsolute(value: unknown): value is string {
  return (
    typeof value === "string" &&
    /^[A-Za-z]:\\/.test(value) &&
    !/[\x00-\x1f<>|"?*]/.test(value) &&
    !value.slice(2).includes(":") &&
    path.win32.normalize(value) === value &&
    !value.endsWith("\\")
  );
}

export function validateLightingPackage(
  identity: LightingIdentity,
  value: unknown,
): LightingResolution {
  if (!value || typeof value !== "object") return { state: "error" };
  const packages = (value as { packages?: unknown }).packages;
  if (!Array.isArray(packages)) return { state: "error" };
  if (!packages.length) return { state: "not-installed" };
  if (packages.length !== 1 || !packages[0] || typeof packages[0] !== "object")
    return { state: "identity-required" };
  const p = packages[0] as Record<string, unknown>;
  const publisherId = identity.packageFamilyName.slice(
    identity.packageName.length + 1,
  );
  const fullName = `${identity.packageName}_${identity.version}_x64__${publisherId}`;
  if (
    p.name !== identity.packageName ||
    p.publisher !== identity.publisher ||
    p.family !== identity.packageFamilyName ||
    p.fullName !== fullName ||
    p.version !== identity.version ||
    p.architecture !== "X64" ||
    !["Store", "Developer", "Enterprise"].includes(p.signatureKind as string) ||
    p.status !== "Ok" ||
    p.development !== false ||
    p.framework !== false ||
    p.resource !== false ||
    p.partiallyStaged !== false ||
    p.externalContent !== false ||
    p.manifestName !== identity.packageName ||
    p.manifestPublisher !== identity.publisher ||
    p.manifestVersion !== identity.version ||
    p.applicationCount !== 1 ||
    p.applicationId !== LIGHTING_APPLICATION_ID ||
    p.executable !== LIGHTING_EXECUTABLE ||
    (p.entryPoint !== "" && p.entryPoint !== "Windows.FullTrustApplication") ||
    p.runtimeBehavior !== "packagedClassicApp" ||
    p.trustLevel !== "mediumIL" ||
    p.aliasCount !== 1 ||
    p.aliasExecutable !== LIGHTING_EXECUTABLE ||
    p.aliasEntryPoint !== "Windows.FullTrustApplication" ||
    p.aliasSubsystem !== "console" ||
    p.lightingExtensionCount !== 1 ||
    p.aliasExists !== true ||
    p.aliasIsReparsePoint !== true ||
    !localAbsolute(p.installLocation) ||
    !localAbsolute(p.localData)
  )
    return { state: "identity-required" };
  // Full packages only. Never run an executable from a sparse external folder.
  const parent = path.win32.dirname(p.installLocation);
  if (
    path.win32.basename(p.installLocation) !== fullName ||
    !/^[A-Za-z]:\\(?:Program Files\\)?WindowsApps$/i.test(parent)
  )
    return { state: "identity-required" };
  // Microsoft documents package-specific aliases for CreateProcess activation;
  // unlike a global alias, another package's same alias cannot win resolution.
  // https://github.com/microsoft/WindowsAppSDK/discussions/2747
  // Alias activation preserves package identity and inherited stdin/stdout:
  // https://learn.microsoft.com/windows/apps/dev-tools/winapp-cli/guides/dotnet
  return {
    state: "resolved",
    executable: path.win32.join(
      p.localData,
      "Microsoft",
      "WindowsApps",
      identity.packageFamilyName,
      LIGHTING_EXECUTABLE,
    ),
  };
}

export async function resolveInstalledYogaLighting(
  signal: AbortSignal,
  readIdentity: () => Promise<unknown> = async () =>
    JSON.parse(
      await readFile(
        path.join(
          process.cwd(),
          "native",
          "yoga-lighting",
          "store-identity.json",
        ),
        "utf8",
      ),
    ),
  query = queryLightingPackage,
): Promise<LightingResolution> {
  let identity: LightingIdentity | null;
  try {
    identity = parseLightingIdentity(await readIdentity());
  } catch {
    return { state: "identity-required" };
  }
  if (!identity) return { state: "identity-required" };
  if (signal.aborted) return { state: "error" };
  try {
    return validateLightingPackage(identity, await query(identity, signal));
  } catch {
    return { state: "error" };
  }
}
