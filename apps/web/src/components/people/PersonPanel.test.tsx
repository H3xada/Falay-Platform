import type { Person, Skill } from "@zorvak/api-client";
import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PersonPanel } from "./PersonPanel";
import { WeekAvailabilityView } from "./WeekAvailabilityView";

const GET = vi.fn();
vi.mock("@/lib/api", () => ({
  getApiClient: () => ({ GET, POST: vi.fn(), PUT: vi.fn(), PATCH: vi.fn(), DELETE: vi.fn() }),
}));

const SARA: Person = {
  membership_id: "m-sara",
  email: "sara@example.test",
  display_name: "Sara Q.",
  job_title: "Analyst",
  role: "employee",
  active: true,
  skills: [
    { skill_id: "s1", name: "Financial reporting", category: null, status: "verified" },
    { skill_id: "s2", name: "Excel", category: null, status: "unverified" },
  ],
  team_ids: [],
};
const SKILLS: Skill[] = [
  { id: "s1", name: "Financial reporting", category: null },
  { id: "s2", name: "Excel", category: null },
  { id: "s3", name: "Audit", category: null },
];

beforeEach(() => {
  GET.mockReset();
  GET.mockImplementation(async (path: string) => {
    if (path.endsWith("/schedule"))
      return {
        data: {
          membership_id: "m-sara",
          applied: true,
          pending_request: null,
          days: Array.from({ length: 7 }, (_, weekday) => ({
            weekday,
            task_hours: weekday < 5 ? 7 : 0,
            start: null,
            end: null,
          })),
        },
      };
    return { data: path.endsWith("/time-off") ? [] : undefined };
  });
});

describe("PersonPanel", () => {
  it("employees viewing themselves request changes instead of applying them", async () => {
    render(<PersonPanel orgId="o1" person={SARA} canManage={false} isSelf skills={SKILLS} onChanged={vi.fn()} />);
    expect(screen.getByLabelText("Job title")).toBeDisabled();
    expect(screen.getByLabelText("Display name")).toBeEnabled();
    expect(await screen.findByRole("button", { name: "Request change" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Request time off" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Claim skill" })).toBeInTheDocument();
    // Verified skills can't be removed or unverified by the employee; claims can be withdrawn.
    expect(screen.queryByRole("button", { name: "Remove Financial reporting" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Remove Excel" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Verify" })).not.toBeInTheDocument();
    expect(await screen.findByDisplayValue("Sara Q.")).toBeInTheDocument();
    expect(screen.getByLabelText("Monday task hours")).toHaveValue(7);
  });

  it("managers get direct edits and verification controls", async () => {
    render(<PersonPanel orgId="o1" person={SARA} canManage isSelf={false} skills={SKILLS} onChanged={vi.fn()} />);
    expect(screen.getByLabelText("Job title")).toBeEnabled();
    expect(await screen.findByRole("button", { name: "Save schedule" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Verify" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Unverify" })).toBeInTheDocument();
    expect(screen.getByLabelText("Mark as verified")).toBeChecked();
  });
});

describe("WeekAvailabilityView", () => {
  it("states exact hours in text, including reductions and their reasons", () => {
    render(
      <WeekAvailabilityView
        week={{
          membership_id: "m",
          week_start: "2026-11-30",
          scheduled_hours: 35,
          unavailable_hours: 10.5,
          available_hours: 24.5,
          days: [
            { day: "2026-11-30", scheduled_hours: 7, unavailable_hours: 7, available_hours: 0, notes: ["Holiday: National Day"] },
            { day: "2026-12-01", scheduled_hours: 7, unavailable_hours: 3.5, available_hours: 3.5, notes: [] },
          ],
        }}
      />,
    );
    expect(screen.getByText("24.5h")).toBeInTheDocument();
    expect(screen.getByText(/of 35h scheduled · 10.5h unavailable/)).toBeInTheDocument();
    expect(screen.getByText("Holiday: National Day")).toBeInTheDocument();
    expect(screen.getByRole("table", { name: "Task-available hours per day" })).toBeInTheDocument();
  });
});
