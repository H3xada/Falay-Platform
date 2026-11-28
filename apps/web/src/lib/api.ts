import { createZorvakClient, type ZorvakClient } from "@zorvak/api-client";

const DEFAULT_API_BASE_URL = "http://localhost:8000";

export function apiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? DEFAULT_API_BASE_URL;
}

// The CSRF token comes from /me or /auth/login responses and lives only in memory.
let csrfToken: string | null = null;

export function setCsrfToken(token: string | null): void {
  csrfToken = token;
}

let client: ZorvakClient | undefined;

/** Browser-side singleton built from the generated v1 contract. */
export function getApiClient(): ZorvakClient {
  client ??= createZorvakClient({ baseUrl: apiBaseUrl(), getCsrfToken: () => csrfToken });
  return client;
}
