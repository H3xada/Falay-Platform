"use client";

import { describeError, type Person, type ScheduleRequest, type TimeOff } from "@zorvak/api-client";
import { useEffect, useState } from "react";

import { Alert, Button, Card } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { formatDay, formatHours, personName } from "@/lib/people";
import { usePreferences, useT } from "@/lib/preferences";

/** Manager inbox: pending schedule changes and time-off requests. */
export function RequestsPanel({
  orgId,
  people,
  refreshKey,
  onDecided,
}: {
  orgId: string;
  people: Person[];
  refreshKey: number;
  onDecided: () => void;
}) {
  const [schedules, setSchedules] = useState<ScheduleRequest[]>([]);
  const [timeOff, setTimeOff] = useState<TimeOff[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const byId = new Map(people.map((p) => [p.membership_id, p]));
  const { locale } = usePreferences();
  const t = useT();
  const h = (n: number) => formatHours(n, locale);
  const day = (iso: string) => formatDay(iso, locale);
  const name = (id: string) => {
    const p = byId.get(id);
    return p ? personName(p) : t("Unknown", "غير معروف");
  };

  useEffect(() => {
    let cancelled = false;
    const client = getApiClient();
    void Promise.all([
      client.GET("/api/v1/organizations/{org_id}/schedule-requests", {
        params: { path: { org_id: orgId }, query: { status: "pending" } },
      }),
      client.GET("/api/v1/organizations/{org_id}/time-off", {
        params: { path: { org_id: orgId }, query: { status: "pending" } },
      }),
    ]).then(([s, off]) => {
      if (cancelled) return;
      setSchedules(s.data ?? []);
      setTimeOff(off.data ?? []);
    });
    return () => {
      cancelled = true;
    };
  }, [orgId, refreshKey, version]);

  async function decideSchedule(id: string, approve: boolean) {
    const { error: e } = await getApiClient().POST(
      "/api/v1/organizations/{org_id}/schedule-requests/{request_id}/decision",
      { params: { path: { org_id: orgId, request_id: id } }, body: { approve } },
    );
    after(e);
  }

  async function decideTimeOff(id: string, approve: boolean) {
    const { error: e } = await getApiClient().POST("/api/v1/organizations/{org_id}/time-off/{entry_id}/decision", {
      params: { path: { org_id: orgId, entry_id: id } },
      body: { approve },
    });
    after(e);
  }

  function after(e: unknown) {
    setError(e ? describeError(e).message : null);
    setVersion((v) => v + 1);
    onDecided();
  }

  const count = schedules.length + timeOff.length;
  return (
    <Card title={`${t("Requests", "الطلبات")}${count ? ` (${count})` : ""}`}>
      {error && <Alert>{error}</Alert>}
      {count === 0 && <p className="muted">{t("Nothing waiting for approval.", "لا شيء بانتظار الموافقة.")}</p>}
      <ul className="entry-list">
        {schedules.map((r) => (
          <li key={r.id} className="entry">
            <div>
              <strong>{name(r.membership_id)}</strong>
              <span className="muted"> · {t("new weekly task hours:", "ساعات المهام الأسبوعية الجديدة:")} </span>
              <span className="tabular">{r.proposed.map((d) => h(d.task_hours)).join(" · ")}</span>
            </div>
            <div className="entry__actions">
              <Button variant="secondary" onClick={() => void decideSchedule(r.id, true)}>
                {t("Approve", "موافقة")}
              </Button>
              <Button variant="quiet" onClick={() => void decideSchedule(r.id, false)}>
                {t("Reject", "رفض")}
              </Button>
            </div>
          </li>
        ))}
        {timeOff.map((entry) => (
          <li key={entry.id} className="entry">
            <div>
              <strong>{name(entry.membership_id)}</strong>
              <span className="muted">
                {" "}
                · {t("time off", "إجازة")} {day(entry.start_date)}
                {entry.end_date !== entry.start_date && ` – ${day(entry.end_date)}`} ·{" "}
                {entry.hours_per_day ? t(`${h(entry.hours_per_day)}/day`, `${h(entry.hours_per_day)} يومياً`) : t("full day", "يوم كامل")}
              </span>
            </div>
            <div className="entry__actions">
              <Button variant="secondary" onClick={() => void decideTimeOff(entry.id, true)}>
                {t("Approve", "موافقة")}
              </Button>
              <Button variant="quiet" onClick={() => void decideTimeOff(entry.id, false)}>
                {t("Reject", "رفض")}
              </Button>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
