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
export type Person = Schemas["PersonOut"];
export type Skill = Schemas["SkillOut"];
export type SkillStatus = Schemas["SkillStatus"];
export type Team = Schemas["TeamOut"];
export type Schedule = Schemas["ScheduleOut"];
export type ScheduleDay = Schemas["DayOut"];
export type ScheduleRequest = Schemas["ScheduleRequestOut"];
export type TimeOff = Schemas["TimeOffOut"];
export type TimeOffKind = Schemas["TimeOffKind"];
export type Holiday = Schemas["HolidayOut"];
export type WeekAvailability = Schemas["WeekAvailabilityOut"];
export type Task = Schemas["Task"];
export type TaskContent = Schemas["TaskContent"];
export type TaskStatus = Schemas["TaskStatus"];
export type Priority = Schemas["Priority"];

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

export const NETWORK_ERROR_MESSAGE =
  "Can't reach the Falay server. Check your connection and try again; nothing was saved.";

/**
 * Network failures (offline, server down, CORS refusal) otherwise reject the promise and
 * vanish into an unhandled rejection. Converting them into the standard error envelope
 * means every caller shows a message through its normal `{ error }` branch.
 */
export const networkErrorMiddleware: Middleware = {
  onError() {
    return new Response(
      JSON.stringify({
        error: { code: "SERVICE_UNAVAILABLE", message: NETWORK_ERROR_MESSAGE, details: {} },
      }),
      { status: 503, headers: { "Content-Type": "application/json" } },
    );
  },
};

export function createZorvakClient({ baseUrl, fetch, getCsrfToken }: ClientOptions): ZorvakClient {
  const client = createClient<paths>({
    baseUrl: baseUrl.replace(/\/+$/, ""),
    credentials: "include",
    ...(fetch ? { fetch } : {}),
  });
  client.use(networkErrorMiddleware);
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
