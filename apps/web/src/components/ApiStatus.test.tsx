import { createZorvakClient } from "@zorvak/api-client";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ApiStatus } from "./ApiStatus";

function clientReturning(...responses: Array<() => Response>) {
  const fetchMock = vi.fn(async (request: Request) => {
    void request;
    const next = responses.shift();
    if (!next) throw new Error("unexpected call");
    return next();
  });
  return { client: createZorvakClient({ baseUrl: "http://api.test", fetch: fetchMock }), fetchMock };
}

const ok = () =>
  new Response(JSON.stringify({ status: "ok", version: "0.1.0" }), {
    headers: { "Content-Type": "application/json" },
  });
const down = () => {
  throw new TypeError("network down");
};

describe("ApiStatus", () => {
  it("shows connected state from the typed health contract", async () => {
    const { client, fetchMock } = clientReturning(ok);
    render(<ApiStatus client={client} />);
    expect(await screen.findByText("API connected · v0.1.0")).toBeInTheDocument();
    expect(fetchMock.mock.calls[0]?.[0].url).toBe("http://api.test/api/v1/health");
  });

  it("shows an error with retry, and recovers", async () => {
    const { client } = clientReturning(down, ok);
    render(<ApiStatus client={client} />);
    fireEvent.click(await screen.findByRole("button", { name: "Retry" }));
    expect(await screen.findByText("API connected · v0.1.0")).toBeInTheDocument();
  });
});
