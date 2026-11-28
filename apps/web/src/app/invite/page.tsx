"use client";

import { describeError } from "@zorvak/api-client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";

import { BrandMark } from "@/components/BrandMark";
import { Alert, Button, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { usePreferences, useT } from "@/lib/preferences";
import { useSession } from "@/lib/session";

function AcceptInvitation() {
  const router = useRouter();
  const token = useSearchParams().get("token") ?? "";
  const { status, me, refresh, selectWorkspace } = useSession();
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | undefined>();
  const [joined, setJoined] = useState<string | null>(null);
  const t = useT();
  const { locale, setLocale } = usePreferences();

  async function accept(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setPasswordError(undefined);
    const signedIn = status === "signed-in";
    const { data, error: apiError } = await getApiClient().POST("/api/v1/invitations/accept", {
      body: { token, password: signedIn ? null : password },
    });
    setBusy(false);
    if (!data) {
      const parsed = describeError(apiError);
      const pw = parsed.fields.find((f) => f.field === "password");
      if (pw) setPasswordError(pw.message);
      else setError(parsed.message);
      return;
    }
    selectWorkspace(data.organization_id);
    if (signedIn) {
      await refresh();
      router.replace("/");
    } else {
      setJoined(data.name);
    }
  }

  if (!token) {
    return <Alert>{t("This invitation link is incomplete. Ask your admin to send it again.", "رابط الدعوة غير مكتمل. اطلب من المسؤول إرساله مرة أخرى.")}</Alert>;
  }

  if (joined) {
    return (
      <>
        <h1>{t("You're in", "تم الانضمام")}</h1>
        <Alert tone="success">{t("Your account is ready and you've joined", "حسابك جاهز وانضممت إلى")} <bdi>{joined}</bdi>.</Alert>
        <Link className="btn btn--primary" href="/sign-in">
          {t("Sign in", "تسجيل الدخول")}
        </Link>
      </>
    );
  }

  return (
    <>
      <button type="button" className="link-button" lang={locale === "ar" ? "en" : "ar"}
        onClick={() => setLocale(locale === "ar" ? "en" : "ar")}>
        {locale === "ar" ? "English" : "العربية"}
      </button>
      <h1>{t("Join a workspace", "الانضمام إلى مساحة عمل")}</h1>
      <form onSubmit={accept} noValidate className="form">
        {error && <Alert>{error}</Alert>}
        {status === "signed-in" ? (
          <p className="muted">
            {t("You're signed in as", "أنت مسجل الدخول باسم")} <strong><bdi>{me?.email}</bdi></strong>.{" "}
            {t("The invitation must be for this email address.", "يجب أن تكون الدعوة لهذا البريد الإلكتروني.")}
          </p>
        ) : (
          <>
            <p className="muted">
              {t("Choose a password to create your account. Already have one?", "اختر كلمة مرور لإنشاء حسابك. لديك حساب بالفعل؟")}{" "}
              <Link href={`/sign-in?next=${encodeURIComponent(`/invite?token=${token}`)}`}>
                {t("Sign in first", "سجّل الدخول أولاً")}
              </Link>
              .
            </p>
            <TextField
              label={t("Password", "كلمة المرور")}
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={passwordError}
              hint={t("At least 12 characters.", "12 حرفاً على الأقل.")}
            />
          </>
        )}
        <Button type="submit" busy={busy}>
          {t("Accept invitation", "قبول الدعوة")}
        </Button>
      </form>
    </>
  );
}

export default function InvitePage() {
  return (
    <div className="auth-card">
      <div className="auth-card__brand">
        <BrandMark size={36} />
      </div>
      <Suspense>
        <AcceptInvitation />
      </Suspense>
    </div>
  );
}
