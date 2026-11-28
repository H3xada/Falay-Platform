"use client";

import { describeError, type Me, type WorkspaceSummary } from "@zorvak/api-client";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { getApiClient, setCsrfToken } from "@/lib/api";

const WORKSPACE_KEY = "falay.currentWorkspace";

export type SessionStatus = "loading" | "signed-out" | "signed-in" | "offline";

export interface SessionValue {
  status: SessionStatus;
  me: Me | null;
  workspace: WorkspaceSummary | null;
  refresh: () => Promise<Me | null>;
  signIn: (email: string, password: string) => Promise<ReturnType<typeof describeError> | null>;
  register: (email: string, password: string) => Promise<ReturnType<typeof describeError> | null>;
  signOut: () => Promise<void>;
  selectWorkspace: (organizationId: string) => void;
}

const SessionContext = createContext<SessionValue | null>(null);

interface MeResult {
  me: Me | null;
  status: Exclude<SessionStatus, "loading">;
}

async function fetchMe(): Promise<MeResult> {
  try {
    const { data, response } = await getApiClient().GET("/api/v1/me");
    if (data) return { me: data, status: "signed-in" };
    return { me: null, status: response.status === 401 ? "signed-out" : "offline" };
  } catch {
    return { me: null, status: "offline" };
  }
}

function readStoredWorkspace(): string | null {
  try {
    return window.localStorage.getItem(WORKSPACE_KEY);
  } catch {
    return null;
  }
}

function storeWorkspace(id: string): void {
  try {
    window.localStorage.setItem(WORKSPACE_KEY, id);
  } catch {
    /* storage unavailable: selection just won't persist */
  }
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<SessionStatus>("loading");
  const [me, setMe] = useState<Me | null>(null);
  const [workspaceId, setWorkspaceId] = useState<string | null>(() =>
    typeof window === "undefined" ? null : readStoredWorkspace(),
  );

  const apply = useCallback((result: MeResult): Me | null => {
    setCsrfToken(result.me?.csrf_token ?? null);
    setMe(result.me);
    setStatus(result.status);
    return result.me;
  }, []);

  const load = useCallback(async (): Promise<Me | null> => apply(await fetchMe()), [apply]);

  useEffect(() => {
    let cancelled = false;
    void fetchMe().then((result) => {
      if (!cancelled) apply(result);
    });
    return () => {
      cancelled = true;
    };
  }, [apply]);

  const authenticate = useCallback(
    async (mode: "login" | "register", email: string, password: string) => {
      const body = { email, password, client: "web" as const };
      const client = getApiClient();
      const { data, error } =
        mode === "login"
          ? await client.POST("/api/v1/auth/login", { body })
          : await client.POST("/api/v1/auth/register", { body });
      if (!data) return describeError(error);
      setCsrfToken(data.csrf_token);
      await load();
      return null;
    },
    [load],
  );

  const signOut = useCallback(async () => {
    await getApiClient().POST("/api/v1/auth/logout");
    setCsrfToken(null);
    setMe(null);
    setStatus("signed-out");
  }, []);

  const selectWorkspace = useCallback((id: string) => {
    storeWorkspace(id);
    setWorkspaceId(id);
  }, []);

  const value = useMemo<SessionValue>(() => {
    const list = me?.workspaces ?? [];
    const workspace = list.find((w) => w.organization_id === workspaceId) ?? list[0] ?? null;
    return {
      status,
      me,
      workspace,
      refresh: load,
      signIn: (email, password) => authenticate("login", email, password),
      register: (email, password) => authenticate("register", email, password),
      signOut,
      selectWorkspace,
    };
  }, [status, me, workspaceId, load, authenticate, signOut, selectWorkspace]);

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionValue {
  const value = useContext(SessionContext);
  if (!value) throw new Error("useSession must be used inside <SessionProvider>");
  return value;
}
