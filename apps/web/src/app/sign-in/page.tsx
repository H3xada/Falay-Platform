"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect } from "react";

import { AuthForm } from "@/components/AuthForm";
import { useSession } from "@/lib/session";

/** Only allow same-app relative redirects (no open redirect via ?next=). */
function safeNext(next: string | null): string {
  return next && next.startsWith("/") && !next.startsWith("//") ? next : "/";
}

function SignIn() {
  const router = useRouter();
  const params = useSearchParams();
  const { status } = useSession();
  const next = safeNext(params.get("next"));

  useEffect(() => {
    if (status === "signed-in") router.replace(next);
  }, [status, next, router]);

  return <AuthForm onDone={() => router.replace(next)} />;
}

export default function SignInPage() {
  return (
    <Suspense>
      <SignIn />
    </Suspense>
  );
}
