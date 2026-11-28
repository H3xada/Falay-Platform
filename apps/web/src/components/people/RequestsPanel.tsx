"use client";

import { describeError, type Person, type ScheduleRequest, type TimeOff } from "@zorvak/api-client";
import { useEffect, useState } from "react";

import { Alert, Button, Card } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { formatDay, formatHours, personName } from "@/lib/people";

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
  const name = (id: string) => {
    const p = byId.get(id);
    return p ? personName(p) : "Unknown";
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
    ]).then(([s, t]) => {
      if (cancelled) return;
      setSchedules(s.data ?? []);
      setTimeOff(t.data ?? []);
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
    <Card title={`Requests${count ? ` (${count})` : ""}`}>
      {error && <Alert>{error}</Alert>}
      {count === 0 && <p className="muted">Nothing waiting for approval.</p>}
      <ul className="entry-list">
        {schedules.map((r) => (
          <li key={r.id} className="entry">
            <div>
              <strong>{name(r.membership_id)}</strong>
              <span className="muted"> · new weekly task hours: </span>
              <span className="tabular">{r.proposed.map((d) => formatHours(d.task_hours)).join(" · ")}</span>
            </div>
            <div className="entry__actions">
              <Button variant="secondary" onClick={() => void decideSchedule(r.id, true)}>
                Approve
              </Button>
              <Button variant="quiet" onClick={() => void decideSchedule(r.id, false)}>
                Reject
              </Button>
            </div>
          </li>
        ))}
        {timeOff.map((t) => (
          <li key={t.id} className="entry">
            <div>
              <strong>{name(t.membership_id)}</strong>
              <span className="muted">
                {" "}
                · time off {formatDay(t.start_date)}
                {t.end_date !== t.start_date && ` – ${formatDay(t.end_date)}`} ·{" "}
                {t.hours_per_day ? `${formatHours(t.hours_per_day)}/day` : "full day"}
              </span>
            </div>
            <div className="entry__actions">
              <Button variant="secondary" onClick={() => void decideTimeOff(t.id, true)}>
                Approve
              </Button>
              <Button variant="quiet" onClick={() => void decideTimeOff(t.id, false)}>
                Reject
              </Button>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
