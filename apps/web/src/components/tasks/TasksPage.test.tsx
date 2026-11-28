import type { Task } from "@zorvak/api-client";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PreferencesProvider } from "@/lib/preferences";

import { TaskInspector } from "./TaskInspector";
import { TasksPage } from "./TasksPage";

const GET = vi.fn();
const POST = vi.fn();
const PATCH = vi.fn();
let role = "manager";
vi.mock("@/lib/api", () => ({ getApiClient: () => ({ GET, POST, PATCH }) }));
vi.mock("@/lib/session", () => ({ useSession: () => ({ workspace: { organization_id: "org", role } }) }));
const task: Task = {
  id: "task", title: "Quarterly report", description: "Prepare report", status: "backlog", priority: "normal",
  effort_estimate_hours: null, start_at: null, due_at: null, team_id: null, required_skill_ids: [], allocations: [],
  version: 1, assignee_membership_id: null, created_at: "2026-11-28T00:00:00Z", updated_at: "2026-11-28T00:00:00Z",
};

beforeEach(() => {
  vi.resetAllMocks(); role = "manager"; localStorage.clear();
  GET.mockImplementation(async (path: string) => ({ data: path.endsWith("/tasks") ? [task] : [] }));
});

describe("Tasks page", () => {
  it("renders in Arabic with translated statuses and the hours-left field", async () => {
    localStorage.setItem("falay-locale", "ar");
    render(<PreferencesProvider><TasksPage /></PreferencesProvider>);
    expect(screen.getByRole("heading", { name: "المهام" })).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: /Quarterly report/ }));
    expect(screen.getByLabelText("الساعات المتبقية")).toBeInTheDocument();
    expect(screen.getByLabelText("الحالة")).toHaveDisplayValue("لاحقاً");
    expect(screen.getByRole("button", { name: "حفظ التغييرات" })).toBeInTheDocument();
  });

  it("lists missing estimates and opens the inspector without assignment controls", async () => {
    render(<TasksPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Quarterly report/ }));
    expect(screen.getByLabelText("Title")).toHaveValue("Quarterly report");
    expect(screen.getByText(/Assigning tasks to people is not available yet/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^(Assign|Confirm assignment)$/i })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Unassigned" }));
    await waitFor(() => expect(GET).toHaveBeenCalledWith(expect.stringContaining("/tasks"), expect.objectContaining({
      params: expect.objectContaining({ query: expect.objectContaining({ view: "unassigned" }) }),
    })));
  });

  it("shows load failures with retry, then real empty state", async () => {
    GET.mockResolvedValue({ error: { error: { code: "SERVICE_UNAVAILABLE", message: "Server offline" } } });
    render(<TasksPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Server offline");
    expect(screen.queryByText(/No tasks match/)).not.toBeInTheDocument();
    GET.mockResolvedValue({ data: [] });
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByText(/No tasks match/)).toBeInTheDocument();
  });

  it("employees cannot create tasks", async () => {
    role = "employee";
    render(<TasksPage />);
    await screen.findByRole("button", { name: /Quarterly report/ });
    expect(screen.queryByRole("button", { name: "New task" })).not.toBeInTheDocument();
  });
});

describe("Task inspector", () => {
  const props = { orgId: "org", canManage: true, skills: [], teams: [], onSaved: vi.fn(), onClose: vi.fn(), onReload: vi.fn() };

  it("creates an estimate-needed task without assignment fields", async () => {
    POST.mockResolvedValue({ data: task });
    render(<TaskInspector {...props} task={null} />);
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Quarterly report" } });
    fireEvent.click(screen.getByRole("button", { name: "Create task" }));
    await waitFor(() => expect(POST).toHaveBeenCalled());
    const body = POST.mock.calls[0]?.[1].body;
    expect(body.effort_estimate_hours).toBeNull();
    expect(body.allocations).toEqual([]);
    expect(body).not.toHaveProperty("assignee_membership_id");
    expect(props.onSaved).toHaveBeenCalledWith(task);
  });

  it("preserves drafts after a stale save and offers explicit reload", async () => {
    PATCH.mockResolvedValue({ error: { error: { code: "VERSION_CONFLICT", message: "Task changed; reload before saving" } } });
    render(<TaskInspector {...props} task={task} />);
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "My draft" } });
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Task changed");
    expect(screen.getByLabelText("Title")).toHaveValue("My draft");
    expect(PATCH.mock.calls[0]?.[1].body.version).toBe(1);
    fireEvent.click(screen.getByRole("button", { name: /Reload latest task/ }));
    expect(props.onReload).toHaveBeenCalled();
  });

  it("employee edits send only status, hours left and version", async () => {
    PATCH.mockResolvedValue({ data: { ...task, status: "blocked", version: 2 } });
    render(<TaskInspector {...props} task={task} canManage={false} />);
    expect(screen.getByLabelText("Title")).toBeDisabled();
    expect(screen.getByLabelText("Estimated effort (hours)")).toBeDisabled();
    expect(screen.getByLabelText("Hours left")).toBeEnabled();
    fireEvent.change(screen.getByLabelText("Status"), { target: { value: "blocked" } });
    fireEvent.change(screen.getByLabelText("Hours left"), { target: { value: "6.5" } });
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    await waitFor(() => expect(PATCH).toHaveBeenCalled());
    expect(PATCH.mock.calls[0]?.[1].body).toEqual({ status: "blocked", remaining_hours: "6.5", version: 1 });
  });

  it("allows explicit weekly allocations and renders server field errors", async () => {
    POST.mockResolvedValue({ error: { error: { code: "VALIDATION_ERROR", message: "Invalid allocations",
      details: { fields: [{ loc: ["allocations"], message: "Use distinct Monday dates" }] } } } });
    render(<TaskInspector {...props} task={null} />);
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Plan" } });
    fireEvent.change(screen.getByLabelText("Estimated effort (hours)"), { target: { value: "8" } });
    const more = screen.getByText("More options").closest("details")!;
    expect(more).not.toHaveAttribute("open");
    fireEvent.click(screen.getByText("More options"));
    fireEvent.click(screen.getByRole("button", { name: "Add week" }));
    fireEvent.change(screen.getByLabelText("Week 1 starting Monday"), { target: { value: "2026-12-01" } });
    fireEvent.change(screen.getByLabelText("Week 1 planned hours"), { target: { value: "3" } });
    fireEvent.click(screen.getByRole("button", { name: "Create task" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Use distinct Monday dates");
    expect(POST.mock.calls[0]?.[1].body.allocations).toEqual([{ week_start_date: "2026-12-01", planned_hours: "3" }]);
  });

  it("shows the basics first and keeps other options behind More options", async () => {
    POST.mockResolvedValue({ error: { error: { code: "VALIDATION_ERROR", message: "Invalid allocations",
      details: { fields: [{ loc: ["allocations"], message: "Use distinct Monday dates" }] } } } });
    render(<TaskInspector {...props} task={null} />);
    expect(screen.queryByLabelText("Hours left")).not.toBeInTheDocument();
    const more = screen.getByText("More options").closest("details")!;
    expect(more).not.toHaveAttribute("open");
    expect(more).toContainElement(screen.getByLabelText("Priority"));
    expect(more).toContainElement(screen.getByLabelText("Description"));
    expect(more).not.toContainElement(screen.getByLabelText("Due date and time"));
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Plan" } });
    fireEvent.click(screen.getByRole("button", { name: "Create task" }));
    await screen.findByRole("alert");
    expect(more).toHaveAttribute("open");
  });
});
