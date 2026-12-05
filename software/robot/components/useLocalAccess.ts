"use client";
import { useCallback, useEffect, useState } from "react";

type Access = {
  ready: boolean;
  authenticated: boolean;
  required: boolean;
  error: string | null;
  mode?: "local" | "tailscale";
  version: number;
  pending?: boolean;
};
let version = 0;
let bootstrap: Promise<Access> | undefined;
let shared: Access | undefined;
let channel: BroadcastChannel | undefined;
let signedOut = false;
let mutationPending = false;
let runtimeReady = false;
const SIGNED_OUT_KEY = "robot-owner-signed-out";
const initial = (): Access => ({
  ready: false,
  authenticated: false,
  required: true,
  error: null,
  version,
});
function publish(value: Access) {
  if (value.version !== version) return;
  shared = value;
  bootstrap = Promise.resolve(value);
  window.dispatchEvent(
    new CustomEvent("robot-access-changed", { detail: value }),
  );
}
function hideSession() {
  version++;
  signedOut = true;
  try {
    localStorage.setItem(SIGNED_OUT_KEY, "1");
  } catch {}
  publish({
    ...initial(),
    mode:
      shared?.mode ??
      (location.hostname.endsWith(".ts.net") ? "tailscale" : "local"),
    ready: true,
    authenticated: false,
    version,
  });
}
function crossTab() {
  if (runtimeReady) return;
  runtimeReady = true;
  try {
    if (localStorage.getItem(SIGNED_OUT_KEY) === "1") hideSession();
  } catch {}
  window.addEventListener("storage", (event) => {
    if (event.key === SIGNED_OUT_KEY && event.newValue === "1") hideSession();
  });
  if (typeof BroadcastChannel !== "undefined") {
    channel = new BroadcastChannel("wooden-robot-owner-access");
    channel.onmessage = (event) => {
      if (event.data === "sign-out") hideSession();
    };
  }
}
async function checkAccess(
  pair = false,
  sessionChange = false,
): Promise<Access> {
  const started = version;
  try {
    const params = new URLSearchParams(location.hash.slice(1));
    const token = pair ? params.get("pair") : null;
    if (!token && !sessionChange && (signedOut || mutationPending))
      return shared ?? { ...initial(), ready: true };
    if (token)
      history.replaceState(null, "", location.pathname + location.search);
    const response = await fetch(
      "/api/local-access",
      token
        ? {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ token }),
          }
        : { cache: "no-store", signal: AbortSignal.timeout(5000) },
    );
    const data = await response.json();
    if (!response.ok)
      throw new Error(data.error || "Owner access is unavailable.");
    if (token && data.authenticated && started === version) {
      signedOut = false;
      try {
        localStorage.removeItem(SIGNED_OUT_KEY);
      } catch {}
    }
    return {
      ready: true,
      required: data.required,
      authenticated: data.authenticated,
      mode: data.mode,
      version: started,
      error:
        data.authenticated || data.mode === "tailscale"
          ? null
          : "Open Robot Controls.url on this PC to pair this browser, or restart the robot face.",
    };
  } catch (error) {
    return {
      ready: true,
      required: true,
      authenticated: false,
      version: started,
      error:
        error instanceof Error ? error.message : "Owner access is unavailable.",
    };
  }
}

export function useLocalAccess() {
  const [access, setAccess] = useState<Access>(initial);
  useEffect(() => {
    let alive = true;
    crossTab();
    const accept = (value: Access) => {
      if (alive && value.version === version) {
        shared = value;
        setAccess(value);
      }
    };
    const changed = (event: Event) =>
      accept((event as CustomEvent<Access>).detail);
    window.addEventListener("robot-access-changed", changed);
    if (new URLSearchParams(location.hash.slice(1)).has("pair"))
      bootstrap = checkAccess(true);
    else bootstrap ??= checkAccess(true);
    void bootstrap.then(accept);
    const refresh = () => void checkAccess().then(accept);
    const timer = setInterval(refresh, 60000);
    window.addEventListener("focus", refresh);
    const pairChanged = () => {
      if (
        !mutationPending &&
        new URLSearchParams(location.hash.slice(1)).has("pair")
      ) {
        version++;
        bootstrap = checkAccess(true);
        void bootstrap.then(publish);
      }
    };
    window.addEventListener("hashchange", pairChanged);
    return () => {
      alive = false;
      clearInterval(timer);
      window.removeEventListener("focus", refresh);
      window.removeEventListener("hashchange", pairChanged);
      window.removeEventListener("robot-access-changed", changed);
    };
  }, []);
  const refresh = useCallback(async () => {
    const next = await checkAccess();
    if (next.version === version) publish(next);
    return next;
  }, []);
  const changeSession = useCallback(async (method: "POST" | "DELETE") => {
    if (mutationPending) return;
    mutationPending = true;
    if (method === "DELETE") {
      hideSession();
      channel?.postMessage("sign-out");
    } else version++;
    const started = version;
    publish({
      ...initial(),
      mode: shared?.mode,
      ready: true,
      pending: true,
      version: started,
    });
    try {
      const response = await fetch("/api/local-access", {
        method,
        headers: { "Content-Type": "application/json" },
        signal: AbortSignal.timeout(15000),
        ...(method === "POST"
          ? { body: JSON.stringify({ signIn: true }) }
          : {}),
      });
      const result = await response.json();
      if (!response.ok)
        throw new Error(result.error || "Sign-in could not be completed.");
      if (started !== version) return;
      if (method === "DELETE") {
        publish({
          ...initial(),
          ready: true,
          mode: result.mode,
          version: started,
        });
      } else {
        const next = await checkAccess(false, true);
        if (started !== version) return;
        signedOut = !next.authenticated;
        if (!signedOut) {
          try {
            localStorage.removeItem(SIGNED_OUT_KEY);
          } catch {}
        }
        publish(next);
      }
    } catch (error) {
      if (started === version)
        publish({
          ...shared,
          ...initial(),
          ready: true,
          authenticated: false,
          version,
          error:
            method === "DELETE"
              ? "Sign-out could not be confirmed. Close this browser and retry from your paired controls."
              : error instanceof Error
                ? error.message
                : "Sign-in is unavailable.",
        });
    } finally {
      mutationPending = false;
    }
  }, []);
  const invalidate = useCallback(() => {
    hideSession();
    channel?.postMessage("sign-out");
  }, []);
  const isCurrent = useCallback(
    (expected: number) =>
      expected === version &&
      !signedOut &&
      !mutationPending &&
      shared?.authenticated === true,
    [],
  );
  return {
    ...access,
    refresh,
    invalidate,
    isCurrent,
    signIn: () => changeSession("POST"),
    signOut: () => changeSession("DELETE"),
  };
}
