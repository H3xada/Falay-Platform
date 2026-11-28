export type NavIcon = "overview" | "tasks" | "team" | "intelligence" | "mywork" | "settings";

export interface NavItem {
  href: string;
  label: string;
  icon: NavIcon;
  /** Shown in the condensed mobile bottom bar. */
  mobile: boolean;
}

export const NAV_ITEMS: readonly NavItem[] = [
  { href: "/", label: "Overview", icon: "overview", mobile: true },
  { href: "/tasks", label: "Tasks", icon: "tasks", mobile: true },
  { href: "/team", label: "Team", icon: "team", mobile: true },
  { href: "/intelligence", label: "Intelligence", icon: "intelligence", mobile: false },
  { href: "/my-work", label: "My Work", icon: "mywork", mobile: true },
  { href: "/settings", label: "Settings", icon: "settings", mobile: true },
];

export function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}
