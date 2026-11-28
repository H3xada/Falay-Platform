"use client";

import { describeError, type Task, type Skill, type Team, type TaskStatus, type Priority } from "@zorvak/api-client";
import { useEffect, useRef, useState } from "react";

import { PageHeader } from "@/components/PageHeader";
import { TaskInspector, statuses, priorities, statusLabel } from "@/components/tasks/TaskInspector";
import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { useSession } from "@/lib/session";

type View = "all" | "mine" | "unassigned" | "estimate_needed";

export function TasksPage() {
  const { workspace } = useSession();
  if (!workspace) return <><PageHeader title="Tasks" /><Card title="No workspace yet">Create a workspace on the Overview page first.</Card></>;
  return <WorkspaceTasks key={workspace.organization_id + workspace.role} orgId={workspace.organization_id}
    canManage={workspace.role === "admin" || workspace.role === "manager"} />;
}

function WorkspaceTasks({ orgId, canManage }: { orgId: string; canManage: boolean }) {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [teams, setTeams] = useState<Team[]>([]);
  const [view, setView] = useState<View>(canManage ? "all" : "mine");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<TaskStatus | "">("");
  const [priority, setPriority] = useState<Priority | "">("");
  const [teamId, setTeamId] = useState("");
  const [sort, setSort] = useState<"due_at" | "title" | "effort" | "status">("due_at");
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [selected, setSelected] = useState<Task | "new" | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      const client = getApiClient();
      const params = { params: { path: { org_id: orgId } } };
      try {
        const [t, s, teams] = await Promise.all([
          client.GET("/api/v1/organizations/{org_id}/tasks", { params: { path: { org_id: orgId }, query: {
            view, search, sort, status: status || undefined, priority: priority || undefined,
            team_id: teamId || undefined, limit: 50, offset,
          } } }),
          client.GET("/api/v1/organizations/{org_id}/skills", params),
          client.GET("/api/v1/organizations/{org_id}/teams", params),
        ]);
        if (cancelled) return;
        if (!t.data || !s.data || !teams.data) setError(describeError(t.error ?? s.error ?? teams.error).message);
        else { setTasks(t.data); setSkills(s.data); setTeams(teams.data); }
      } catch { if (!cancelled) setError("Could not load tasks. Check your connection and retry."); }
      finally { if (!cancelled) setLoading(false); }
    }
    void load();
    return () => { cancelled = true; };
  }, [orgId, view, search, status, priority, teamId, sort, offset, revision]);

  function close() { setSelected(null); listRef.current?.focus(); }
  async function reload() {
    if (!selected || selected === "new") return;
    const result = await getApiClient().GET("/api/v1/organizations/{org_id}/tasks/{task_id}", {
      params: { path: { org_id: orgId, task_id: selected.id } },
    });
    if (result.data) setSelected(result.data);
    else setError(describeError(result.error).message);
  }

  return <>
    <PageHeader title="Tasks" description="Plan the work. Make room for what matters."
      actions={canManage && <Button onClick={() => { setSelected("new"); setSuccess(""); }}>New task</Button>} />
    {success && <Alert tone="success">{success}</Alert>}
    <div className="task-filters" aria-label="Task filters">
      <div className="task-segments" role="group" aria-label="Task views">
        {([...(canManage ? [["all", "All"]] : []), ["mine", "Mine"], ...(canManage ? [["unassigned", "Unassigned"]] : []), ["estimate_needed", "Estimate needed"]] as [View, string][]).map(([value, label]) =>
          <button key={value} type="button" aria-pressed={view === value} onClick={() => { setView(value); setOffset(0); }}>{label}</button>)}
      </div>
      <div className="form-row">
        <TextField label="Search tasks" type="search" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} />
        <label className="field">Filter status<select value={status} onChange={(e) => { setStatus(e.target.value as TaskStatus | ""); setOffset(0); }}><option value="">All statuses</option>{statuses.map((s) => <option key={s} value={s}>{statusLabel(s)}</option>)}</select></label>
        <label className="field">Filter priority<select value={priority} onChange={(e) => { setPriority(e.target.value as Priority | ""); setOffset(0); }}><option value="">All priorities</option>{priorities.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label className="field">Filter team<select value={teamId} onChange={(e) => { setTeamId(e.target.value); setOffset(0); }}><option value="">All teams</option>{teams.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select></label>
        <label className="field">Sort tasks<select value={sort} onChange={(e) => { setSort(e.target.value as typeof sort); setOffset(0); }}>
          <option value="due_at">Earliest due date</option><option value="title">Title A–Z</option><option value="effort">Estimated effort (low first)</option><option value="status">Status A–Z</option>
        </select></label>
      </div>
    </div>
    {error && <Alert>{error} <Button variant="secondary" onClick={() => setRevision((n) => n + 1)}>Retry</Button></Alert>}
    <div className={selected ? "split" : ""}>
      <div className="split__list" ref={listRef} tabIndex={-1}>
        <Card title="Planned work">
          <p className="muted">All hours are estimates. Missing values appear last.</p>
          {loading ? <p role="status">Loading tasks…</p> : error ? <p>Task list unavailable.</p> : tasks.length === 0 ?
            <p className="muted">No tasks match this view.{canManage ? " Create a task or adjust your filters." : " Your assigned work will appear here after manager approval becomes available."}</p> :
            <ul className="people-list">{tasks.map((task) => <li key={task.id}>
              <button className="person-row task-row" type="button" aria-current={selected !== "new" && selected?.id === task.id ? "true" : undefined}
                onClick={() => { setSelected(task); setSuccess(""); }}>
                <span className="person-row__name">{task.title}</span>
                <span>{statusLabel(task.status ?? "backlog")} · {task.priority}</span>
                <span className="muted">{task.effort_estimate_hours == null ? "Estimate needed" : `${task.effort_estimate_hours}h estimated`} · {task.assignee_membership_id ? "Assigned" : "Unassigned"}</span>
                <span className="muted">{task.due_at ? `Due ${new Date(task.due_at).toLocaleString()}` : "No due date"}</span>
              </button>
            </li>)}</ul>}
          <div className="form-row">
            <Button variant="quiet" disabled={offset === 0 || loading} onClick={() => setOffset(Math.max(0, offset - 50))}>Previous</Button>
            <Button variant="quiet" disabled={tasks.length < 50 || loading} onClick={() => setOffset(offset + 50)}>Next</Button>
          </div>
        </Card>
      </div>
      {selected && <div className="split__detail"><TaskInspector
        key={selected === "new" ? "new" : `${selected.id}:${selected.version}`} orgId={orgId}
        task={selected === "new" ? null : selected} canManage={canManage} skills={skills} teams={teams}
        onClose={close} onReload={() => void reload()} onSaved={(task) => {
          setSelected(task); setSuccess("Task saved."); setRevision((n) => n + 1);
        }} /></div>}
    </div>
  </>;
}
