import { describe, expect, it, vi } from "vitest";

import { createZorvakClient, fetchHealth } from "./index";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("createZorvakClient", () => {
  it("calls the versioned health route and returns typed data", async () => {
    const fetchMock = vi.fn(async (_req: Request) => jsonResponse({ status: "ok", version: "0.1.0" }));
    const client = createZorvakClient({ baseUrl: "http://api.test/", fetch: fetchMock });

    await expect(fetchHealth(client)).resolves.toEqual({ status: "ok", version: "0.1.0" });

    const request = fetchMock.mock.calls[0]?.[0];
    expect(request?.url).toBe("http://api.test/api/v1/health");
    expect(request?.method).toBe("GET");
  });

  it("surfaces the error envelope as a failure", async () => {
    const fetchMock = vi.fn(async (_req: Request) =>
      jsonResponse({ error: { code: "INTERNAL_ERROR", message: "x", details: {} } }, 500),
    );
    const client = createZorvakClient({ baseUrl: "http://api.test", fetch: fetchMock });
    await expect(fetchHealth(client)).rejects.toThrow("API health check failed");
  });
});
