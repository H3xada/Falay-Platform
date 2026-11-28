import type { TaskAnalysis } from "@zorvak/api-client";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PreferencesProvider } from "@/lib/preferences";

import { TaskInspector } from "./TaskInspector";

const GET = vi.fn();
const POST = vi.fn();
const PATCH = vi.fn();
vi.mock("@/lib/api", () => ({ getApiClient: () => ({ GET, POST, PATCH }) }));

const skills = [{ id: "s1", name: "Finance", category: null }];
const props = { orgId: "org", task: null, canManage: true, skills, teams: [], onSaved: vi.fn(), onClose: vi.fn(), onReload: vi.fn() };
const analysis: TaskAnalysis = {
  id: "p1", mode: "ai_assisted", fallback_reason: null, provider: "openai_compatible", model: "m",
  schema_version: "task-analysis/1", prompt_version: "p/1", locale: "en", created_at: "2026-11-28T00:00:00Z",
  duration_ms: 900,
  proposal: {
    summary: "Prepare the quarterly report.", category: "Reporting", complexity: "medium",
    complexity_reason: "Needs several sources.", effort_low_hours: "6.00", effort_high_hours: "10.00",
    assumptions: [], missing_information: [], clarification_questions: ["Who reviews it?"],
    suggested_skills: [{ id: "s1", name: "Finance" }], unmatched_skills: ["Board slides"],
  },
};

beforeEach(() => {
  vi.resetAllMocks(); localStorage.clear();
  GET.mockResolvedValue({ data: { enabled: true, provider: "openai_compatible", model: "m" } });
});

