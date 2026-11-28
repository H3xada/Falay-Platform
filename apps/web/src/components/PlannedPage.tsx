"use client";

import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";
import { useT } from "@/lib/preferences";

type Pair = [string, string];

/** Honest placeholder for destinations whose features are not implemented yet. */
export function PlannedPage({ title, description, summary }: { title: Pair; description: Pair; summary: Pair }) {
  const t = useT();
  return (
    <>
      <PageHeader title={t(...title)} description={t(...description)} />
      <EmptyState title={t("Coming soon", "قريباً")}>
        <p>{t(...summary)}</p>
        <p>{t("Nothing is shown here yet because this part of Falay is still being built.", "لا يظهر شيء هنا بعد لأن هذا الجزء من فلي قيد البناء.")}</p>
      </EmptyState>
    </>
  );
}
