"use client";

import { useState, type FormEvent } from "react";

import { BrandMark } from "@/components/BrandMark";
import { Alert, Button, TextField } from "@/components/ui";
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
        <p className="auth-card__tagline">Work. Beautifully balanced.</p>
      </div>
      <h1>{registering ? "Create your account" : "Sign in to Falay"}</h1>

      <form onSubmit={submit} noValidate className="form">
        {error && <Alert>{error}</Alert>}
        <TextField
          label="Email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={fieldErrors.email}
        />
        <TextField
          label="Password"
          type="password"
          autoComplete={registering ? "new-password" : "current-password"}
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={fieldErrors.password}
          hint={registering ? "At least 12 characters. A short sentence works well." : undefined}
        />
        <Button type="submit" busy={busy}>
          {registering ? "Create account" : "Sign in"}
        </Button>
      </form>

      <p className="auth-card__switch muted">
        {registering ? "Already have an account?" : "New to Falay?"}{" "}
        <button
          type="button"
          className="link-button"
          onClick={() => {
            setMode(registering ? "sign-in" : "register");
            setError(null);
            setFieldErrors({});
          }}
        >
          {registering ? "Sign in" : "Create an account"}
        </button>
      </p>
    </div>
  );
}
