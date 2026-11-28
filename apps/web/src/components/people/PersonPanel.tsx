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

const KINDS: TimeOffKind[] = ["leave", "holiday", "training", "other"];
const KIND_LABEL: Record<TimeOffKind, string> = {
  leave: "Leave",
  holiday: "Holiday",
  training: "Training",
  other: "Other",
};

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
      m.ok("Profile saved.");
      onChanged();
    }
  }

  return (
    <Card title="Profile">
      <form onSubmit={save} className="form" noValidate>
        {m.msg && <Alert tone={m.msg.tone}>{m.msg.text}</Alert>}
        <TextField
          label="Display name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          disabled={!canEditName}
          placeholder={person.email.split("@")[0]}
        />
        <TextField
          label="Job title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          disabled={!canManage}
          hint={canManage ? undefined : "Set by an admin or manager."}
        />
        <p className="muted">
          {person.email} · {person.role}
          {!person.active && " · deactivated"}
        </p>
        {canEditName && (
          <Button type="submit" busy={busy}>
            Save profile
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
    <Card title="Skills">
      <p className="muted">
        Only <strong>verified</strong> skills count when Falay suggests who could take a task.
        {isSelf && !canManage && " Skills you add stay unverified until a manager confirms them."}
      </p>
      {m.msg && <Alert tone={m.msg.tone}>{m.msg.text}</Alert>}
      {person.skills.length === 0 ? (
        <p className="muted">No skills recorded yet.</p>
      ) : (
        <ul className="chip-list">
          {person.skills.map((s) => (
            <li key={s.skill_id} className="chip" data-status={s.status}>
              <span>{s.name}</span>
              <span className="chip__status">{s.status === "verified" ? "Verified" : "Unverified"}</span>
              {canManage && (
                <button type="button" className="link-button" onClick={() => void put(s.skill_id, s.status !== "verified")}>
                  {s.status === "verified" ? "Unverify" : "Verify"}
                </button>
              )}
              {(canManage || s.status !== "verified") && (
                <button
                  type="button"
                  className="link-button"
                  aria-label={`Remove ${s.name}`}
                  onClick={() => void remove(s.skill_id)}
                >
                  Remove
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
              ? "The workspace skill directory is empty. Admins and managers can add skills in Settings."
              : "All directory skills are already on this profile."}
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
              <label htmlFor={`skill-${person.membership_id}`}>Add a skill</label>
              <select id={`skill-${person.membership_id}`} value={skillId} onChange={(e) => setSkillId(e.target.value)}>
                <option value="">Choose…</option>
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
                Mark as verified
              </label>
            )}
            <Button type="submit" variant="secondary" disabled={!skillId}>
              {canManage ? "Add skill" : "Claim skill"}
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
    if (response.status === 202) m.ok("Sent to your manager for approval. Your current schedule stays until then.");
    else {
      m.ok("Schedule saved.");
      onChanged();
    }
  }

  const total = hours.reduce((sum, h) => sum + (Number(h) || 0), 0);

  return (
    <Card title="Weekly task hours">
      <p className="muted">
        Hours realistically available for planned tasks each day — not total working hours.
      </p>
      {m.msg && <Alert tone={m.msg.tone}>{m.msg.text}</Alert>}
      {schedule?.pending_request && (
        <Alert tone="info">
          A change is waiting for approval:{" "}
          {schedule.pending_request.proposed.map((d) => formatHours(d.task_hours)).join(" · ")}
        </Alert>
      )}
      <form onSubmit={save} className="form" noValidate>
        <div className="schedule-grid">
          {WEEKDAY_NAMES.map((day, i) => (
            <label key={day} className="schedule-grid__day">
              <span>{day.slice(0, 3)}</span>
              <input
                type="number"
                min={0}
                max={24}
                step={0.25}
                inputMode="decimal"
                aria-label={`${day} task hours`}
                value={hours[i]}
                onChange={(e) => setHours((prev) => prev.map((v, j) => (j === i ? e.target.value : v)))}
              />
            </label>
          ))}
        </div>
        <p className="muted tabular">Total: {formatHours(total)} per week</p>
        <Button type="submit" busy={busy}>
          {canManage ? "Save schedule" : "Request change"}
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

  useEffect(() => {
    let cancelled = false;
    void getApiClient()
      .GET("/api/v1/organizations/{org_id}/time-off", {
        params: { path: { org_id: orgId }, query: { membership_id: person.membership_id } },
      })
      .then(({ data }) => {
        if (!cancelled && data) setEntries(data.filter((t) => t.status !== "cancelled"));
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
    m.ok(data.status === "pending" ? "Request sent for approval." : "Time off recorded.");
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
    if (!window.confirm("Cancel this time off?")) return;
    const { error } = await getApiClient().DELETE("/api/v1/organizations/{org_id}/time-off/{entry_id}", {
      params: { path: { org_id: orgId, entry_id: entry.id } },
    });
    if (error) m.fail(error);
    else refresh();
  }

  return (
    <Card title="Time off">
      {m.msg && <Alert tone={m.msg.tone}>{m.msg.text}</Alert>}
      {entries.length === 0 ? (
        <p className="muted">No time off recorded.</p>
      ) : (
        <ul className="entry-list">
          {entries.map((t) => (
            <li key={t.id} className="entry">
              <div>
                <strong>
                  {formatDay(t.start_date)}
                  {t.end_date !== t.start_date && ` – ${formatDay(t.end_date)}`}
                </strong>
                <span className="muted">
                  {" "}
                  · {KIND_LABEL[t.kind]} · {t.hours_per_day ? `${formatHours(t.hours_per_day)}/day` : "full day"}
                </span>
              </div>
              <div className="entry__actions">
                <span className="status-tag" data-status={t.status}>
                  {t.status}
                </span>
                {canManage && t.status === "pending" && (
                  <>
                    <Button variant="secondary" onClick={() => void decide(t, true)}>
                      Approve
                    </Button>
                    <Button variant="quiet" onClick={() => void decide(t, false)}>
                      Reject
                    </Button>
                  </>
                )}
                {(canManage ? t.status !== "rejected" : t.status === "pending") && (
                  <Button variant="quiet" onClick={() => void cancel(t)}>
                    Cancel
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={add} className="form form--inline" noValidate>
        <TextField label="From" type="date" value={start} onChange={(e) => setStart(e.target.value)} required />
        <TextField label="To" type="date" value={end} onChange={(e) => setEnd(e.target.value)} hint="Optional" />
        <TextField
          label="Hours per day"
          type="number"
          min={0.25}
          max={24}
          step={0.25}
          value={partial}
          onChange={(e) => setPartial(e.target.value)}
          hint="Empty = full day"
        />
        <div className="field">
          <label htmlFor={`kind-${person.membership_id}`}>Type</label>
          <select id={`kind-${person.membership_id}`} value={kind} onChange={(e) => setKind(e.target.value as TimeOffKind)}>
            {KINDS.map((k) => (
              <option key={k} value={k}>
                {KIND_LABEL[k]}
              </option>
            ))}
          </select>
        </div>
        <Button type="submit" variant="secondary" disabled={!start}>
          {canManage ? "Add time off" : "Request time off"}
        </Button>
      </form>
    </Card>
  );
}

// ---------- this week ----------
function WeekSection({ orgId, person, refreshKey }: Props & { refreshKey: number }) {
  const [monday, setMonday] = useState(() => mondayOf(new Date()));
  const [week, setWeek] = useState<WeekAvailability | null>(null);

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
    <Card title="Availability">
      <div className="week-nav">
        <Button variant="secondary" aria-label="Previous week" onClick={() => setMonday((d) => addDays(d, -7))}>
          ←
        </Button>
        <span className="tabular">Week of {formatDay(isoDate(monday))}</span>
        <Button variant="secondary" aria-label="Next week" onClick={() => setMonday((d) => addDays(d, 7))}>
          →
        </Button>
      </div>
      {week ? <WeekAvailabilityView week={week} /> : <p className="muted">Loading…</p>}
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
  return (
    <div className="stack" aria-label={`Details for ${personName(props.person)}`}>
      <ProfileSection key={`p-${props.person.membership_id}`} {...p} />
      <SkillsSection {...p} />
      <WeekSection {...p} refreshKey={refreshKey} />
      <ScheduleSection key={`s-${props.person.membership_id}`} {...p} />
      <TimeOffSection {...p} />
    </div>
  );
}
