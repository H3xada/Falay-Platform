"use client";

import { describeError, type Task, type Skill, type Team, type TaskStatus, type Priority } from "@zorvak/api-client";
import { useEffect, useRef, useState } from "react";

import { PageHeader } from "@/components/PageHeader";
import { TaskInspector, statuses, priorities, useTaskLabels } from "@/components/tasks/TaskInspector";
import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { useT } from "@/lib/preferences";
import { useSession } from "@/lib/session";

type View = "all" | "mine" | "unassigned" | "estimate_needed";

export function TasksPage() {
  const { workspace } = useSession();
  const t = useT();
  if (!workspace) return <><PageHeader title={t("Tasks", "المهام")} /><Card title={t("No workspace yet", "لا توجد مساحة عمل بعد")}>{t("Create a workspace on the Overview page first.", "أنشئ مساحة عمل من الصفحة الرئيسية أولاً.")}</Card></>;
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
  const t = useT();
  const label = useTaskLabels();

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
      } catch { if (!cancelled) setError(t("Could not load tasks. Check your connection and retry.", "تعذّر تحميل المهام. تحقق من الاتصال وحاول مرة أخرى.")); }
      finally { if (!cancelled) setLoading(false); }
    }
    void load();
    return () => { cancelled = true; };
  }, [orgId, view, search, status, priority, teamId, sort, offset, revision, t]);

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
    <PageHeader title={t("Tasks", "المهام")} description={t("Plan the work. Make room for what matters.", "خطّط العمل، وأفسح المجال لما يهم.")}
      actions={canManage && <Button onClick={() => { setSelected("new"); setSuccess(""); }}>{t("New task", "مهمة جديدة")}</Button>} />
    {success && <Alert tone="success">{success}</Alert>}
    <div className="task-filters" aria-label={t("Task filters", "تصفية المهام")}>
      <div className="task-segments" role="group" aria-label={t("Task views", "عرض المهام")}>
        {([...(canManage ? [["all", t("All", "الكل")]] : []), ["mine", t("Mine", "مهامي")], ...(canManage ? [["unassigned", t("Unassigned", "غير مسندة")]] : []), ["estimate_needed", t("Estimate needed", "تحتاج تقديراً")]] as [View, string][]).map(([value, label]) =>
          <button key={value} type="button" aria-pressed={view === value} onClick={() => { setView(value); setOffset(0); }}>{label}</button>)}
      </div>
      <div className="form-row">
        <TextField label={t("Search tasks", "ابحث في المهام")} type="search" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} />
        <label className="field">{t("Filter status", "تصفية حسب الحالة")}<select value={status} onChange={(e) => { setStatus(e.target.value as TaskStatus | ""); setOffset(0); }}><option value="">{t("All statuses", "كل الحالات")}</option>{statuses.map((s) => <option key={s} value={s}>{label.status(s)}</option>)}</select></label>
        <label className="field">{t("Filter priority", "تصفية حسب الأولوية")}<select value={priority} onChange={(e) => { setPriority(e.target.value as Priority | ""); setOffset(0); }}><option value="">{t("All priorities", "كل الأولويات")}</option>{priorities.map((p) => <option key={p} value={p}>{label.priority(p)}</option>)}</select></label>
        <label className="field">{t("Filter team", "تصفية حسب الفريق")}<select value={teamId} onChange={(e) => { setTeamId(e.target.value); setOffset(0); }}><option value="">{t("All teams", "كل الفرق")}</option>{teams.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select></label>
        <label className="field">{t("Sort tasks", "الترتيب")}<select value={sort} onChange={(e) => { setSort(e.target.value as typeof sort); setOffset(0); }}>
          <option value="due_at">{t("Earliest due date", "الأقرب موعداً")}</option><option value="title">{t("Title A–Z", "العنوان أبجدياً")}</option><option value="effort">{t("Estimated effort (low first)", "الجهد المقدّر (الأقل أولاً)")}</option><option value="status">{t("Status A–Z", "الحالة أبجدياً")}</option>
        </select></label>
      </div>
    </div>
    {error && <Alert>{error} <Button variant="secondary" onClick={() => setRevision((n) => n + 1)}>{t("Retry", "إعادة المحاولة")}</Button></Alert>}
    <div className={selected ? "split" : ""}>
      <div className="split__list" ref={listRef} tabIndex={-1}>
        <Card title={t("Planned work", "العمل المخطط")}>
          <p className="muted">{t("All hours are estimates. Missing values appear last.", "كل الساعات تقديرية. القيم الناقصة تظهر في النهاية.")}</p>
          {loading ? <p role="status">{t("Loading tasks…", "جارٍ تحميل المهام…")}</p> : error ? <p>{t("Task list unavailable.", "قائمة المهام غير متاحة.")}</p> : tasks.length === 0 ?
            <p className="muted">{t("No tasks match this view.", "لا توجد مهام في هذا العرض.")}{canManage ? t(" Create a task or adjust your filters.", " أنشئ مهمة أو غيّر التصفية.") : t(" Your assigned work will appear here after manager approval becomes available.", " ستظهر المهام المسندة إليك هنا عند توفر موافقة المدير.")}</p> :
            <ul className="people-list">{tasks.map((task) => <li key={task.id}>
              <button className="person-row task-row" type="button" aria-current={selected !== "new" && selected?.id === task.id ? "true" : undefined}
                onClick={() => { setSelected(task); setSuccess(""); }}>
                <span className="person-row__name">{task.title}</span>
                <span>{label.status(task.status ?? "backlog")} · {label.priority(task.priority ?? "normal")}</span>
                <span className="muted">{task.effort_estimate_hours == null ? t("Estimate needed", "تحتاج تقديراً") : t(`${task.effort_estimate_hours}h estimated`, `${task.effort_estimate_hours} س مقدّرة`)}{task.remaining_hours != null ? t(` · ${task.remaining_hours}h left`, ` · متبقٍ ${task.remaining_hours} س`) : ""} · {task.assignee_membership_id ? t("Assigned", "مسندة") : t("Unassigned", "غير مسندة")}</span>
                <span className="muted">{task.due_at ? t(`Due ${new Date(task.due_at).toLocaleString()}`, `الموعد ${new Date(task.due_at).toLocaleString("ar")}`) : t("No due date", "بلا موعد")}</span>
              </button>
            </li>)}</ul>}
          <div className="form-row">
            <Button variant="quiet" disabled={offset === 0 || loading} onClick={() => setOffset(Math.max(0, offset - 50))}>{t("Previous", "السابق")}</Button>
            <Button variant="quiet" disabled={tasks.length < 50 || loading} onClick={() => setOffset(offset + 50)}>{t("Next", "التالي")}</Button>
          </div>
        </Card>
      </div>
      {selected && <div className="split__detail"><TaskInspector
        key={selected === "new" ? "new" : `${selected.id}:${selected.version}`} orgId={orgId}
        task={selected === "new" ? null : selected} canManage={canManage} skills={skills} teams={teams}
        onClose={close} onReload={() => void reload()} onSaved={(task) => {
          setSelected(task); setSuccess(t("Task saved.", "تم حفظ المهمة.")); setRevision((n) => n + 1);
        }} /></div>}
    </div>
  </>;
}
