import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describeError } from "@zorvak/api-client";
import { beforeEach, expect, it, vi } from "vitest";

import { PreferenceControls, PreferencesProvider } from "@/lib/preferences";

import { WorkloadPage } from "./WorkloadPage";

const get = vi.fn();
let workspace = { organization_id: "org-a", role: "manager" };
vi.mock("@/lib/api", () => ({ getApiClient: () => ({ GET: get }) }));
vi.mock("@/lib/session", () => ({ useSession: () => ({ workspace }) }));
const workload = {
  membership_id: "person-1", planned_hours: "42", available_hours: "35",
  utilization_percent: "120", recorded_overload_hours: "7", data_complete: true,
  task_count: 2, unknown_estimate_task_ids: [], unallocated_estimate_hours: "0",
  warnings: ["recorded_overload"],
};
const response = (people: { display_name: string; usual_working_hours?: string | null; workload: typeof workload }[] = [{ display_name: "Sara", workload }]) => ({
  data: { week_start: "2026-11-30", timezone: "Asia/Dubai", people,
    teams: [{ id: "team-a", name: "Finance" }],
    unassigned: { task_count: 2, planned_hours: "4", estimate_needed_count: 1, unallocated_estimate_hours: "8" } },
  response: { status: 200 },
});
function Page() { return <PreferencesProvider><PreferenceControls /><WorkloadPage /></PreferencesProvider>; }
beforeEach(() => {
  localStorage.clear();
  workspace = { organization_id: "org-a", role: "manager" };
  get.mockReset().mockResolvedValue(response());
});

it("leads with a plain status and sentence, keeps numbers behind details, and separates unassigned work", async () => {
  render(<Page />);
  expect(screen.getByRole("status")).toHaveTextContent("Loading workload");
  expect(await screen.findByText("Sara")).toBeInTheDocument();
  expect(screen.getByText("Too much work")).toBeInTheDocument();
  expect(screen.getByText("42 h planned but only 35 h available — 7 h too many.")).toBeInTheDocument();
  expect(screen.getByText("1 person has too much work.")).toBeInTheDocument();
  expect(screen.getByRole("img", { name: "120% of available time" })).toBeInTheDocument();
  expect(screen.getByText("How to read this")).toBeInTheDocument();
  expect(screen.getByText("Work without an assignee")).toBeInTheDocument();
  expect(screen.getByText(/AI analysis is not available yet/)).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Team"), { target: { value: "team-a" } });
  await waitFor(() => expect(get.mock.lastCall?.[1].params.query.team_id).toBe("team-a"));
  fireEvent.change(screen.getByLabelText("Week of"), { target: { value: "2026-12-07" } });
  await waitFor(() => expect(get.mock.lastCall?.[1].params.query.week).toBe("2026-12-07"));
});

it("does not show percentages or spare time when data is missing", async () => {
  get.mockResolvedValue(response([{ display_name: "Sara", workload: { ...workload,
    available_hours: null, utilization_percent: null, recorded_overload_hours: null,
    data_complete: false, warnings: ["capacity_unknown", "estimate_needed"],
  } } as unknown as { display_name: string; workload: typeof workload }]));
  render(<Page />);
  expect(await screen.findByText("Not known")).toBeInTheDocument();
  expect(screen.getByText("Needs information")).toBeInTheDocument();
  expect(screen.getByText(/Fix the items below/)).toBeInTheDocument();
  expect(screen.getByText(/Add this person's weekly schedule/)).toBeInTheDocument();
  expect(screen.queryByText(/% of available time/)).not.toBeInTheDocument();
  expect(screen.queryByText("Has room")).not.toBeInTheDocument();
});

it("says when a person has room and shows working hours as context", async () => {
  get.mockResolvedValue(response([{ display_name: "Sara", usual_working_hours: "40", workload: { ...workload,
    planned_hours: "20", utilization_percent: "57.14", recorded_overload_hours: "0", warnings: [] } }]));
  render(<Page />);
  expect(await screen.findByText("Has room")).toBeInTheDocument();
  expect(screen.getByText("20 h planned of 35 h available — 15 h free.")).toBeInTheDocument();
  expect(screen.getByText("Everyone's plan fits their available time this week.")).toBeInTheDocument();
  expect(screen.getByText("Usual working hours")).toBeInTheDocument();
  expect(screen.getByText("Meetings and other duties").nextElementSibling).toHaveTextContent("5 h");
});

it("supports Arabic RTL, explicit dark mode and saved preferences", async () => {
  render(<Page />);
  await screen.findByText("Sara");
  fireEvent.change(screen.getByLabelText("Language"), { target: { value: "ar" } });
  expect(screen.getByRole("heading", { name: "عبء العمل" })).toBeInTheDocument();
  expect(document.documentElement).toHaveAttribute("dir", "rtl");
  expect(document.documentElement).toHaveAttribute("lang", "ar");
  fireEvent.change(screen.getByLabelText("المظهر"), { target: { value: "dark" } });
  expect(document.documentElement).toHaveAttribute("data-theme", "dark");
  expect(localStorage.getItem("falay-locale")).toBe("ar");
  expect(localStorage.getItem("falay-theme")).toBe("dark");
  // Server errors follow the chosen language too.
  expect(describeError({ error: { code: "NOT_FOUND", message: "Task not found", details: {} } }).message)
    .toBe("لم يتم العثور على المهمة.");
});

it("shows translated recovery on failure and can retry to an empty state", async () => {
  get.mockRejectedValueOnce(new Error("offline")).mockResolvedValue(response([]));
  render(<Page />);
  expect(await screen.findByRole("alert")).toHaveTextContent("Check your connection");
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("No active people in this team.")).toBeInTheDocument();
});

it("clears stale results and ignores late responses after workspace changes", async () => {
  let resolveOld: (value: ReturnType<typeof response>) => void = () => {};
  get.mockReturnValueOnce(new Promise((resolve) => { resolveOld = resolve; }));
  const page = render(<Page />);
  workspace = { organization_id: "org-b", role: "employee" };
  get.mockResolvedValue({ ...response([]), data: { ...response([]).data, unassigned: null, teams: [] } });
  page.rerender(<Page />);
  await screen.findByText("No active people in this team.");
  await act(async () => resolveOld(response()));
  expect(screen.queryByText("Sara")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("Team")).not.toBeInTheDocument();
  expect(screen.queryByText("Work without an assignee")).not.toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "My workload" })).toBeInTheDocument();
});
