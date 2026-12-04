"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Snapshot } from "../shared/types";
import { useLocalAccess } from "./useLocalAccess";

export function useRobot() {
  const access = useLocalAccess();
  const [robot, setRobot] = useState<Snapshot | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const epoch = useRef(0);
  const accept = useCallback(
    (value: Snapshot) =>
      setRobot((previous) =>
        !previous || value.revision >= previous.revision ? value : previous,
      ),
    [],
  );
  useEffect(() => {
    if (!access.ready || !access.authenticated) {
      setConnected(false);
      return;
    }
    let alive = true;
    const stream = new EventSource("/api/events");
    stream.onopen = () => {
      if (alive) {
        epoch.current++;
        setRobot(null);
      }
    };
    stream.onmessage = (event) => {
      if (alive) {
        accept(JSON.parse(event.data));
        setConnected(true);
      }
    };
    stream.onerror = () => {
      if (alive) setConnected(false);
    };
    return () => {
      alive = false;
      stream.close();
    };
  }, [accept, access.ready, access.authenticated]);
  const request = useCallback(
    async (path: string, body?: unknown, method = "POST") => {
      setError(null);
      const requestEpoch = epoch.current;
      try {
        const response = await fetch(path, {
          method,
          headers: { "Content-Type": "application/json" },
          body: body === undefined ? undefined : JSON.stringify(body),
        });
        const result = await response.json();
        if (!response.ok)
          throw new Error(
            result.error || "That action could not be completed.",
          );
        if (
          requestEpoch === epoch.current &&
          typeof result.revision === "number"
        )
          accept(result);
        return true;
      } catch (e) {
        setError(
          e instanceof Error ? e.message : "Connection lost. Try again.",
        );
        return false;
      }
    },
    [accept],
  );
  return {
    robot,
    connected,
    error: error || access.error,
    request,
    clearError: () => setError(null),
  };
}
