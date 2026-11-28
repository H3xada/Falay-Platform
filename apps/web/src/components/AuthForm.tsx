"use client";

import { useState, type FormEvent } from "react";

import { BrandMark } from "@/components/BrandMark";
import { Alert, Button, TextField } from "@/components/ui";
import { usePreferences, useT } from "@/lib/preferences";
import { useSession } from "@/lib/session";

type Mode = "sign-in" | "register";

export function AuthForm({ onDone }: { onDone: () => void }) {
  const { signIn, register } = useSession();
  const [mode, setMode] = useState<Mode>("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const t = useT();
  const { locale, setLocale } = usePreferences();

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setFieldErrors({});
    const failure = await (mode === "sign-in" ? signIn : register)(email, password);
    setBusy(false);
    if (!failure) {
      onDone();
      return;
    }
    setFieldErrors(Object.fromEntries(failure.fields.map((f) => [f.field, f.message])));
    if (failure.fields.length === 0) setError(failure.message);
  }

  const registering = mode === "register";

  return (
    <div className="auth-card">
      <div className="auth-card__brand">
        <BrandMark size={36} />
        <p className="auth-card__tagline">{t("Work. Beautifully balanced.", "عمل متوازن بإتقان.")}</p>
        <button type="button" className="link-button" lang={locale === "ar" ? "en" : "ar"}
          onClick={() => setLocale(locale === "ar" ? "en" : "ar")}>
          {locale === "ar" ? "English" : "العربية"}
        </button>
      </div>
      <h1>{registering ? t("Create your account", "أنشئ حسابك") : t("Sign in to Falay", "تسجيل الدخول إلى فلي")}</h1>

      <form onSubmit={submit} noValidate className="form">
        {error && <Alert>{error}</Alert>}
        <TextField
          label={t("Email", "البريد الإلكتروني")}
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={fieldErrors.email}
        />
        <TextField
          label={t("Password", "كلمة المرور")}
          type="password"
          autoComplete={registering ? "new-password" : "current-password"}
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={fieldErrors.password}
          hint={registering ? t("At least 12 characters. A short sentence works well.", "12 حرفاً على الأقل. جملة قصيرة تفي بالغرض.") : undefined}
        />
        <Button type="submit" busy={busy}>
          {registering ? t("Create account", "إنشاء الحساب") : t("Sign in", "تسجيل الدخول")}
        </Button>
      </form>

      <p className="auth-card__switch muted">
        {registering ? t("Already have an account?", "لديك حساب بالفعل؟") : t("New to Falay?", "جديد على فلي؟")}{" "}
        <button
          type="button"
          className="link-button"
          onClick={() => {
            setMode(registering ? "sign-in" : "register");
            setError(null);
            setFieldErrors({});
          }}
        >
          {registering ? t("Sign in", "تسجيل الدخول") : t("Create an account", "إنشاء حساب")}
        </button>
      </p>
    </div>
  );
}
