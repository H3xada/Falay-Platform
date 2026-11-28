"use client";

import { describeError } from "@zorvak/api-client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";

import { BrandMark } from "@/components/BrandMark";
import { Alert, Button, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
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
    return <Alert>This invitation link is incomplete. Ask your admin to send it again.</Alert>;
  }

  if (joined) {
    return (
      <>
        <h1>You&apos;re in</h1>
        <Alert tone="success">Your account is ready and you&apos;ve joined {joined}.</Alert>
        <Link className="btn btn--primary" href="/sign-in">
          Sign in
        </Link>
      </>
    );
  }

  return (
    <>
      <h1>Join a workspace</h1>
      <form onSubmit={accept} noValidate className="form">
        {error && <Alert>{error}</Alert>}
        {status === "signed-in" ? (
          <p className="muted">
            You&apos;re signed in as <strong>{me?.email}</strong>. The invitation must be for this
            email address.
          </p>
        ) : (
          <>
            <p className="muted">
              Choose a password to create your account. Already have one?{" "}
              <Link href={`/sign-in?next=${encodeURIComponent(`/invite?token=${token}`)}`}>
                Sign in first
              </Link>
              .
            </p>
            <TextField
              label="Password"
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={passwordError}
              hint="At least 12 characters."
            />
          </>
        )}
        <Button type="submit" busy={busy}>
          Accept invitation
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
