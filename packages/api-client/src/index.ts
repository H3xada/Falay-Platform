/**
 * Typed Zorvak API client. All request/response types come from the generated
 * `schema.ts` (built from the committed OpenAPI contract), so web and future
 * mobile/desktop clients share one source of truth and no business rules.
 */
import createClient, { type Client } from "openapi-fetch";

import type { components, paths } from "./schema";

export type { components, paths } from "./schema";
export type ZorvakClient = Client<paths>;
export type ErrorResponse = components["schemas"]["ErrorResponse"];
export type HealthResponse = components["schemas"]["HealthResponse"];

export interface ClientOptions {
  baseUrl: string;
  /** Custom fetch (tests, SSR). openapi-fetch always passes a Request. */
  fetch?: (input: Request) => Promise<Response>;
}

export function createZorvakClient({ baseUrl, fetch }: ClientOptions): ZorvakClient {
  return createClient<paths>({
    baseUrl: baseUrl.replace(/\/+$/, ""),
    credentials: "include",
    ...(fetch ? { fetch } : {}),
  });
}

/** Convenience wrapper used by the web shell's connection indicator. */
export async function fetchHealth(client: ZorvakClient): Promise<HealthResponse> {
  const { data, error } = await client.GET("/api/v1/health");
  if (error || !data) {
    throw new Error("API health check failed");
  }
  return data;
}
