import type { AISettings } from "@zorvak/api-client";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PreferencesProvider } from "@/lib/preferences";

import { AiSettingsPanel } from "./AiSettingsPanel";

const GET = vi.fn();
const POST = vi.fn();
const PUT = vi.fn();
let role = "admin";
vi.mock("@/lib/api", () => ({ getApiClient: () => ({ GET, POST, PUT }) }));
vi.mock("@/lib/session", () => ({ useSession: () => ({ workspace: { organization_id: "org", role } }) }));

const base: AISettings = {
  mode: "server", protocol: null, preset: null, base_url: null, model: null, has_api_key: false,
  server_default_available: false, server_provider: null, server_model: null,
  private_network_allowed: true, can_store_keys: true, updated_at: null,
};

beforeEach(() => {
  vi.resetAllMocks(); role = "admin"; localStorage.clear();
  GET.mockResolvedValue({ data: base });
});

describe("AI settings", () => {
  it("is hidden from non-admins", () => {
    role = "manager";
    const { container } = render(<AiSettingsPanel />);
    expect(container).toBeEmptyDOMElement();
    expect(GET).not.toHaveBeenCalled();
  });

  it("sets up a provider from a preset, tests it, and saves without echoing the key", async () => {
    PUT.mockResolvedValue({ data: { ...base, mode: "custom", protocol: "openai_compatible", preset: "gemini",
      base_url: "https://generativelanguage.googleapis.com/v1beta/openai", model: "gemini-test", has_api_key: true } });
    POST.mockResolvedValue({ data: { ok: true, reason: null, duration_ms: 1200, model: "gemini-test" } });
    render(<AiSettingsPanel />);
    expect(await screen.findByLabelText(/This server's AI \(not set up/)).toBeDisabled();
    fireEvent.click(screen.getByLabelText("Our own AI service"));
    fireEvent.change(screen.getByLabelText("Service"), { target: { value: "gemini" } });
    expect(screen.getByLabelText("Service address")).toHaveValue("https://generativelanguage.googleapis.com/v1beta/openai");
    fireEvent.change(screen.getByLabelText("Model name"), { target: { value: "gemini-test" } });
    fireEvent.change(screen.getByLabelText("API key"), { target: { value: "key-123" } });

    fireEvent.click(screen.getByRole("button", { name: "Test connection" }));
    expect(await screen.findByText(/Connected. The AI answered correctly in 1.2 s/)).toBeInTheDocument();
    const draft = { mode: "custom", clear_api_key: false, protocol: "openai_compatible", preset: "gemini",
      base_url: "https://generativelanguage.googleapis.com/v1beta/openai", model: "gemini-test", api_key: "key-123" };
    expect(POST.mock.calls[0]?.[1].body).toEqual(draft);

    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Saved.")).toBeInTheDocument();
    expect(PUT.mock.calls[0]?.[1].body).toEqual(draft);
    expect(screen.getByLabelText("API key")).toHaveValue("");
    expect(screen.getByLabelText("API key")).toHaveAttribute("placeholder", "Saved — leave empty to keep it");
  });

  it("explains a failed test in plain words", async () => {
    POST.mockResolvedValue({ data: { ok: false, reason: "unavailable", duration_ms: 30, model: "m" } });
    render(<AiSettingsPanel />);
    fireEvent.click(await screen.findByLabelText("Our own AI service"));
    fireEvent.change(screen.getByLabelText("Model name"), { target: { value: "m" } });
    fireEvent.click(screen.getByRole("button", { name: "Test connection" }));
    expect(await screen.findByText(/The test did not work/)).toHaveTextContent("Check the address and the API key");
  });

  it("tells admins when the server cannot store keys or reach local models", async () => {
    GET.mockResolvedValue({ data: { ...base, can_store_keys: false, private_network_allowed: false } });
    render(<AiSettingsPanel />);
    fireEvent.click(await screen.findByLabelText("Our own AI service"));
    expect(screen.getByLabelText("API key")).toBeDisabled();
    expect(screen.getByText(/must set ZORVAK_SECRET_KEY/)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Service"), { target: { value: "ollama" } });
    expect(screen.getByText(/does not allow AI services on local addresses/)).toBeInTheDocument();
  });

  it("works in Arabic", async () => {
    localStorage.setItem("falay-locale", "ar");
    render(<PreferencesProvider><AiSettingsPanel /></PreferencesProvider>);
    expect(await screen.findByText("المساعد الذكي")).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText("متوقف — بدون اقتراحات"));
    PUT.mockResolvedValue({ data: { ...base, mode: "off" } });
    fireEvent.click(screen.getByRole("button", { name: "حفظ" }));
    await waitFor(() => expect(PUT).toHaveBeenCalled());
    expect(PUT.mock.calls[0]?.[1].body).toEqual({ mode: "off", clear_api_key: false });
  });
});
