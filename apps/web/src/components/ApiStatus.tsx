"use client";

import { fetchHealth, type ZorvakClient } from "@zorvak/api-client";
import { useCallback, useEffect, useState } from "react";

import { getApiClient } from "@/lib/api";

type State = { kind: "loading" } | { kind: "ok"; version: string } | { kind: "error" };

export function ApiStatus({ client }: { client?: ZorvakClient }) {
  const [state, setState] = useState<State>({ kind: "loading" });

  const load = useCallback(async (): Promise<State> => {
    try {
      const health = await fetchHealth(client ?? getApiClient());
      return { kind: "ok", version: health.version };
    } catch {
      return { kind: "error" };
    }
  }, [client]);

  useEffect(() => {
    let cancelled = false;
    void load().then((next) => {
      if (!cancelled) setState(next);
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  const retry = () => {
    setState({ kind: "loading" });
    void load().then(setState);
  };

  return (
    <div className="api-status" role="status" aria-live="polite" data-state={state.kind}>
      <span className="api-status__dot" aria-hidden="true" />
      {state.kind === "loading" && <span>Checking API…</span>}
      {state.kind === "ok" && <span>API connected · v{state.version}</span>}
      {state.kind === "error" && (
        <>
          <span>API unreachable</span>
          <button type="button" className="link-button" onClick={retry}>
            Retry
          </button>
        </>
      )}
    </div>
  );
}
