"use client";

import { CreateWorkspace } from "@/components/CreateWorkspace";
import { WorkloadPage } from "@/components/workload/WorkloadPage";
import { useSession } from "@/lib/session";

export function OverviewContent() {
  const { workspace } = useSession();
  if (!workspace) return <CreateWorkspace />;
  return <WorkloadPage />;
}
