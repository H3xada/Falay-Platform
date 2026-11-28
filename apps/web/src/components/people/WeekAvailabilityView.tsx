"use client";

import type { WeekAvailability } from "@zorvak/api-client";

import { formatDay, formatHours } from "@/lib/people";
import { usePreferences, useT } from "@/lib/preferences";

/** Per-day bars with exact numbers in text — the bar is never the only signal. */
export function WeekAvailabilityView({ week }: { week: WeekAvailability }) {
  const max = Math.max(1, ...week.days.map((d) => d.scheduled_hours));
  const { locale } = usePreferences();
  const t = useT();
  const h = (n: number) => formatHours(n, locale);
  return (
    <div className="week">
      <p className="week__summary">
        <strong className="tabular">{h(week.available_hours)}</strong> {t("available for tasks", "متاحة للمهام")}
        <span className="muted">
          {" "}
          {t(`of ${h(week.scheduled_hours)} scheduled`, `من ${h(week.scheduled_hours)} مجدولة`)}
          {week.unavailable_hours > 0 && t(` · ${h(week.unavailable_hours)} unavailable`, ` · ${h(week.unavailable_hours)} غير متاحة`)}
        </span>
      </p>
      <table className="week__table">
        <caption className="visually-hidden">{t("Task-available hours per day", "الساعات المتاحة للمهام يومياً")}</caption>
        <thead>
          <tr>
            <th scope="col">{t("Day", "اليوم")}</th>
            <th scope="col">{t("Available", "المتاح")}</th>
            <th scope="col" aria-hidden="true" />
          </tr>
        </thead>
        <tbody>
          {week.days.map((d) => (
            <tr key={d.day}>
              <th scope="row">{formatDay(d.day, locale)}</th>
              <td className="tabular">
                {h(d.available_hours)}
                <span className="muted"> / {h(d.scheduled_hours)}</span>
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
