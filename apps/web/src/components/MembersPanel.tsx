"use client";

import { describeError, type Member, type Role } from "@zorvak/api-client";
import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { useT } from "@/lib/preferences";
import { useSession } from "@/lib/session";

const ROLES: Role[] = ["admin", "manager", "employee"];
const ROLE_PAIRS: Record<Role, [string, string]> = { admin: ["Admin", "مسؤول"], manager: ["Manager", "مدير"], employee: ["Employee", "موظف"] };
function useRoleLabel() {
  const t = useT();
  return (r: Role) => t(...ROLE_PAIRS[r]);
}

type Load = { kind: "loading" } | { kind: "ok"; members: Member[] } | { kind: "error"; message: string };

function InviteForm({ orgId }: { orgId: string }) {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<Role>("employee");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const t = useT();
  const roleLabel = useRoleLabel();

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setLink(null);
    setCopied(false);
    const { data, error: apiError } = await getApiClient().POST(
      "/api/v1/organizations/{org_id}/invites",
      { params: { path: { org_id: orgId } }, body: { email, role } },
    );
    setBusy(false);
    if (!data) {
      setError(describeError(apiError).message);
      return;
    }
    setLink(`${window.location.origin}/invite?token=${encodeURIComponent(data.invite_token)}`);
    setEmail("");
  }

  async function copy() {
    if (!link) return;
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <Card title={t("Invite someone", "دعوة شخص")}>
      <form onSubmit={submit} noValidate className="form form--inline">
        <TextField
          label={t("Email", "البريد الإلكتروني")}
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <div className="field">
          <label htmlFor="invite-role">{t("Role", "الدور")}</label>
          <select id="invite-role" value={role} onChange={(e) => setRole(e.target.value as Role)}>
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {roleLabel(r)}
              </option>
            ))}
          </select>
        </div>
        <Button type="submit" busy={busy}>
          {t("Create invite link", "إنشاء رابط دعوة")}
        </Button>
      </form>
      {error && <Alert>{error}</Alert>}
      {link && (
        <Alert tone="success">
          <p>{t("Share this link privately with the person you invited. It works once and expires in 7 days.", "شارك هذا الرابط بشكل خاص مع الشخص المدعو. يعمل مرة واحدة وتنتهي صلاحيته خلال 7 أيام.")}</p>
          <div className="copy-row">
            <input readOnly value={link} aria-label={t("Invitation link", "رابط الدعوة")} onFocus={(e) => e.target.select()} />
            <Button variant="secondary" onClick={() => void copy()}>
              {copied ? t("Copied", "تم النسخ") : t("Copy", "نسخ")}
            </Button>
          </div>
        </Alert>
      )}
    </Card>
  );
}

export function MembersPanel() {
  const { workspace, me } = useSession();
  const [state, setState] = useState<Load>({ kind: "loading" });
  const [actionError, setActionError] = useState<string | null>(null);
  const t = useT();
  const roleLabel = useRoleLabel();
  const orgId = workspace?.organization_id;
  const canView = workspace?.role === "admin" || workspace?.role === "manager";
  const isAdmin = workspace?.role === "admin";

  const fetchMembers = useCallback(async (): Promise<Load> => {
    if (!orgId) return { kind: "error", message: "No workspace selected. / لم تُحدَّد مساحة عمل." };
    const { data, error } = await getApiClient().GET("/api/v1/organizations/{org_id}/members", {
      params: { path: { org_id: orgId } },
    });
    return data ? { kind: "ok", members: data } : { kind: "error", message: describeError(error).message };
  }, [orgId]);

  useEffect(() => {
    if (!canView) return;
    let cancelled = false;
    void fetchMembers().then((next) => {
      if (!cancelled) setState(next);
    });
    return () => {
      cancelled = true;
    };
  }, [canView, fetchMembers]);

  async function change(member: Member, patch: { role?: Role; active?: boolean }) {
    if (!orgId) return;
    if (
      patch.active === false &&
      !window.confirm(t(`Deactivate ${member.email}? They will immediately lose access to this workspace.`, `تعطيل ${member.email}؟ سيفقد الوصول إلى مساحة العمل فوراً.`))
    ) {
      return;
    }
    setActionError(null);
    const { error } = await getApiClient().PATCH("/api/v1/organizations/{org_id}/members/{membership_id}", {
      params: { path: { org_id: orgId, membership_id: member.membership_id } },
      body: patch,
    });
    if (error) setActionError(describeError(error).message);
    setState(await fetchMembers());
  }

  if (!workspace) {
    return (
      <Card title={t("No workspace yet", "لا توجد مساحة عمل بعد")}>
        <p className="muted">
          {t("Create a workspace on the", "أنشئ مساحة عمل من")} <Link href="/">{t("Overview", "الصفحة الرئيسية")}</Link>{" "}
          {t("page, or ask an admin to invite you to theirs.", "أو اطلب من مسؤول دعوتك إلى مساحته.")}
        </p>
      </Card>
    );
  }
  if (!canView) {
    return (
      <Card title={t("Members", "الأعضاء")}>
        <p className="muted">{t("Only admins and managers can see the member list.", "يمكن للمسؤولين والمديرين فقط رؤية قائمة الأعضاء.")}</p>
      </Card>
    );
  }

  return (
    <div className="stack">
      {isAdmin && orgId && <InviteForm orgId={orgId} />}
      <Card title={t("Members", "الأعضاء")}>
        {actionError && <Alert>{actionError}</Alert>}
        {state.kind === "loading" && <p className="muted" role="status">{t("Loading members…", "جارٍ تحميل الأعضاء…")}</p>}
        {state.kind === "error" && <Alert>{state.message}</Alert>}
        {state.kind === "ok" && (
          <ul className="member-list">
            {state.members.map((m) => {
              const self = m.user_id === me?.user_id;
              return (
                <li key={m.membership_id} className="member-row" data-inactive={!m.active || undefined}>
                  <div className="member-row__who">
                    <span className="member-row__email">
                      <bdi>{m.email}</bdi>
                      {self && <span className="muted"> {t("(you)", "(أنت)")}</span>}
                    </span>
                    <span className="muted">{m.active ? roleLabel(m.role) : `${roleLabel(m.role)} · ${t("deactivated", "معطّل")}`}</span>
                  </div>
                  {isAdmin && (
                    <div className="member-row__actions">
                      <label className="visually-hidden" htmlFor={`role-${m.membership_id}`}>
                        {t(`Role for ${m.email}`, `دور ${m.email}`)}
                      </label>
                      <select
                        id={`role-${m.membership_id}`}
                        value={m.role}
                        onChange={(e) => void change(m, { role: e.target.value as Role })}
                      >
                        {ROLES.map((r) => (
                          <option key={r} value={r}>
                            {roleLabel(r)}
                          </option>
                        ))}
                      </select>
                      <Button variant="secondary" onClick={() => void change(m, { active: !m.active })}>
                        {m.active ? t("Deactivate", "تعطيل") : t("Reactivate", "إعادة التفعيل")}
                      </Button>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </div>
  );
}
