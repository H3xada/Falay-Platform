import type { Person } from "@zorvak/api-client";

export const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] as const;
export const WEEKDAY_NAMES = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
] as const;

export function personName(p: Pick<Person, "display_name" | "email">): string {
  return p.display_name?.trim() || p.email.split("@")[0] || p.email;
}

/** Local calendar date as YYYY-MM-DD (no UTC shift). */
export function isoDate(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export function mondayOf(d: Date): Date {
  const copy = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const shift = (copy.getDay() + 6) % 7; // Monday = 0
  copy.setDate(copy.getDate() - shift);
  return copy;
}

export function addDays(d: Date, days: number): Date {
  const copy = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  copy.setDate(copy.getDate() + days);
  return copy;
}

export function formatHours(h: number, locale: "en" | "ar" = "en"): string {
  const n = Number.isInteger(h) ? String(h) : h.toFixed(2).replace(/0$/, "");
  return locale === "ar" ? `${n} س` : `${n}h`;
}

export function formatDay(iso: string, locale?: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y ?? 0, (m ?? 1) - 1, d ?? 1).toLocaleDateString(locale, {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
}
