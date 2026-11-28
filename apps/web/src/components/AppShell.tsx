"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { ApiStatus } from "@/components/ApiStatus";
import { BrandMark } from "@/components/BrandMark";
import { Icon } from "@/components/Icon";
import { NAV_ITEMS, isActive } from "@/lib/navigation";

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname() ?? "/";

  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>

      <aside className="sidebar">
        <Link href="/" className="brand" aria-label="Falay — Overview">
          <BrandMark />
          <span className="brand__name" aria-hidden="true">
            falay
          </span>
        </Link>

        <div className="workspace-switcher" aria-label="Current workspace">
          <span className="workspace-switcher__label">Workspace</span>
          <span className="workspace-switcher__value">Not signed in</span>
        </div>

        <nav aria-label="Primary" className="sidebar__nav">
          <ul>
            {NAV_ITEMS.map((item) => {
              const active = isActive(pathname, item.href);
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className="nav-link"
                    aria-current={active ? "page" : undefined}
                  >
                    <Icon name={item.icon} />
                    <span>{item.label}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="sidebar__footer">
          <ApiStatus />
        </div>
      </aside>

      <main id="main" className="content" tabIndex={-1}>
        {children}
      </main>

      <nav aria-label="Primary mobile" className="bottom-nav">
        <ul>
          {NAV_ITEMS.filter((i) => i.mobile).map((item) => {
            const active = isActive(pathname, item.href);
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className="bottom-nav__link"
                  aria-current={active ? "page" : undefined}
                >
                  <Icon name={item.icon} />
                  <span>{item.label}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    </div>
  );
}
