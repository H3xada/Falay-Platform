"use client";

import type { WeekAvailability } from "@zorvak/api-client";

import { formatDay, formatHours } from "@/lib/people";

/** Per-day bars with exact numbers in text — the bar is never the only signal. */
export function WeekAvailabilityView({ week }: { week: WeekAvailability }) {
  const max = Math.max(1, ...week.days.map((d) => d.scheduled_hours));
  return (
    <div className="week">
      <p className="week__summary">
        <strong className="tabular">{formatHours(week.available_hours)}</strong> available for tasks
        <span className="muted">
          {" "}
          of {formatHours(week.scheduled_hours)} scheduled
          {week.unavailable_hours > 0 && ` · ${formatHours(week.unavailable_hours)} unavailable`}
        </span>
      </p>
      <table className="week__table">
        <caption className="visually-hidden">Task-available hours per day</caption>
        <thead>
          <tr>
            <th scope="col">Day</th>
            <th scope="col">Available</th>
            <th scope="col" aria-hidden="true" />
          </tr>
        </thead>
        <tbody>
          {week.days.map((d) => (
            <tr key={d.day}>
              <th scope="row">{formatDay(d.day)}</th>
              <td className="tabular">
                {formatHours(d.available_hours)}
                <span className="muted"> / {formatHours(d.scheduled_hours)}</span>
                {d.notes.length > 0 && <div className="week__note">{d.notes.join(" · ")}</div>}
              </td>
              <td aria-hidden="true" className="week__barcell">
                <div className="bar">
                  <div
                    className="bar__scheduled"
                    style={{ width: `${(d.scheduled_hours / max) * 100}%` }}
                  >
                    <div
                      className="bar__available"
                      style={{
                        width: `${d.scheduled_hours ? (d.available_hours / d.scheduled_hours) * 100 : 0}%`,
                      }}
                    />
                  </div>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
