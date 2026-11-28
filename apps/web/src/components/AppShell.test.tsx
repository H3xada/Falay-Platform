import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AppShell } from "./AppShell";

const replace = vi.fn();
let pathname = "/tasks";
let sessionStatus = "signed-in";
vi.mock("next/navigation", () => ({
  usePathname: () => pathname,
  useRouter: () => ({ replace }),
}));
vi.mock("./ApiStatus", () => ({ ApiStatus: () => <div>api-status</div> }));
vi.mock("@/lib/session", () => ({
  useSession: () => ({
    status: sessionStatus,
    me: { user_id: "u1", email: "sara@example.test", csrf_token: "c", workspaces: [] },
    workspace: null,
    signOut: vi.fn(),
    refresh: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

beforeEach(() => {
  pathname = "/tasks";
  sessionStatus = "signed-in";
  replace.mockClear();
});

describe("AppShell", () => {
  it("renders labelled primary navigation with every destination", () => {
    render(<AppShell>content</AppShell>);
    const nav = screen.getByRole("navigation", { name: "Primary" });
    const labels = within(nav)
      .getAllByRole("link")
      .map((a) => a.textContent);
    expect(labels).toEqual(["Overview", "Tasks", "Team", "Intelligence", "My Work", "Settings"]);
  });

  it("marks only the current page with aria-current", () => {
    render(<AppShell>content</AppShell>);
    const nav = screen.getByRole("navigation", { name: "Primary" });
    const current = within(nav)
      .getAllByRole("link")
      .filter((a) => a.getAttribute("aria-current") === "page");
    expect(current.map((a) => a.textContent)).toEqual(["Tasks"]);
  });

  it("provides a skip link and a focusable main landmark", () => {
    render(<AppShell>content</AppShell>);
    expect(screen.getByRole("link", { name: "Skip to content" })).toHaveAttribute("href", "#main");
    expect(screen.getByRole("main")).toHaveAttribute("id", "main");
  });

  it("redirects signed-out visitors to sign-in, keeping where they were going", () => {
    sessionStatus = "signed-out";
    render(<AppShell>secret</AppShell>);
    expect(replace).toHaveBeenCalledWith("/sign-in?next=%2Ftasks");
    expect(screen.queryByText("secret")).not.toBeInTheDocument();
  });

  it("renders public routes without app chrome or redirect", () => {
    sessionStatus = "signed-out";
    pathname = "/sign-in";
    render(<AppShell>form</AppShell>);
    expect(screen.getByText("form")).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Primary" })).not.toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });
});
