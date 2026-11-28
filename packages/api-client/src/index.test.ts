import { describe, expect, it, vi } from "vitest";

import { NETWORK_ERROR_MESSAGE, createZorvakClient, describeError, fetchHealth, setErrorLocale } from "./index";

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

describe("csrf middleware", () => {
  it("adds X-CSRF-Token only to unsafe requests", async () => {
    const seen: Array<[string, string | null]> = [];
    const fetchMock = vi.fn(async (req: Request) => {
      seen.push([req.method, req.headers.get("X-CSRF-Token")]);
      return jsonResponse({ status: "ok", version: "0.1.0" });
    });
    const client = createZorvakClient({
      baseUrl: "http://api.test",
      fetch: fetchMock,
      getCsrfToken: () => "csrf-123",
    });
    await client.GET("/api/v1/health");
    await client.POST("/api/v1/auth/logout");
    expect(seen).toEqual([
      ["GET", null],
      ["POST", "csrf-123"],
    ]);
  });
});

describe("describeError", () => {
  it("extracts field errors from the envelope", () => {
    const parsed = describeError({
      error: {
        code: "VALIDATION_ERROR",
        message: "bad",
        details: { fields: [{ loc: ["body", "password"], message: "too short" }] },
      },
    });
    expect(parsed).toEqual({
      code: "VALIDATION_ERROR",
      message: "bad",
      fields: [{ field: "password", message: "too short" }],
    });
    expect(describeError(undefined).code).toBe("UNKNOWN");
  });

  it("translates known messages, patterns and unknown codes into Arabic", () => {
    setErrorLocale("ar");
    try {
      const err = (code: string, message: string, fields: unknown[] = []) =>
        describeError({ error: { code, message, details: { fields } } });
      expect(err("NOT_FOUND", "Task not found").message).toBe("لم يتم العثور على المهمة.");
      expect(err("CONFLICT", "This request is already approved").message).toBe("تمت معالجة هذا الطلب بالفعل.");
      expect(err("VALIDATION_ERROR", "Must be at most 120 characters").message).toBe("يجب ألا يتجاوز 120 حرفاً.");
      expect(err("FORBIDDEN", "Some brand new server message").message).toBe("ليست لديك صلاحية للقيام بذلك.");
      expect(err("VALIDATION_ERROR", "Request validation failed", [
        { loc: ["body", "title"], message: "String should have at least 1 character" },
        { loc: ["body", "end_date"], message: "End date cannot be before start date" },
      ]).fields).toEqual([
        { field: "title", message: "قيمة غير صالحة." },
        { field: "end_date", message: "لا يمكن أن يكون تاريخ الانتهاء قبل تاريخ البدء." },
      ]);
      expect(describeError(undefined).message).toBe("حدث خطأ ما. حاول مرة أخرى.");
      expect(describeError(undefined, "custom").message).toBe("custom");
    } finally {
      setErrorLocale("en");
    }
    expect(describeError({ error: { code: "NOT_FOUND", message: "Task not found", details: {} } }).message)
      .toBe("Task not found");
  });
});

describe("network failures", () => {
  it("become a readable error instead of an unhandled rejection", async () => {
    const fetchMock = vi.fn(async (_req: Request): Promise<Response> => {
      throw new TypeError("Failed to fetch");
    });
    const client = createZorvakClient({ baseUrl: "http://api.test", fetch: fetchMock });
    const result = await client.PUT("/api/v1/organizations/{org_id}/people/{membership_id}/schedule", {
      params: { path: { org_id: "o", membership_id: "m" } },
      body: { days: [] },
    });
    expect(result.data).toBeUndefined();
    expect(result.response.status).toBe(503);
    expect(describeError(result.error)).toMatchObject({
      code: "SERVICE_UNAVAILABLE",
      message: NETWORK_ERROR_MESSAGE,
    });
  });
});
