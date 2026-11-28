import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { MembersPanel } from "./MembersPanel";

let role = "admin";
const GET = vi.fn();
vi.mock("@/lib/api", () => ({ getApiClient: () => ({ GET, POST: vi.fn(), PATCH: vi.fn() }) }));
vi.mock("@/lib/session", () => ({
  useSession: () => ({
    me: { user_id: "u-admin", email: "admin@example.test", csrf_token: "c", workspaces: [] },
    workspace: { organization_id: "org-1", name: "Demo", timezone: "UTC", membership_id: "m1", role },
  }),
}));

const MEMBERS = [
  { membership_id: "m1", user_id: "u-admin", email: "admin@example.test", role: "admin", active: true },
  { membership_id: "m2", user_id: "u-2", email: "sara@example.test", role: "employee", active: false },
];

beforeEach(() => {
  GET.mockReset();
  GET.mockResolvedValue({ data: MEMBERS });
});

describe("MembersPanel", () => {
  it("admins see members, invite form and management controls", async () => {
    role = "admin";
    render(<MembersPanel />);
    expect(await screen.findByText("sara@example.test")).toBeInTheDocument();
    expect(screen.getByText("Employee · deactivated")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Create invite link" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reactivate" })).toBeInTheDocument();
    expect(screen.getByLabelText("Role for sara@example.test")).toBeInTheDocument();
  });

  it("managers can view but not manage or invite", async () => {
    role = "manager";
    render(<MembersPanel />);
    expect(await screen.findByText("sara@example.test")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Create invite link" })).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Role for sara@example.test")).not.toBeInTheDocument();
  });

  it("employees are told the list is restricted and nothing is fetched", () => {
    role = "employee";
    render(<MembersPanel />);
    expect(screen.getByText("Only admins and managers can see the member list.")).toBeInTheDocument();
    expect(GET).not.toHaveBeenCalled();
  });
});
