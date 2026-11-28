"use client";

import { describeError, type Task, type TaskContent, type TaskStatus, type Priority, type Skill, type Team } from "@zorvak/api-client";
import { useEffect, useState, type FormEvent } from "react";

import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { usePreferences, useT } from "@/lib/preferences";

import { AiSuggest } from "./AiSuggest";

export const statuses: TaskStatus[] = ["backlog", "to_do", "in_progress", "blocked", "done"];
export const priorities: Priority[] = ["low", "normal", "high", "urgent"];
export const statusLabel = (status: string) => status.replaceAll("_", " ");
const STATUS_AR: Record<string, string> = { backlog: "لاحقاً", to_do: "للتنفيذ", in_progress: "قيد التنفيذ", blocked: "متوقفة", done: "منجزة" };
const PRIORITY_AR: Record<string, string> = { low: "منخفضة", normal: "عادية", high: "عالية", urgent: "عاجلة" };
/** Localized status/priority names; English keeps the existing labels. */
export function useTaskLabels() {
  const { locale } = usePreferences();
  return {
    status: (s: string) => (locale === "ar" ? STATUS_AR[s] ?? s : statusLabel(s)),
    priority: (p: string) => (locale === "ar" ? PRIORITY_AR[p] ?? p : p),
  };
}

