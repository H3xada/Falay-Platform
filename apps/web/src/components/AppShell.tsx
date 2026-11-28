"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";

import { ApiStatus } from "@/components/ApiStatus";
import { BrandMark } from "@/components/BrandMark";
import { Icon } from "@/components/Icon";
import { Alert, Button } from "@/components/ui";
import { NAV_ITEMS, isActive } from "@/lib/navigation";
import { PreferenceControls, usePreferences } from "@/lib/preferences";
import { useSession } from "@/lib/session";

/** Routes that work without a session (they render without the app chrome). */
export const PUBLIC_ROUTES = ["/sign-in", "/invite"];

function isPublic(pathname: string): boolean {
  return PUBLIC_ROUTES.some((r) => pathname === r || pathname.startsWith(`${r}/`));
}

function WorkspaceSwitcher() {
  const { me, workspace, selectWorkspace } = useSession();
  const { locale } = usePreferences();
  const label = locale === "ar" ? "مساحة العمل" : "Workspace";
  const role = workspace ? (locale === "ar" ? ({ admin: "مسؤول", manager: "مدير", employee: "موظف" }[workspace.role]) : workspace.role) : "";
  const list = me?.workspaces ?? [];
  if (!workspace) {
    return (
      <div className="workspace-switcher">
        <span className="workspace-switcher__label">{label}</span>
        <span className="workspace-switcher__value">{locale === "ar" ? "لا توجد بعد" : "None yet"}</span>
      </div>
    );
  }
  if (list.length < 2) {
    return (
      <div className="workspace-switcher">
        <span className="workspace-switcher__label">{label} · {role}</span>
        <span className="workspace-switcher__value">{workspace.name}</span>
      </div>
    );
  }
  return (
    <label className="workspace-switcher">
      <span className="workspace-switcher__label">{label} · {role}</span>
      <select
        className="workspace-switcher__select"
        value={workspace.organization_id}
        onChange={(e) => selectWorkspace(e.target.value)}
      >
        {list.map((w) => (
          <option key={w.organization_id} value={w.organization_id}>
            {w.name}
          </option>
        ))}
      </select>
    </label>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname() ?? "/";
  const router = useRouter();
  const session = useSession();
  const publicRoute = isPublic(pathname);
  const { locale } = usePreferences();
  const ar = locale === "ar";
  const navItems = NAV_ITEMS.filter((item) => session.workspace?.role !== "employee" || item.href !== "/intelligence");
  const navLabel = (label: string) => ar ? ({ Overview: "عبء العمل", Tasks: "المهام", Team: "الفريق", Intelligence: "الذكاء", "My Work": "عملي", Settings: "الإعدادات" }[label] ?? label) : label;


  useEffect(() => {
    if (!publicRoute && session.status === "signed-out") {
      router.replace(`/sign-in?next=${encodeURIComponent(pathname)}`);
    }
  }, [publicRoute, session.status, pathname, router]);

  if (publicRoute) {
    return (
      <main id="main" className="auth-layout" tabIndex={-1}>
        {children}
      </main>
    );
  }

  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        {ar ? "انتقل إلى المحتوى" : "Skip to content"}
      </a>

      <aside className="sidebar">
        <Link href="/" className="brand" aria-label={ar ? "falay فلي — عبء العمل" : "Falay — Overview"}>
          <BrandMark />
          <span className="brand__name" aria-hidden="true">
            falay
          </span>
        </Link>

        <WorkspaceSwitcher />

        <nav aria-label={ar ? "التنقل الرئيسي" : "Primary"} className="sidebar__nav">
          <ul>
            {navItems.map((item) => {
              const active = isActive(pathname, item.href);
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className="nav-link"
                    aria-current={active ? "page" : undefined}
                  >
                    <Icon name={item.icon} />
                    <span>{navLabel(item.label)}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="sidebar__footer">
          {session.me && (
            <div className="account">
              <span className="account__email" title={session.me.email}>
                {session.me.email}
              </span>
              <Button variant="quiet" onClick={() => void session.signOut()}>
                {ar ? "تسجيل الخروج" : "Sign out"}
              </Button>
            </div>
          )}
          <ApiStatus />
        </div>
      </aside>

      <main id="main" className="content" tabIndex={-1}>
        <PreferenceControls />
        {session.status === "offline" ? (
          <Alert>
            {ar ? "تعذّر الاتصال بالخادم. تحقق من الاتصال ثم " : "Falay cannot reach its server. Check the connection and "}
            <button type="button" className="link-button" onClick={() => void session.refresh()}>
              {ar ? "حاول مرة أخرى" : "try again"}
            </button>
            .
          </Alert>
        ) : session.status === "signed-in" ? (
          children
        ) : (
          <p className="muted" role="status">
            {ar ? "جارٍ التحميل…" : "Loading…"}
          </p>
        )}
      </main>

      <nav aria-label={ar ? "التنقل الرئيسي للجوال" : "Primary mobile"} className="bottom-nav">
        <ul>
          {navItems.filter((i) => i.mobile).map((item) => {
            const active = isActive(pathname, item.href);
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className="bottom-nav__link"
                  aria-current={active ? "page" : undefined}
                >
                  <Icon name={item.icon} />
                  <span>{navLabel(item.label)}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    </div>
  );
}
