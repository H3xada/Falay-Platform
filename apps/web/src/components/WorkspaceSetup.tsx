"use client";

import { describeError, type Holiday, type Person, type Skill, type Team } from "@zorvak/api-client";
import { useEffect, useState, type FormEvent } from "react";

import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { formatDay, personName } from "@/lib/people";
import { usePreferences, useT } from "@/lib/preferences";
import { useSession } from "@/lib/session";

/** Skill directory, holidays and teams. Admins and managers only (the API enforces it too). */
export function WorkspaceSetup() {
  const { workspace } = useSession();
  const orgId = workspace?.organization_id;
  const canManage = workspace?.role === "admin" || workspace?.role === "manager";
  const [skills, setSkills] = useState<Skill[]>([]);
  const [holidays, setHolidays] = useState<Holiday[]>([]);
  const [teams, setTeams] = useState<Team[]>([]);
  const [people, setPeople] = useState<Person[]>([]);
  const [version, setVersion] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const [skillName, setSkillName] = useState("");
  const [skillCategory, setSkillCategory] = useState("");
  const [holidayDay, setHolidayDay] = useState("");
  const [holidayName, setHolidayName] = useState("");
  const [teamName, setTeamName] = useState("");
  const [teamManager, setTeamManager] = useState("");
  const [teamToStaff, setTeamToStaff] = useState("");
  const [memberToAdd, setMemberToAdd] = useState("");
  const t = useT();
  const { locale } = usePreferences();

  useEffect(() => {
    if (!orgId || !canManage) return;
    let cancelled = false;
    const client = getApiClient();
    const path = { params: { path: { org_id: orgId } } };
    void Promise.all([
      client.GET("/api/v1/organizations/{org_id}/skills", path),
      client.GET("/api/v1/organizations/{org_id}/holidays", path),
      client.GET("/api/v1/organizations/{org_id}/teams", path),
      client.GET("/api/v1/organizations/{org_id}/people", path),
    ]).then(([s, h, tm, p]) => {
      if (cancelled) return;
      setSkills(s.data ?? []);
      setHolidays(h.data ?? []);
      setTeams(tm.data ?? []);
      setPeople(p.data ?? []);
    });
    return () => {
      cancelled = true;
    };
  }, [orgId, canManage, version]);

  if (!orgId || !canManage) return null;

  const done = (e: unknown) => {
    setError(e ? describeError(e).message : null);
    setVersion((v) => v + 1);
    return !e;
  };
  const path = { path: { org_id: orgId } };
  const managers = people.filter((p) => p.active && (p.role === "admin" || p.role === "manager"));
  const byId = new Map(people.map((p) => [p.membership_id, p]));

  async function addSkill(event: FormEvent) {
    event.preventDefault();
    const { error: e } = await getApiClient().POST("/api/v1/organizations/{org_id}/skills", {
      params: path,
      body: { name: skillName, category: skillCategory || null },
    });
    if (done(e)) {
      setSkillName("");
      setSkillCategory("");
    }
  }

  async function addHoliday(event: FormEvent) {
    event.preventDefault();
    const { error: e } = await getApiClient().POST("/api/v1/organizations/{org_id}/holidays", {
      params: path,
      body: { day: holidayDay, name: holidayName },
    });
    if (done(e)) {
      setHolidayDay("");
      setHolidayName("");
    }
  }

  async function removeHoliday(h: Holiday) {
    if (!window.confirm(t(`Remove the holiday "${h.name}"?`, `إزالة العطلة "${h.name}"؟`))) return;
    const { error: e } = await getApiClient().DELETE("/api/v1/organizations/{org_id}/holidays/{holiday_id}", {
      params: { path: { org_id: orgId!, holiday_id: h.id } },
    });
    done(e);
  }

  async function addTeam(event: FormEvent) {
    event.preventDefault();
    const { error: e } = await getApiClient().POST("/api/v1/organizations/{org_id}/teams", {
      params: path,
      body: { name: teamName, manager_membership_id: teamManager || null },
    });
    if (done(e)) {
      setTeamName("");
      setTeamManager("");
    }
  }

  async function staff(event: FormEvent) {
    event.preventDefault();
    const { error: e } = await getApiClient().PUT("/api/v1/organizations/{org_id}/teams/{team_id}/members/{membership_id}", {
      params: { path: { org_id: orgId!, team_id: teamToStaff, membership_id: memberToAdd } },
    });
    if (done(e)) setMemberToAdd("");
  }

  async function unstaff(team: Team, membershipId: string) {
    const { error: e } = await getApiClient().DELETE(
      "/api/v1/organizations/{org_id}/teams/{team_id}/members/{membership_id}",
      { params: { path: { org_id: orgId!, team_id: team.id, membership_id: membershipId } } },
    );
    done(e);
  }

  return (
    <div className="stack">
      {error && <Alert>{error}</Alert>}

      <Card title={t("Skills", "المهارات")}>
        <p className="muted">{t("The list of skills people can have and tasks can require.", "قائمة المهارات التي يمكن أن يمتلكها الأشخاص وتتطلبها المهام.")}</p>
        {skills.length > 0 && (
          <ul className="chip-list">
            {skills.map((s) => (
              <li key={s.id} className="chip">
                {s.name}
                {s.category && <span className="chip__status">{s.category}</span>}
              </li>
            ))}
          </ul>
        )}
        <form onSubmit={addSkill} className="form form--inline" noValidate>
          <TextField label={t("Skill", "المهارة")} value={skillName} onChange={(e) => setSkillName(e.target.value)} required />
          <TextField label={t("Category", "الفئة")} value={skillCategory} onChange={(e) => setSkillCategory(e.target.value)} hint={t("Optional", "اختياري")} />
          <Button type="submit" variant="secondary" disabled={!skillName.trim()}>
            {t("Add skill", "إضافة مهارة")}
          </Button>
        </form>
      </Card>

      <Card title={t("Holidays", "العطلات")}>
        <p className="muted">{t("Days off for everyone. Nobody has task hours on these days.", "أيام إجازة للجميع. لا توجد ساعات مهام لأحد في هذه الأيام.")}</p>
        {holidays.length > 0 && (
          <ul className="entry-list">
            {holidays.map((h) => (
              <li key={h.id} className="entry">
                <span>
                  <strong>{formatDay(h.day, locale)}</strong> <span className="muted">· {h.name}</span>
                </span>
                <Button variant="quiet" onClick={() => void removeHoliday(h)}>
                  {t("Remove", "إزالة")}
                </Button>
              </li>
            ))}
          </ul>
        )}
        <form onSubmit={addHoliday} className="form form--inline" noValidate>
          <TextField label={t("Date", "التاريخ")} type="date" value={holidayDay} onChange={(e) => setHolidayDay(e.target.value)} required />
          <TextField label={t("Name", "الاسم")} value={holidayName} onChange={(e) => setHolidayName(e.target.value)} required />
          <Button type="submit" variant="secondary" disabled={!holidayDay || !holidayName.trim()}>
            {t("Add holiday", "إضافة عطلة")}
          </Button>
        </form>
      </Card>

      <Card title={t("Teams", "الفرق")}>
        {teams.length === 0 && <p className="muted">{t("No teams yet.", "لا توجد فرق بعد.")}</p>}
        <ul className="entry-list">
          {teams.map((team) => (
            <li key={team.id} className="entry entry--stacked">
              <div>
                <strong>{team.name}</strong>
                <span className="muted">
                  {" "}
                  · {t("manager:", "المدير:")}{" "}
                  {team.manager_membership_id && byId.get(team.manager_membership_id)
                    ? personName(byId.get(team.manager_membership_id)!)
                    : t("none", "لا يوجد")}
                </span>
              </div>
              <ul className="chip-list">
                {team.member_ids.map((id) => (
                  <li key={id} className="chip">
                    {byId.get(id) ? personName(byId.get(id)!) : t("Unknown", "غير معروف")}
                    <button
                      type="button"
                      className="link-button"
                      aria-label={t(`Remove from ${team.name}`, `إزالة من ${team.name}`)}
                      onClick={() => void unstaff(team, id)}
                    >
                      {t("Remove", "إزالة")}
                    </button>
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
        <form onSubmit={addTeam} className="form form--inline" noValidate>
          <TextField label={t("New team", "فريق جديد")} value={teamName} onChange={(e) => setTeamName(e.target.value)} required />
          <div className="field">
            <label htmlFor="team-manager">{t("Manager", "المدير")}</label>
            <select id="team-manager" value={teamManager} onChange={(e) => setTeamManager(e.target.value)}>
              <option value="">{t("None", "لا يوجد")}</option>
              {managers.map((p) => (
                <option key={p.membership_id} value={p.membership_id}>
                  {personName(p)}
                </option>
              ))}
            </select>
          </div>
          <Button type="submit" variant="secondary" disabled={!teamName.trim()}>
            {t("Create team", "إنشاء فريق")}
          </Button>
        </form>
        {teams.length > 0 && (
          <form onSubmit={staff} className="form form--inline" noValidate>
            <div className="field">
              <label htmlFor="staff-team">{t("Team", "الفريق")}</label>
              <select id="staff-team" value={teamToStaff} onChange={(e) => setTeamToStaff(e.target.value)}>
                <option value="">{t("Choose…", "اختر…")}</option>
                {teams.map((team) => (
                  <option key={team.id} value={team.id}>
                    {team.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="staff-person">{t("Person", "الشخص")}</label>
              <select id="staff-person" value={memberToAdd} onChange={(e) => setMemberToAdd(e.target.value)}>
                <option value="">{t("Choose…", "اختر…")}</option>
                {people
                  .filter((p) => p.active)
                  .map((p) => (
                    <option key={p.membership_id} value={p.membership_id}>
                      {personName(p)}
                    </option>
                  ))}
              </select>
            </div>
            <Button type="submit" variant="secondary" disabled={!teamToStaff || !memberToAdd}>
              {t("Add to team", "إضافة إلى الفريق")}
            </Button>
          </form>
        )}
      </Card>
    </div>
  );
}