describe("AI suggestion in the task form", () => {
  it("says plainly when AI is off", async () => {
    GET.mockResolvedValue({ data: { enabled: false, provider: null, model: null } });
    render(<TaskInspector {...props} />);
    expect(await screen.findByText(/AI suggestions are turned off/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Suggest with AI" })).not.toBeInTheDocument();
  });

  it("shows a suggestion that changes nothing until the user picks it", async () => {
    POST.mockResolvedValue({ data: analysis });
    render(<TaskInspector {...props} />);
    const ask = await screen.findByRole("button", { name: "Suggest with AI" });
    expect(ask).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Quarterly report" } });
    fireEvent.click(ask);
    expect(await screen.findByText("Prepare the quarterly report.")).toBeInTheDocument();
    expect(POST.mock.calls[0]?.[1].body).toEqual({ title: "Quarterly report", description: "", locale: "en" });
    expect(screen.getByText(/About 6h to 10h of work/)).toBeInTheDocument();
    expect(screen.getByText("Who reviews it?")).toBeInTheDocument();
    expect(screen.getByText(/Board slides \(not in your skill list\)/)).toBeInTheDocument();
    expect(screen.getByLabelText("Estimated effort (hours)")).toHaveValue(null);
    expect(screen.getByLabelText("Finance")).not.toBeChecked();

    fireEvent.click(screen.getByRole("button", { name: "Use 10h" }));
    expect(screen.getByLabelText("Estimated effort (hours)")).toHaveValue(10);
    fireEvent.click(screen.getByRole("button", { name: "Add these skills" }));
    expect(screen.getByLabelText("Finance")).toBeChecked();
    expect(screen.getByText("More options").closest("details")).toHaveAttribute("open");
    expect(PATCH).not.toHaveBeenCalled();
    expect(POST).toHaveBeenCalledTimes(1);
  });

  it("labels the fallback when the AI answer is unusable", async () => {
    POST.mockResolvedValue({ data: { ...analysis, mode: "deterministic_fallback", fallback_reason: "invalid_output", proposal: null } });
    render(<TaskInspector {...props} />);
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Plan" } });
    fireEvent.click(await screen.findByRole("button", { name: "Suggest with AI" }));
    expect(await screen.findByText(/No AI suggestion this time/)).toHaveTextContent("could not be trusted");
  });

  it("works in Arabic", async () => {
    localStorage.setItem("falay-locale", "ar");
    POST.mockResolvedValue({ data: { ...analysis, locale: "ar" } });
    render(<PreferencesProvider><TaskInspector {...props} /></PreferencesProvider>);
    fireEvent.change(screen.getByLabelText("العنوان"), { target: { value: "تقرير" } });
    fireEvent.click(await screen.findByRole("button", { name: "اقتراح بالذكاء الاصطناعي" }));
    await waitFor(() => expect(POST).toHaveBeenCalled());
    expect(POST.mock.calls[0]?.[1].body.locale).toBe("ar");
    expect(await screen.findByText(/حوالي 6 س إلى 10 س من العمل/)).toBeInTheDocument();
  });

  it("records the suggestion as used after the task is saved", async () => {
    const saved = { id: "t1", title: "Quarterly report", description: "", status: "backlog", priority: "normal",
      effort_estimate_hours: "10.00", remaining_hours: null, start_at: null, due_at: null, team_id: null,
      required_skill_ids: [], allocations: [], version: 1, assignee_membership_id: null,
      created_at: "2026-11-28T00:00:00Z", updated_at: "2026-11-28T00:00:00Z" };
    POST.mockImplementation(async (path: string) => {
      if (path.endsWith("/task-analysis")) return { data: analysis };
      if (path.endsWith("/tasks")) return { data: saved };
      return { data: {} };
    });
    render(<TaskInspector {...props} />);
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Quarterly report" } });
    fireEvent.click(await screen.findByRole("button", { name: "Suggest with AI" }));
    fireEvent.click(await screen.findByRole("button", { name: "Use 10h" }));
    fireEvent.click(screen.getByRole("button", { name: "Create task" }));
    await waitFor(() => expect(POST.mock.calls.some(([path]) => String(path).endsWith("/review"))).toBe(true));
    const call = POST.mock.calls.find(([path]) => String(path).endsWith("/review"))!;
    expect(call[1].params.path.proposal_id).toBe("p1");
    expect(call[1].body).toEqual({ decision: "accepted", task_id: "t1", effort_hours: "10" });
  });

  it("records a changed estimate as edited and a dismissal as rejected", async () => {
    POST.mockImplementation(async (path: string) => {
      if (path.endsWith("/task-analysis")) return { data: analysis };
      if (path.endsWith("/tasks")) return { data: { id: "t2", effort_estimate_hours: "14.00" } };
      return { data: {} };
    });
    const { unmount } = render(<TaskInspector {...props} />);
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Plan" } });
    fireEvent.click(await screen.findByRole("button", { name: "Suggest with AI" }));
    fireEvent.click(await screen.findByRole("button", { name: "Use 6h" }));
    fireEvent.change(screen.getByLabelText("Estimated effort (hours)"), { target: { value: "14" } });
    fireEvent.click(screen.getByRole("button", { name: "Create task" }));
    await waitFor(() => expect(POST.mock.calls.some(([path]) => String(path).endsWith("/review"))).toBe(true));
    expect(POST.mock.calls.find(([path]) => String(path).endsWith("/review"))![1].body)
      .toEqual({ decision: "edited", task_id: "t2", effort_hours: "14" });
    unmount();

    POST.mockClear();
    render(<TaskInspector {...props} />);
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Plan" } });
    fireEvent.click(await screen.findByRole("button", { name: "Suggest with AI" }));
    fireEvent.click(await screen.findByRole("button", { name: "Dismiss suggestion" }));
    expect(screen.queryByText("Prepare the quarterly report.")).not.toBeInTheDocument();
    await waitFor(() => expect(POST.mock.calls.find(([path]) => String(path).endsWith("/review"))?.[1].body)
      .toEqual({ decision: "rejected" }));
  });

  it("shows where a saved estimate came from", async () => {
    GET.mockImplementation(async (path: string) => path.endsWith("/ai/proposals")
      ? { data: [{ ...analysis, review_state: "accepted", reviewed_at: "2026-11-28T10:00:00Z", task_id: "t1" }] }
      : { data: { enabled: true, provider: "x", model: "m" } });
    const existing = { id: "t1", title: "Quarterly report", description: "", status: "backlog", priority: "normal",
      effort_estimate_hours: "8.00", remaining_hours: null, start_at: null, due_at: null, team_id: null,
      required_skill_ids: [], allocations: [], version: 1, assignee_membership_id: null,
      created_at: "2026-11-28T00:00:00Z", updated_at: "2026-11-28T00:00:00Z" } as const;
    render(<TaskInspector {...props} task={existing as never} />);
    expect(await screen.findByText(/This estimate came from an AI suggestion \(6–10 h\)/)).toBeInTheDocument();
  });
});
