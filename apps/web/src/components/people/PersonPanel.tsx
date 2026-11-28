"use client";

import {
  describeError,
  type Person,
  type Schedule,
  type Skill,
  type TimeOff,
  type TimeOffKind,
  type WeekAvailability,
} from "@zorvak/api-client";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { WeekAvailabilityView } from "@/components/people/WeekAvailabilityView";
import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { WEEKDAY_NAMES, addDays, formatDay, formatHours, isoDate, mondayOf, personName } from "@/lib/people";
import { usePreferences, useT } from "@/lib/preferences";

const KINDS: TimeOffKind[] = ["leave", "holiday", "training", "other"];
const KIND_LABEL: Record<TimeOffKind, [string, string]> = {
  leave: ["Leave", "إجازة"],
  holiday: ["Holiday", "عطلة"],
  training: ["Training", "تدريب"],
  other: ["Other", "أخرى"],
};
const WEEKDAY_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"];
const STATUS_LABEL: Record<string, [string, string]> = {
  pending: ["pending", "بانتظار الموافقة"],
  approved: ["approved", "معتمدة"],
  rejected: ["rejected", "مرفوضة"],
  cancelled: ["cancelled", "ملغاة"],
};
const ROLE_AR: Record<string, string> = { admin: "مسؤول", manager: "مدير", employee: "موظف" };

interface Props {
  orgId: string;
  person: Person;
  canManage: boolean;
  isSelf: boolean;
  skills: Skill[];
  onChanged: () => void;
}

function useMessage() {
  const [msg, setMsg] = useState<{ tone: "error" | "success"; text: string } | null>(null);
  return {
    msg,
    ok: (text: string) => setMsg({ tone: "success", text }),
    fail: (error: unknown) => setMsg({ tone: "error", text: describeError(error).message }),
    clear: () => setMsg(null),
  };
}

// ---------- profile ----------
function ProfileSection({ orgId, person, canManage, isSelf, onChanged }: Props) {
  const [name, setName] = useState(person.display_name ?? "");
  const [title, setTitle] = useState(person.job_title ?? "");
  const [busy, setBusy] = useState(false);
  const m = useMessage();
  const t = useT();
  const { locale } = usePreferences();
  const canEditName = isSelf || canManage;

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    m.clear();
    const body: { display_name: string | null; job_title?: string | null } = {
      display_name: name || null,
    };
    if (canManage) body.job_title = title || null;
    const { error } = await getApiClient().PATCH("/api/v1/organizations/{org_id}/people/{membership_id}", {
      params: { path: { org_id: orgId, membership_id: person.membership_id } },
      body,
    });
    setBusy(false);
    if (error) m.fail(error);
    else {
      m.ok(t("Profile saved.", "تم حفظ الملف."));
      onChanged();
    }
  }

  return (
    <Card title={t("Profile", "الملف الشخصي")}>
      <form onSubmit={save} className="form" noValidate>
        {m.msg && <Alert tone={m.msg.tone}>{m.msg.text}</Alert>}
        <TextField
          label={t("Display name", "الاسم الظاهر")}
          value={name}
          onChange={(e) => setName(e.target.value)}
          disabled={!canEditName}
          placeholder={person.email.split("@")[0]}
        />
        <TextField
          label={t("Job title", "المسمى الوظيفي")}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          disabled={!canManage}
          hint={canManage ? undefined : t("Set by an admin or manager.", "يحدده المسؤول أو المدير.")}
        />
        <p className="muted">
          <bdi>{person.email}</bdi> · {locale === "ar" ? ROLE_AR[person.role] ?? person.role : person.role}
          {!person.active && t(" · deactivated", " · معطّل")}
        </p>
        {canEditName && (
          <Button type="submit" busy={busy}>
            {t("Save profile", "حفظ الملف")}
          </Button>
        )}
      </form>
    </Card>
  );
}

