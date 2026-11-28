"use client";

import type { Person, Skill, Team } from "@zorvak/api-client";
import { useEffect, useState } from "react";

import { PageHeader } from "@/components/PageHeader";
import { PersonPanel } from "@/components/people/PersonPanel";
import { RequestsPanel } from "@/components/people/RequestsPanel";
import { Card } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { personName } from "@/lib/people";
import { useT } from "@/lib/preferences";
import { useSession } from "@/lib/session";

interface Data {
  people: Person[];
  skills: Skill[];
  teams: Team[];
}

export function TeamPage() {
  const { workspace } = useSession();
  const t = useT();
  const [data, setData] = useState<Data | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const orgId = workspace?.organization_id;
  const canManage = workspace?.role === "admin" || workspace?.role === "manager";

  useEffect(() => {
    if (!orgId) return;
    let cancelled = false;
    const client = getApiClient();
    const path = { params: { path: { org_id: orgId } } };
    void Promise.all([
      client.GET("/api/v1/organizations/{org_id}/people", path),
      client.GET("/api/v1/organizations/{org_id}/skills", path),
      client.GET("/api/v1/organizations/{org_id}/teams", path),
    ]).then(([p, s, t]) => {
      if (!cancelled) setData({ people: p.data ?? [], skills: s.data ?? [], teams: t.data ?? [] });
    });
    return () => {
      cancelled = true;
    };
  }, [orgId, refreshKey]);

  if (!workspace || !orgId) {
    return (
      <>
        <PageHeader title={t("Team", "الفريق")} />
        <Card title={t("No workspace yet", "لا توجد مساحة عمل بعد")}>
          <p className="muted">{t("Create a workspace on the Overview page first.", "أنشئ مساحة عمل من الصفحة الرئيسية أولاً.")}</p>
        </Card>
      </>
    );
  }

  const people = data?.people ?? [];
  const current =
    people.find((p) => p.membership_id === selected) ??
    people.find((p) => p.membership_id === workspace.membership_id) ??
    people[0];
  const teamName = new Map((data?.teams ?? []).map((t) => [t.id, t.name]));
  const changed = () => setRefreshKey((k) => k + 1);

  return (
    <>
      <PageHeader
        title={t("Team", "الفريق")}
        description={
          canManage
            ? t("People, verified skills and the hours they realistically have for tasks.", "الأشخاص ومهاراتهم الموثقة والساعات المتاحة لهم فعلياً للمهام.")
            : t("Your profile, skills, schedule and time off.", "ملفك ومهاراتك وجدولك وإجازاتك.")
        }
      />
      {!data ? (
        <p className="muted" role="status">
          {t("Loading…", "جارٍ التحميل…")}
        </p>
      ) : (
        <div className="split">
          {canManage && (
            <div className="stack split__list">
              <RequestsPanel orgId={orgId} people={people} refreshKey={refreshKey} onDecided={changed} />
              <Card title={t(`People (${people.length})`, `الأشخاص (${people.length})`)}>
                <ul className="people-list">
                  {people.map((p) => (
                    <li key={p.membership_id}>
                      <button
                        type="button"
                        className="person-row"
                        aria-current={p.membership_id === current?.membership_id ? "true" : undefined}
                        onClick={() => setSelected(p.membership_id)}
                      >
                        <span className="person-row__name">
                          {personName(p)}
                          {!p.active && <span className="muted"> · {t("deactivated", "معطّل")}</span>}
                        </span>
                        <span className="muted">
                          {[p.job_title, ...p.team_ids.map((id) => teamName.get(id))].filter(Boolean).join(" · ") ||
                            t(p.role, { admin: "مسؤول", manager: "مدير", employee: "موظف" }[p.role] ?? p.role)}
                        </span>
                        <span className="person-row__skills muted">
                          {t(`${p.skills.filter((s) => s.status === "verified").length} verified skill${p.skills.filter((s) => s.status === "verified").length === 1 ? "" : "s"}`,
                            `مهارات موثقة: ${p.skills.filter((s) => s.status === "verified").length}`)}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              </Card>
            </div>
          )}
          <div className="split__detail">
            {current && (
              <PersonPanel
                key={current.membership_id}
                orgId={orgId}
                person={current}
                canManage={canManage}
                isSelf={current.membership_id === workspace.membership_id}
                skills={data.skills}
                onChanged={changed}
              />
            )}
          </div>
        </div>
      )}
    </>
  );
}
