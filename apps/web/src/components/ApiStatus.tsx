"use client";

import { fetchHealth, type ZorvakClient } from "@zorvak/api-client";
import { useCallback, useEffect, useState } from "react";

import { usePreferences } from "@/lib/preferences";
import { getApiClient } from "@/lib/api";

type State = { kind: "loading" } | { kind: "ok"; version: string } | { kind: "error" };

export function ApiStatus({ client }: { client?: ZorvakClient }) {
  const { locale } = usePreferences();
  const ar = locale === "ar";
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
      {state.kind === "loading" && <span>{ar ? "جارٍ التحقق من الاتصال…" : "Checking API…"}</span>}
      {state.kind === "ok" && <span>{ar ? "متصل بالخادم" : "API connected"} · v{state.version}</span>}
      {state.kind === "error" && (
        <>
          <span>{ar ? "تعذّر الاتصال بالخادم" : "API unreachable"}</span>
          <button type="button" className="link-button" onClick={retry}>
            {ar ? "إعادة المحاولة" : "Retry"}
          </button>
        </>
      )}
    </div>
  );
}
