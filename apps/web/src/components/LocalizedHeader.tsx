"use client";

import { PageHeader } from "@/components/PageHeader";
import { useT } from "@/lib/preferences";

/** Page header for server-rendered pages: [English, Arabic] pairs. */
export function LocalizedHeader({ title, description }: { title: [string, string]; description?: [string, string] }) {
  const t = useT();
  return <PageHeader title={t(...title)} description={description && t(...description)} />;
}
