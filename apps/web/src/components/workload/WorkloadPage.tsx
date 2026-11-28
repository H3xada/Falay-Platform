"use client";

import type { components } from "@zorvak/api-client";
import { useEffect, useState } from "react";

import { PageHeader } from "@/components/PageHeader";
import { Alert, Button, Card } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { usePreferences } from "@/lib/preferences";
import { useSession } from "@/lib/session";

import { workloadCopy, type WorkloadStatus } from "./copy";

type Overview = components["schemas"]["WorkloadOverview"];
type Person = components["schemas"]["PersonWorkload"];
type Load = Person["workload"];

/** One plain answer per person. Real recorded overload wins even when other data is missing. */
export function workloadStatus(w: Load): WorkloadStatus {
  if (Number(w.recorded_overload_hours ?? 0) > 0) return "over";
  if (!w.data_complete || w.available_hours === null) return "info";
  const available = Number(w.available_hours);
  if (available <= 0) return "none";
  return Number(w.planned_hours) >= available ? "full" : "room";
}

export function WorkloadPage() {
  const { workspace } = useSession();
  if (!workspace) return null; // Overview owns workspace setup.
  return <WorkspaceWorkload key={workspace.organization_id + workspace.role} orgId={workspace.organization_id}
    manager={workspace.role === "admin" || workspace.role === "manager"} />;
}