/** Fields kept under "More options"; opened automatically when the server reports a problem in one. */
const MORE_FIELDS = ["description", "priority", "start_at", "team_id", "required_skill_ids", "allocations"];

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
  const t = useT();
  const label = useTaskLabels();
  const [busy, setBusy] = useState(false);
  const fieldError = (field: string) => error?.fields.find((f) => f.field === field)?.message;
  const [moreOpen, setMoreOpen] = useState(false);
  const [aiChoice, setAiChoice] = useState<{ id: string; low: number; high: number; used: boolean } | null>(null);
  const [source, setSource] = useState<{ state: string; low: string; high: string; at: string } | null>(null);

  useEffect(() => {
    if (!task || !canManage) return;
    let live = true;
    getApiClient().GET("/api/v1/organizations/{org_id}/ai/proposals", {
      params: { path: { org_id: orgId }, query: { task_id: task.id } },
    }).then((r) => {
      const used = (Array.isArray(r.data) ? r.data : []).find((p) => p.review_state === "accepted" || p.review_state === "edited");
      if (live && used?.proposal) {
        setSource({ state: used.review_state, low: String(Number(used.proposal.effort_low_hours)), high: String(Number(used.proposal.effort_high_hours)), at: used.reviewed_at ?? used.created_at });
      }
    }).catch(() => undefined);
    return () => { live = false; };
  }, [orgId, task, canManage]);

  /** After a save, record what the manager did with the AI suggestion (provenance). */
  function recordAiUse(saved: Task) {
    if (!aiChoice?.used) return;
    const hours = saved.effort_estimate_hours == null ? null : Number(saved.effort_estimate_hours);
    const body = hours == null
      ? { decision: "accepted" as const, task_id: saved.id }
      : { decision: hours >= aiChoice.low && hours <= aiChoice.high ? "accepted" as const : "edited" as const,
          task_id: saved.id, effort_hours: String(hours) };
    void getApiClient().POST("/api/v1/organizations/{org_id}/ai/proposals/{proposal_id}/review", {
      params: { path: { org_id: orgId, proposal_id: aiChoice.id } }, body,
    }).catch(() => undefined);
  }
  const optionsSet = [description.trim() !== "", priority !== "normal", start !== "", teamId !== "", skillIds.length > 0, allocations.length > 0]
    .filter(Boolean).length;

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
      if (result.data) {
        if (canManage) recordAiUse(result.data);
        onSaved(result.data);
      } else {
        const described = describeError(result.error);
        if (described.fields.some((f) => MORE_FIELDS.some((name) => f.field.startsWith(name)))) setMoreOpen(true);
        setError(described);
      }
    } catch {
      setError(describeError(undefined, t("Could not save. Check your connection and try again.", "تعذّر الحفظ. تحقق من الاتصال وحاول مرة أخرى.")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="task-inspector" onKeyDown={(event) => { if (event.key === "Escape" && !busy) onClose(); }}>
      <Card title={task ? t("Task details", "تفاصيل المهمة") : t("New task", "مهمة جديدة")}>
        <form className="stack" onSubmit={save}>
          <p className="muted">{task?.assignee_membership_id ? t("Assigned", "مسندة") : t("Unassigned", "غير مسندة")} · {t("Assigning tasks to people is not available yet.", "إسناد المهام للأشخاص غير متاح بعد.")}</p>
          {error && <Alert>{error.message}
            {error.fields.length > 0 && <ul>{error.fields.map((f, i) => <li key={i}>{f.field}: {f.message}</li>)}</ul>}
            {error.code === "VERSION_CONFLICT" && <Button variant="secondary" onClick={onReload}>{t("Reload latest task (discard draft)", "تحميل أحدث نسخة (تجاهل التعديلات)")}</Button>}
          </Alert>}
          <TextField label={t("Title", "العنوان")} required maxLength={300} autoFocus value={title} disabled={!canManage || busy}
            error={fieldError("title")} onChange={(e) => setTitle(e.target.value)} />
          <div className="form-row">
            <label className="field">{t("Status", "الحالة")}<select value={status} disabled={busy} onChange={(e) => setStatus(e.target.value as TaskStatus)}>
              {statuses.map((s) => <option key={s} value={s}>{label.status(s)}</option>)}
            </select></label>
            <TextField label={t("Due date and time", "تاريخ ووقت الاستحقاق")} type="datetime-local" value={due} disabled={!canManage || busy} error={fieldError("due_at")} onChange={(e) => setDue(e.target.value)} />
          </div>
          <TextField label={t("Estimated effort (hours)", "الجهد المقدّر (ساعات)")} type="number" min="0.01" step="0.01" max="9999999.99"
            hint={t("Leave blank when an estimate is needed.", "اتركه فارغاً إذا لم يُقدَّر بعد.")} value={estimate} disabled={!canManage || busy}
            error={fieldError("effort_estimate_hours")} onChange={(e) => setEstimate(e.target.value)} />
          {canManage && <AiSuggest orgId={orgId} title={title} description={description} skills={skills} disabled={busy}
            onProposal={(p) => setAiChoice(p && { ...p, used: false })}
            onUseEstimate={(h) => { setEstimate(h); setAiChoice((c) => c && { ...c, used: true }); }}
            onAddSkills={(ids) => { setSkillIds([...new Set([...skillIds, ...ids])]); setMoreOpen(true); setAiChoice((c) => c && { ...c, used: true }); }} />}
          {source && <p className="muted">{source.state === "accepted"
            ? t(`This estimate came from an AI suggestion (${source.low}–${source.high} h), accepted ${new Date(source.at).toLocaleDateString()}.`, `جاء هذا التقدير من اقتراح الذكاء الاصطناعي (${source.low}–${source.high} س)، قُبل في ${new Date(source.at).toLocaleDateString("ar")}.`)
            : t(`This estimate was adjusted from an AI suggestion (${source.low}–${source.high} h) on ${new Date(source.at).toLocaleDateString()}.`, `عُدّل هذا التقدير من اقتراح الذكاء الاصطناعي (${source.low}–${source.high} س) في ${new Date(source.at).toLocaleDateString("ar")}.`)}</p>}
          {task && <TextField label={t("Hours left", "الساعات المتبقية")} type="number" min="0" step="0.01" max="9999999.99"
            hint={task.remaining_updated_at
              ? t(`How many hours of work are still left? Last updated ${new Date(task.remaining_updated_at).toLocaleDateString()}.`, `كم ساعة عمل متبقية؟ آخر تحديث ${new Date(task.remaining_updated_at).toLocaleDateString("ar")}.`)
              : t("How many hours of work are still left? Leave blank if you are not sure.", "كم ساعة عمل متبقية؟ اتركه فارغاً إن لم تكن متأكداً.")}
            value={left} disabled={busy} error={fieldError("remaining_hours")} onChange={(e) => setLeft(e.target.value)} />}
          <details className="task-more" open={moreOpen} onToggle={(e) => setMoreOpen(e.currentTarget.open)}>
            <summary>{t("More options", "خيارات إضافية")}{optionsSet > 0 && <span className="muted"> · {t(`${optionsSet} filled in`, `${optionsSet} مُعبّأة`)}</span>}</summary>
            <div className="stack">
          <label className="field">{t("Description", "الوصف")}<textarea rows={4} maxLength={20000} value={description}
            disabled={!canManage || busy} onChange={(e) => setDescription(e.target.value)} /></label>
          <label className="field">{t("Priority", "الأولوية")}<select value={priority} disabled={!canManage || busy} onChange={(e) => setPriority(e.target.value as Priority)}>
            {priorities.map((p) => <option key={p} value={p}>{label.priority(p)}</option>)}
          </select></label>
          <TextField label={t("Start date and time", "تاريخ ووقت البدء")} type="datetime-local" value={start} disabled={!canManage || busy} error={fieldError("start_at")} onChange={(e) => setStart(e.target.value)} />
          <p className="muted">{t("Dates use your device timezone", "التواريخ بتوقيت جهازك")} (<bdi>{Intl.DateTimeFormat().resolvedOptions().timeZone}</bdi>).</p>
          <label className="field">{t("Team", "الفريق")}<select value={teamId} disabled={!canManage || busy} onChange={(e) => setTeamId(e.target.value)}>
            <option value="">{t("No team", "بلا فريق")}</option>{teams.map((team) => <option key={team.id} value={team.id}>{team.name}</option>)}
          </select></label>
          <fieldset disabled={!canManage || busy} className="task-fieldset"><legend>{t("Required skills", "المهارات المطلوبة")}</legend>
            {skills.length === 0 && <p className="muted">{t("Add skills in Settings first.", "أضف المهارات من الإعدادات أولاً.")}</p>}
            <div className="chips">{skills.map((skill) => <label className="checkbox" key={skill.id}>
              <input type="checkbox" checked={skillIds.includes(skill.id)} onChange={(e) => setSkillIds(e.target.checked ? [...skillIds, skill.id] : skillIds.filter((id) => id !== skill.id))} />{skill.name}
            </label>)}</div>
          </fieldset>
          <fieldset disabled={!canManage || busy} className="task-fieldset"><legend>{t("Weekly planned hours", "الساعات المخططة أسبوعياً")}</legend>
            <p className="muted">{t("Pick the Monday that starts each week. The total cannot be more than the estimate. Nothing is planned automatically.", "اختر يوم الاثنين الذي يبدأ به كل أسبوع. لا يمكن أن يتجاوز المجموع التقدير. لا يُخطَّط أي شيء تلقائياً.")}</p>
            {allocations.length === 0 && <p className="muted">{t("No weeks planned yet.", "لم تُخطط أي أسابيع بعد.")}</p>}
            {allocations.map((a, index) => <div className="task-allocation" key={index}>
              <TextField label={t(`Week ${index + 1} starting Monday`, `الأسبوع ${index + 1} (يبدأ الاثنين)`)} type="date" required value={a.week_start_date}
                onChange={(e) => setAllocations(allocations.map((row, i) => i === index ? { ...row, week_start_date: e.target.value } : row))} />
              <TextField label={t(`Week ${index + 1} planned hours`, `ساعات الأسبوع ${index + 1}`)} type="number" min="0" step="0.01" max="9999999.99" required value={a.planned_hours}
                onChange={(e) => setAllocations(allocations.map((row, i) => i === index ? { ...row, planned_hours: e.target.value } : row))} />
              {canManage && <Button variant="quiet" aria-label={t(`Remove week ${index + 1}`, `إزالة الأسبوع ${index + 1}`)} onClick={() => setAllocations(allocations.filter((_, i) => i !== index))}>{t("Remove", "إزالة")}</Button>}
            </div>)}
            {canManage && <Button variant="secondary" onClick={() => setAllocations([...allocations, { week_start_date: "", planned_hours: "0" }])}>{t("Add week", "إضافة أسبوع")}</Button>}
          </fieldset>
            </div>
          </details>
          <div className="form-row">
            <Button type="submit" busy={busy}>{task ? t("Save changes", "حفظ التغييرات") : t("Create task", "إنشاء المهمة")}</Button>
            <Button variant="secondary" disabled={busy} onClick={onClose}>{t("Close", "إغلاق")}</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