// ---------- skills ----------
function SkillsSection({ orgId, person, canManage, isSelf, skills, onChanged }: Props) {
  const [skillId, setSkillId] = useState("");
  const [verify, setVerify] = useState(canManage);
  const m = useMessage();
  const t = useT();
  const owned = new Set(person.skills.map((s) => s.skill_id));
  const available = skills.filter((s) => !owned.has(s.id));
  const path = "/api/v1/organizations/{org_id}/people/{membership_id}/skills/{skill_id}" as const;

  async function put(id: string, verified: boolean) {
    m.clear();
    const { error } = await getApiClient().PUT(path, {
      params: { path: { org_id: orgId, membership_id: person.membership_id, skill_id: id } },
      body: { verified },
    });
    if (error) m.fail(error);
    else onChanged();
  }

  async function remove(id: string) {
    m.clear();
    const { error } = await getApiClient().DELETE(path, {
      params: { path: { org_id: orgId, membership_id: person.membership_id, skill_id: id } },
    });
    if (error) m.fail(error);
    else onChanged();
  }

  return (
    <Card title={t("Skills", "المهارات")}>
      <p className="muted">
        {t("Only verified skills count when Falay suggests who could take a task.", "تُحتسب المهارات الموثقة فقط عندما يقترح فلي من يمكنه تولي مهمة.")}
        {isSelf && !canManage && t(" Skills you add stay unverified until a manager confirms them.", " تبقى المهارات التي تضيفها غير موثقة حتى يؤكدها المدير.")}
      </p>
      {m.msg && <Alert tone={m.msg.tone}>{m.msg.text}</Alert>}
      {person.skills.length === 0 ? (
        <p className="muted">{t("No skills recorded yet.", "لا توجد مهارات مسجلة بعد.")}</p>
      ) : (
        <ul className="chip-list">
          {person.skills.map((s) => (
            <li key={s.skill_id} className="chip" data-status={s.status}>
              <span>{s.name}</span>
              <span className="chip__status">{s.status === "verified" ? t("Verified", "موثقة") : t("Unverified", "غير موثقة")}</span>
              {canManage && (
                <button type="button" className="link-button" onClick={() => void put(s.skill_id, s.status !== "verified")}>
                  {s.status === "verified" ? t("Unverify", "إلغاء التوثيق") : t("Verify", "توثيق")}
                </button>
              )}
              {(canManage || s.status !== "verified") && (
                <button
                  type="button"
                  className="link-button"
                  aria-label={t(`Remove ${s.name}`, `إزالة ${s.name}`)}
                  onClick={() => void remove(s.skill_id)}
                >
                  {t("Remove", "إزالة")}
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      {(canManage || isSelf) &&
        (available.length === 0 ? (
          <p className="muted">
            {skills.length === 0
              ? t("No skills exist yet. Admins and managers can add them in Settings.", "لا توجد مهارات بعد. يمكن للمسؤولين والمديرين إضافتها من الإعدادات.")
              : t("All available skills are already on this profile.", "كل المهارات المتاحة موجودة في هذا الملف.")}
          </p>
        ) : (
          <form
            className="form form--inline"
            onSubmit={(e) => {
              e.preventDefault();
              if (skillId) void put(skillId, canManage && verify).then(() => setSkillId(""));
            }}
          >
            <div className="field">
              <label htmlFor={`skill-${person.membership_id}`}>{t("Add a skill", "إضافة مهارة")}</label>
              <select id={`skill-${person.membership_id}`} value={skillId} onChange={(e) => setSkillId(e.target.value)}>
                <option value="">{t("Choose…", "اختر…")}</option>
                {available.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
            {canManage && (
              <label className="checkbox">
                <input type="checkbox" checked={verify} onChange={(e) => setVerify(e.target.checked)} />
                {t("Mark as verified", "وضعها كموثقة")}
              </label>
            )}
            <Button type="submit" variant="secondary" disabled={!skillId}>
              {canManage ? t("Add skill", "إضافة المهارة") : t("Claim skill", "طلب المهارة")}
            </Button>
          </form>
        ))}
    </Card>
  );
}

// ---------- weekly schedule ----------
function ScheduleSection({ orgId, person, canManage, onChanged }: Props) {
  const [schedule, setSchedule] = useState<Schedule | null>(null);
  const [hours, setHours] = useState<string[]>(Array(7).fill("0"));
  const [busy, setBusy] = useState(false);
  const m = useMessage();
  const t = useT();
  const { locale } = usePreferences();
  const params = { path: { org_id: orgId, membership_id: person.membership_id } };

  const load = useCallback(async () => {
    const { data } = await getApiClient().GET("/api/v1/organizations/{org_id}/people/{membership_id}/schedule", {
      params: { path: { org_id: orgId, membership_id: person.membership_id } },
    });
    return data ?? null;
  }, [orgId, person.membership_id]);

  useEffect(() => {
    let cancelled = false;
    void load().then((data) => {
      if (cancelled || !data) return;
      setSchedule(data);
      setHours(data.days.map((d) => String(d.task_hours)));
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    m.clear();
    const { data, error, response } = await getApiClient().PUT(
      "/api/v1/organizations/{org_id}/people/{membership_id}/schedule",
      { params, body: { days: hours.map((h, weekday) => ({ weekday, task_hours: Number(h) || 0 })) } },
    );
    setBusy(false);
    if (error || !data) {
      m.fail(error);
      return;
    }
    setSchedule(data);
    if (response.status === 202) m.ok(t("Sent to your manager for approval. Your current schedule stays until then.", "أُرسل إلى مديرك للموافقة. يبقى جدولك الحالي حتى ذلك الحين."));
    else {
      m.ok(t("Schedule saved.", "تم حفظ الجدول."));
      onChanged();
    }
  }

  const total = hours.reduce((sum, h) => sum + (Number(h) || 0), 0);

  return (
    <Card title={t("Weekly task hours", "ساعات المهام الأسبوعية")}>
      <p className="muted">
        {t("Hours realistically available for planned tasks each day — not total working hours.", "الساعات المتاحة فعلياً للمهام المخططة كل يوم — وليست إجمالي ساعات العمل.")}
      </p>
      {m.msg && <Alert tone={m.msg.tone}>{m.msg.text}</Alert>}
      {schedule?.pending_request && (
        <Alert tone="info">
          {t("A change is waiting for approval:", "يوجد تغيير بانتظار الموافقة:")}{" "}
          {schedule.pending_request.proposed.map((d) => formatHours(d.task_hours, locale)).join(" · ")}
        </Alert>
      )}
      <form onSubmit={save} className="form" noValidate>
        <div className="schedule-grid">
          {WEEKDAY_NAMES.map((day, i) => (
            <label key={day} className="schedule-grid__day">
              <span>{locale === "ar" ? WEEKDAY_AR[i] : day.slice(0, 3)}</span>
              <input
                type="number"
                min={0}
                max={24}
                step={0.25}
                inputMode="decimal"
                aria-label={t(`${day} task hours`, `ساعات المهام يوم ${WEEKDAY_AR[i]}`)}
                value={hours[i]}
                onChange={(e) => setHours((prev) => prev.map((v, j) => (j === i ? e.target.value : v)))}
              />
            </label>
          ))}
        </div>
        <p className="muted tabular">{t(`Total: ${formatHours(total)} per week`, `المجموع: ${formatHours(total, "ar")} أسبوعياً`)}</p>
        <Button type="submit" busy={busy}>
          {canManage ? t("Save schedule", "حفظ الجدول") : t("Request change", "طلب تغيير")}
        </Button>
      </form>
    </Card>
  );
}

// ---------- time off ----------
function TimeOffSection({ orgId, person, canManage, onChanged }: Props) {
  const [entries, setEntries] = useState<TimeOff[]>([]);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [partial, setPartial] = useState("");
  const [kind, setKind] = useState<TimeOffKind>("leave");
  const [version, setVersion] = useState(0);
  const m = useMessage();
  const t = useT();
  const { locale } = usePreferences();
  const lang = (pair: [string, string]) => (locale === "ar" ? pair[1] : pair[0]);

  useEffect(() => {
    let cancelled = false;
    void getApiClient()
      .GET("/api/v1/organizations/{org_id}/time-off", {
        params: { path: { org_id: orgId }, query: { membership_id: person.membership_id } },
      })
      .then(({ data }) => {
        if (!cancelled && data) setEntries(data.filter((entry) => entry.status !== "cancelled"));
      });
    return () => {
      cancelled = true;
    };
  }, [orgId, person.membership_id, version]);

  const refresh = () => {
    setVersion((v) => v + 1);
    onChanged();
  };

  async function add(event: FormEvent) {
    event.preventDefault();
    m.clear();
    const { data, error } = await getApiClient().POST("/api/v1/organizations/{org_id}/time-off", {
      params: { path: { org_id: orgId } },
      body: {
        membership_id: person.membership_id,
        start_date: start,
        end_date: end || start,
        hours_per_day: partial ? Number(partial) : null,
        kind,
      },
    });
    if (error || !data) {
      m.fail(error);
      return;
    }
    m.ok(data.status === "pending" ? t("Request sent for approval.", "أُرسل الطلب للموافقة.") : t("Time off recorded.", "تم تسجيل الإجازة."));
    setStart("");
    setEnd("");
    setPartial("");
    refresh();
  }

  async function decide(entry: TimeOff, approve: boolean) {
    const { error } = await getApiClient().POST("/api/v1/organizations/{org_id}/time-off/{entry_id}/decision", {
      params: { path: { org_id: orgId, entry_id: entry.id } },
      body: { approve },
    });
    if (error) m.fail(error);
    else refresh();
  }

  async function cancel(entry: TimeOff) {
    if (!window.confirm(t("Cancel this time off?", "إلغاء هذه الإجازة؟"))) return;
    const { error } = await getApiClient().DELETE("/api/v1/organizations/{org_id}/time-off/{entry_id}", {
      params: { path: { org_id: orgId, entry_id: entry.id } },
    });
    if (error) m.fail(error);
    else refresh();
  }

  return (
    <Card title={t("Time off", "الإجازات")}>
      {m.msg && <Alert tone={m.msg.tone}>{m.msg.text}</Alert>}
      {entries.length === 0 ? (
        <p className="muted">{t("No time off recorded.", "لا توجد إجازات مسجلة.")}</p>
      ) : (
        <ul className="entry-list">
          {entries.map((entry) => (
            <li key={entry.id} className="entry">
              <div>
                <strong>
                  {formatDay(entry.start_date, locale)}
                  {entry.end_date !== entry.start_date && ` – ${formatDay(entry.end_date, locale)}`}
                </strong>
                <span className="muted">
                  {" "}
                  · {lang(KIND_LABEL[entry.kind])} · {entry.hours_per_day ? t(`${formatHours(entry.hours_per_day)}/day`, `${formatHours(entry.hours_per_day, "ar")} يومياً`) : t("full day", "يوم كامل")}
                </span>
              </div>
              <div className="entry__actions">
                <span className="status-tag" data-status={entry.status}>
                  {lang(STATUS_LABEL[entry.status] ?? [entry.status, entry.status])}
                </span>
                {canManage && entry.status === "pending" && (
                  <>
                    <Button variant="secondary" onClick={() => void decide(entry, true)}>
                      {t("Approve", "موافقة")}
                    </Button>
                    <Button variant="quiet" onClick={() => void decide(entry, false)}>
                      {t("Reject", "رفض")}
                    </Button>
                  </>
                )}
                {(canManage ? entry.status !== "rejected" : entry.status === "pending") && (
                  <Button variant="quiet" onClick={() => void cancel(entry)}>
                    {t("Cancel", "إلغاء")}
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={add} className="form form--inline" noValidate>
        <TextField label={t("From", "من")} type="date" value={start} onChange={(e) => setStart(e.target.value)} required />
        <TextField label={t("To", "إلى")} type="date" value={end} onChange={(e) => setEnd(e.target.value)} hint={t("Optional", "اختياري")} />
        <TextField
          label={t("Hours per day", "ساعات في اليوم")}
          type="number"
          min={0.25}
          max={24}
          step={0.25}
          value={partial}
          onChange={(e) => setPartial(e.target.value)}
          hint={t("Empty = full day", "فارغ = يوم كامل")}
        />
        <div className="field">
          <label htmlFor={`kind-${person.membership_id}`}>{t("Type", "النوع")}</label>
          <select id={`kind-${person.membership_id}`} value={kind} onChange={(e) => setKind(e.target.value as TimeOffKind)}>
            {KINDS.map((k) => (
              <option key={k} value={k}>
                {lang(KIND_LABEL[k])}
              </option>
            ))}
          </select>
        </div>
        <Button type="submit" variant="secondary" disabled={!start}>
          {canManage ? t("Add time off", "إضافة إجازة") : t("Request time off", "طلب إجازة")}
        </Button>
      </form>
    </Card>
  );
}

// ---------- this week ----------
function WeekSection({ orgId, person, refreshKey }: Props & { refreshKey: number }) {
  const [monday, setMonday] = useState(() => mondayOf(new Date()));
  const [week, setWeek] = useState<WeekAvailability | null>(null);
  const t = useT();
  const { locale } = usePreferences();

  useEffect(() => {
    let cancelled = false;
    void getApiClient()
      .GET("/api/v1/organizations/{org_id}/people/{membership_id}/availability", {
        params: {
          path: { org_id: orgId, membership_id: person.membership_id },
          query: { week: isoDate(monday) },
        },
      })
      .then(({ data }) => {
        if (!cancelled && data) setWeek(data);
      });
    return () => {
      cancelled = true;
    };
  }, [orgId, person.membership_id, monday, refreshKey]);

  return (
    <Card title={t("Availability", "التوفر")}>
      <div className="week-nav">
        <Button variant="secondary" aria-label={t("Previous week", "الأسبوع السابق")} onClick={() => setMonday((d) => addDays(d, -7))}>
          {t("←", "→")}
        </Button>
        <span className="tabular">{t("Week of", "أسبوع")} {formatDay(isoDate(monday), locale)}</span>
        <Button variant="secondary" aria-label={t("Next week", "الأسبوع التالي")} onClick={() => setMonday((d) => addDays(d, 7))}>
          {t("→", "←")}
        </Button>
      </div>
      {week ? <WeekAvailabilityView week={week} /> : <p className="muted">{t("Loading…", "جارٍ التحميل…")}</p>}
    </Card>
  );
}

export function PersonPanel(props: Omit<Props, "onChanged"> & { onChanged: () => void }) {
  const [refreshKey, setRefreshKey] = useState(0);
  const changed = () => {
    setRefreshKey((k) => k + 1);
    props.onChanged();
  };
  const p = { ...props, onChanged: changed };
  const t = useT();
  return (
    <div className="stack" aria-label={t(`Details for ${personName(props.person)}`, `تفاصيل ${personName(props.person)}`)}>
      <ProfileSection key={`p-${props.person.membership_id}`} {...p} />
      <SkillsSection {...p} />
      <WeekSection {...p} refreshKey={refreshKey} />
      <ScheduleSection key={`s-${props.person.membership_id}`} {...p} />
      <TimeOffSection {...p} />
    </div>
  );
}
