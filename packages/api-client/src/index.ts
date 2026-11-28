/**
 * Typed Falay API client. All request/response types come from the generated
 * `schema.ts` (built from the committed OpenAPI contract), so web and future
 * mobile/desktop clients share one source of truth and no business rules.
 */
import createClient, { type Client, type Middleware } from "openapi-fetch";

import type { components, paths } from "./schema";

export type { components, paths } from "./schema";
export type ZorvakClient = Client<paths>;
type Schemas = components["schemas"];
export type ErrorResponse = Schemas["ErrorResponse"];
export type HealthResponse = Schemas["HealthResponse"];
export type Me = Schemas["MeOut"];
export type WorkspaceSummary = Schemas["WorkspaceSummary"];
export type Member = Schemas["MemberOut"];
export type Invitation = Schemas["InvitationOut"];
export type Role = Schemas["Role"];

export interface ClientOptions {
  baseUrl: string;
  /** Custom fetch (tests, SSR). openapi-fetch always passes a Request. */
  fetch?: (input: Request) => Promise<Response>;
  /** Returns the session's CSRF token; sent as X-CSRF-Token on unsafe requests. */
  getCsrfToken?: () => string | null | undefined;
}

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

export function csrfMiddleware(getToken: () => string | null | undefined): Middleware {
  return {
    onRequest({ request }) {
      const token = getToken();
      if (token && !SAFE_METHODS.has(request.method.toUpperCase())) {
        request.headers.set("X-CSRF-Token", token);
      }
      return request;
    },
  };
}

export function createZorvakClient({ baseUrl, fetch, getCsrfToken }: ClientOptions): ZorvakClient {
  const client = createClient<paths>({
    baseUrl: baseUrl.replace(/\/+$/, ""),
    credentials: "include",
    ...(fetch ? { fetch } : {}),
  });
  if (getCsrfToken) {
    client.use(csrfMiddleware(getCsrfToken));
  }
  return client;
}

/** Convenience wrapper used by the web shell's connection indicator. */
export async function fetchHealth(client: ZorvakClient): Promise<HealthResponse> {
  const { data, error } = await client.GET("/api/v1/health");
  if (error || !data) {
    throw new Error("API health check failed");
  }
  return data;
}

export interface FieldError {
  field: string;
  message: string;
}

/** Normalises the API error envelope into a message plus per-field errors. */
export function describeError(error: unknown, fallback = "Something went wrong. Please try again."): {
  code: string;
  message: string;
  fields: FieldError[];
} {
  const envelope = (error as Partial<ErrorResponse> | undefined)?.error;
  if (!envelope) return { code: "UNKNOWN", message: fallback, fields: [] };
  const raw = (envelope.details as { fields?: Array<{ loc?: unknown[]; message?: string }> } | undefined)
    ?.fields;
  const fields = (raw ?? []).map((f) => ({
    field: String(f.loc?.[f.loc.length - 1] ?? ""),
    message: f.message ?? "",
  }));
  return { code: envelope.code ?? "UNKNOWN", message: envelope.message ?? fallback, fields };
}
