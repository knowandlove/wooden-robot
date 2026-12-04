"use client";
import { useEffect, useState } from "react";
type Access = {
  ready: boolean;
  authenticated: boolean;
  required: boolean;
  error: string | null;
};
let bootstrap: Promise<Access> | undefined;
async function checkAccess(pair = false): Promise<Access> {
  try {
    const params = new URLSearchParams(location.hash.slice(1));
    const token = pair ? params.get("pair") : null;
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
        : { cache: "no-store" },
    );
    const data = await response.json();
    if (!response.ok)
      throw new Error(data.error || "Local pairing is unavailable.");
    return {
      ready: true,
      required: data.required,
      authenticated: data.authenticated,
      error: data.authenticated
        ? null
        : "Open Robot Controls.url on this PC to pair this browser, or restart the robot face.",
    };
  } catch (error) {
    return {
      ready: true,
      required: true,
      authenticated: false,
      error:
        error instanceof Error ? error.message : "Local access is unavailable.",
    };
  }
}
export function useLocalAccess() {
  const [access, setAccess] = useState<Access>({
    ready: false,
    authenticated: false,
    required: true,
    error: null,
  });
  useEffect(() => {
    let alive = true;
    bootstrap ??= checkAccess(true);
    void bootstrap.then((value) => {
      if (alive) setAccess(value);
    });
    const refresh = () => {
      void checkAccess().then((value) => {
        if (alive) setAccess(value);
      });
    };
    const timer = setInterval(refresh, 60000);
    window.addEventListener("focus", refresh);
    return () => {
      alive = false;
      clearInterval(timer);
      window.removeEventListener("focus", refresh);
    };
  }, []);
  return access;
}
