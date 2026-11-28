"use client";

import { describeError, type Task, type TaskContent, type TaskStatus, type Priority, type Skill, type Team } from "@zorvak/api-client";
import { useState, type FormEvent } from "react";

import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";

export const statuses: TaskStatus[] = ["backlog", "to_do", "in_progress", "blocked", "done"];
export const priorities: Priority[] = ["low", "normal", "high", "urgent"];
export const statusLabel = (status: string) => status.replaceAll("_", " ");

function localTime(value: string | null | undefined) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export function TaskInspector({ orgId, task, canManage, skills, teams, onSaved, onClose, onReload }: {
  orgId: string; task: Task | null; canManage: boolean; skills: Skill[]; teams: Team[];
  onSaved: (task: Task) => void; onClose: () => void; onReload: () => void;
}) {
  const [title, setTitle] = useState(task?.title ?? "");
  const [description, setDescription] = useState(task?.description ?? "");
  const [status, setStatus] = useState<TaskStatus>(task?.status ?? "backlog");
  const [priority, setPriority] = useState<Priority>(task?.priority ?? "normal");
  const [estimate, setEstimate] = useState(task?.effort_estimate_hours ?? "");
  const [left, setLeft] = useState(task?.remaining_hours ?? "");
  const [start, setStart] = useState(localTime(task?.start_at));
  const [due, setDue] = useState(localTime(task?.due_at));
  const [teamId, setTeamId] = useState(task?.team_id ?? "");
  const [skillIds, setSkillIds] = useState(task?.required_skill_ids ?? []);
  const [allocations, setAllocations] = useState((task?.allocations ?? []).map((a) => ({
    week_start_date: a.week_start_date, planned_hours: String(a.planned_hours),
  })));
  const [error, setError] = useState<ReturnType<typeof describeError> | null>(null);
  const [busy, setBusy] = useState(false);
  const fieldError = (field: string) => error?.fields.find((f) => f.field === field)?.message;

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const client = getApiClient();
      const content: TaskContent = {
        title, description, status, priority, effort_estimate_hours: estimate || null,
        remaining_hours: left === "" ? null : left,
        start_at: start ? new Date(start).toISOString() : null,
        due_at: due ? new Date(due).toISOString() : null, team_id: teamId || null,
        required_skill_ids: skillIds, allocations,
      };
      const result = task
        ? await client.PATCH("/api/v1/organizations/{org_id}/tasks/{task_id}", {
            params: { path: { org_id: orgId, task_id: task.id } },
            body: { ...(canManage ? content : { status, remaining_hours: content.remaining_hours }), version: task.version },
          })
        : await client.POST("/api/v1/organizations/{org_id}/tasks", {
            params: { path: { org_id: orgId } }, body: content,
          });
      if (result.data) onSaved(result.data);
      else setError(describeError(result.error));
    } catch {
      setError(describeError(undefined, "Could not save. Check your connection and try again."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="task-inspector" onKeyDown={(event) => { if (event.key === "Escape" && !busy) onClose(); }}>
      <Card title={task ? "Task details" : "New task"}>
        <form className="stack" onSubmit={save}>
          <p className="muted">{task?.assignee_membership_id ? "Assigned" : "Unassigned"} · Assignment approvals are not available yet.</p>
          {error && <Alert>{error.message}
            {error.fields.length > 0 && <ul>{error.fields.map((f, i) => <li key={i}>{f.field}: {f.message}</li>)}</ul>}
            {error.code === "VERSION_CONFLICT" && <Button variant="secondary" onClick={onReload}>Reload latest task (discard draft)</Button>}
          </Alert>}
          <TextField label="Title" required maxLength={300} autoFocus value={title} disabled={!canManage || busy}
            error={fieldError("title")} onChange={(e) => setTitle(e.target.value)} />
          <label className="field">Description<textarea rows={4} maxLength={20000} value={description}
            disabled={!canManage || busy} onChange={(e) => setDescription(e.target.value)} /></label>
          <div className="form-row">
            <label className="field">Status<select value={status} disabled={busy} onChange={(e) => setStatus(e.target.value as TaskStatus)}>
              {statuses.map((s) => <option key={s} value={s}>{statusLabel(s)}</option>)}
            </select></label>
            <label className="field">Priority<select value={priority} disabled={!canManage || busy} onChange={(e) => setPriority(e.target.value as Priority)}>
              {priorities.map((p) => <option key={p}>{p}</option>)}
            </select></label>
          </div>
          <TextField label="Estimated effort (hours)" type="number" min="0.01" step="0.01" max="9999999.99"
            hint="Leave blank when an estimate is needed." value={estimate} disabled={!canManage || busy}
            error={fieldError("effort_estimate_hours")} onChange={(e) => setEstimate(e.target.value)} />
          <TextField label="Hours left" type="number" min="0" step="0.01" max="9999999.99"
            hint={task?.remaining_updated_at
              ? `How many hours of work are still left? Last updated ${new Date(task.remaining_updated_at).toLocaleDateString()}.`
              : "How many hours of work are still left? Leave blank if you are not sure."}
            value={left} disabled={busy} error={fieldError("remaining_hours")} onChange={(e) => setLeft(e.target.value)} />
          <p className="muted">Dates use your device timezone ({Intl.DateTimeFormat().resolvedOptions().timeZone}).</p>
          <div className="form-row">
            <TextField label="Start date and time" type="datetime-local" value={start} disabled={!canManage || busy} onChange={(e) => setStart(e.target.value)} />
            <TextField label="Due date and time" type="datetime-local" value={due} disabled={!canManage || busy} error={fieldError("due_at")} onChange={(e) => setDue(e.target.value)} />
          </div>
          <label className="field">Team<select value={teamId} disabled={!canManage || busy} onChange={(e) => setTeamId(e.target.value)}>
            <option value="">No team</option>{teams.map((team) => <option key={team.id} value={team.id}>{team.name}</option>)}
          </select></label>
          <fieldset disabled={!canManage || busy} className="task-fieldset"><legend>Required skills</legend>
            {skills.length === 0 && <p className="muted">Add canonical skills in Settings first.</p>}
            <div className="chips">{skills.map((skill) => <label className="checkbox" key={skill.id}>
              <input type="checkbox" checked={skillIds.includes(skill.id)} onChange={(e) => setSkillIds(e.target.checked ? [...skillIds, skill.id] : skillIds.filter((id) => id !== skill.id))} />{skill.name}
            </label>)}</div>
          </fieldset>
          <fieldset disabled={!canManage || busy} className="task-fieldset"><legend>Weekly planned hours</legend>
            <p className="muted">Choose Monday dates in the workspace calendar. The total cannot exceed the effort estimate. No hours are allocated automatically.</p>
            {allocations.length === 0 && <p className="muted">No weekly allocation yet.</p>}
            {allocations.map((a, index) => <div className="task-allocation" key={index}>
              <TextField label={`Week ${index + 1} starting Monday`} type="date" required value={a.week_start_date}
                onChange={(e) => setAllocations(allocations.map((row, i) => i === index ? { ...row, week_start_date: e.target.value } : row))} />
              <TextField label={`Week ${index + 1} planned hours`} type="number" min="0" step="0.01" max="9999999.99" required value={a.planned_hours}
                onChange={(e) => setAllocations(allocations.map((row, i) => i === index ? { ...row, planned_hours: e.target.value } : row))} />
              {canManage && <Button variant="quiet" aria-label={`Remove week ${index + 1}`} onClick={() => setAllocations(allocations.filter((_, i) => i !== index))}>Remove</Button>}
            </div>)}
            {canManage && <Button variant="secondary" onClick={() => setAllocations([...allocations, { week_start_date: "", planned_hours: "0" }])}>Add week</Button>}
          </fieldset>
          <div className="form-row">
            <Button type="submit" busy={busy}>{task ? "Save changes" : "Create task"}</Button>
            <Button variant="secondary" disabled={busy} onClick={onClose}>Close</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