function WorkspaceWorkload({ orgId, manager }: { orgId: string; manager: boolean }) {
  const { locale } = usePreferences();
  const c = workloadCopy[locale];
  const [week, setWeek] = useState(""); // Server selects the current workspace-local week.
  const [team, setTeam] = useState("");
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState<{ key: string; data?: Overview; error?: "error" | "denied" | "invalid" }>();
  const key = `${orgId}/${week}/${team}/${revision}`;
  const current = result?.key === key ? result : undefined;
  const data = current?.data;
  const teams = result?.data?.teams ?? [];
  useEffect(() => {
    const controller = new AbortController();
    void getApiClient().GET("/api/v1/organizations/{org_id}/workload", {
      params: { path: { org_id: orgId }, query: { week: week || undefined, team_id: team || undefined } },
      signal: controller.signal,
    }).then(({ data, response }) => {
      if (!controller.signal.aborted) setResult({ key, data, error: data ? undefined : response.status === 404 || response.status === 403 ? "denied" : response.status === 400 ? "invalid" : "error" });
    }).catch(() => { if (!controller.signal.aborted) setResult({ key, error: "error" }); });
    return () => controller.abort();
  }, [orgId, week, team, revision, key]);
  const number = (v: string | number) => new Intl.NumberFormat(locale, { maximumFractionDigits: 2 }).format(Number(v));
  return <>
    <PageHeader title={manager ? c.title : c.mine} description={c.description} />
    <div className="workload-filters">
      <label>{c.week}<input type="date" min="1900-01-01" max="9998-12-31" value={week || data?.week_start || ""} onChange={(e) => setWeek(e.target.value)} /></label>
      {manager && <label>{c.team}<select value={team} onChange={(e) => setTeam(e.target.value)}>
        <option value="">{c.all}</option>{teams.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
      </select></label>}
      <Button variant="secondary" onClick={() => setRevision((v) => v + 1)}>{c.refresh}</Button>
    </div>
    {!current && <p role="status">{c.loading}</p>}
    {current?.error && <Alert>{c[current.error]} <Button variant="quiet" onClick={() => setRevision((v) => v + 1)}>{c.retry}</Button>
      <Button variant="quiet" onClick={() => { setTeam(""); setWeek(""); setRevision((v) => v + 1); }}>{c.clear}</Button></Alert>}
    {data && <>
      <p className="muted workload-caption">{new Intl.DateTimeFormat(locale, { dateStyle: "long", timeZone: "UTC" }).format(new Date(`${data.week_start}T12:00:00Z`))} · <bdi>{data.timezone}</bdi></p>
      {manager && data.people.length > 0 && <p className="workload-summary" role="status">{c.summary(
        data.people.filter((p) => workloadStatus(p.workload) === "over").length,
        data.people.filter((p) => workloadStatus(p.workload) === "info").length)}</p>}
      <details className="workload-help"><summary>{c.help}</summary><p>{c.helpBody}</p>{manager && <p>{c.scope}</p>}</details>
      {data.people.length === 0 && <Card>{c.empty}</Card>}
      <div className="workload-grid">{data.people.map((p) => <WorkloadCard key={p.workload.membership_id} person={p} />)}</div>
      {manager && data.unassigned && <Card title={c.unassigned}>
        <p className="muted">{c.unassignedNote}</p>
        <dl className="workload-facts">
          <div><dt>{c.open}</dt><dd>{number(data.unassigned.task_count)}</dd></div>
          <div><dt>{c.planned}</dt><dd>{number(data.unassigned.planned_hours)} {c.hours}</dd></div>
          <div><dt>{c.missing}</dt><dd>{number(data.unassigned.estimate_needed_count)}</dd></div>
          <div><dt>{c.unallocated}</dt><dd>{number(data.unassigned.unallocated_estimate_hours)} {c.hours}</dd></div>
        </dl>
      </Card>}
      <p className="muted workload-caption">{c.basis}</p>
    </>}
  </>;
}

function WorkloadCard({ person }: { person: Person }) {
  const { locale } = usePreferences();
  const c = workloadCopy[locale];
  const w = person.workload;
  const number = (v: string | number) => new Intl.NumberFormat(locale, { maximumFractionDigits: 2 }).format(Number(v));
  const status = workloadStatus(w);
  const p = number(w.planned_hours);
  const a = w.available_hours === null ? "" : number(w.available_hours);
  const sentence = status === "over" ? c.sentence.over(p, a, number(w.recorded_overload_hours!))
    : status === "room" ? c.sentence.room(p, a, number(Number(w.available_hours) - Number(w.planned_hours)))
    : status === "full" ? c.sentence.full(p, a)
    : status === "none" ? c.sentence.none(p)
    : c.sentence.info(p);
  // Overload/no-capacity are already said by the status sentence; list only the fixable items.
  const todo = w.warnings.filter((x) => x !== "recorded_overload" && x !== "no_available_capacity" && x !== "inputs_incomplete");
  return <Card>
    <div className="workload-card__head">
      <h2><bdi>{person.display_name || `${c.person} · ${w.membership_id.slice(0, 6)}`}</bdi></h2>
      <span className={`workload-status workload-status--${status}`}>{c.status[status]}</span>
    </div>
    <p>{sentence}</p>
    {w.utilization_percent !== null && <div className="workload-bar" role="img"
      aria-label={`${number(w.utilization_percent)}% ${c.percent}`} data-status={status}>
      <span style={{ width: `${Math.min(100, Number(w.utilization_percent))}%` }} /></div>}
    {todo.length > 0 && <ul className="workload-warnings">{todo.map((warning) => <li key={warning}>{c[warning]}</li>)}</ul>}
    {w.task_count === 0 && <p className="muted">{c.noWork}</p>}
    <details><summary>{c.details}</summary><dl className="workload-facts">
      <div><dt>{c.planned}</dt><dd>{p} {c.hours}</dd></div>
      <div><dt>{c.available}</dt><dd>{w.available_hours === null ? c.unknown : `${a} ${c.hours}`}</dd></div>
      {person.usual_working_hours != null && <div><dt>{c.working}</dt><dd>{number(person.usual_working_hours)} {c.hours}</dd></div>}
      {person.usual_working_hours != null && w.available_hours !== null &&
        Number(person.usual_working_hours) > Number(w.available_hours) &&
        <div><dt>{c.otherDuties}</dt><dd>{number(Number(person.usual_working_hours) - Number(w.available_hours))} {c.hours}</dd></div>}
      {w.utilization_percent !== null && <div><dt>{c.percent}</dt><dd>{number(w.utilization_percent)}%</dd></div>}
      <div><dt>{c.tasks}</dt><dd>{number(w.task_count)}</dd></div>
      <div><dt>{c.missing}</dt><dd>{number(w.unknown_estimate_task_ids.length)}</dd></div>
      <div><dt>{c.unallocated}</dt><dd>{number(w.unallocated_estimate_hours)} {c.hours}</dd></div>
    </dl></details>
  </Card>;
}
