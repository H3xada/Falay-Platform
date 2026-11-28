"use client";

import { CreateWorkspace } from "@/components/CreateWorkspace";
import { PlannedPage } from "@/components/PlannedPage";
import { useSession } from "@/lib/session";

export function OverviewContent() {
  const { workspace } = useSession();
  if (!workspace) return <CreateWorkspace />;
  return (
    <PlannedPage
      title="Overview"
      description={`Estimated weekly capacity and potential overload across ${workspace.name}.`}
      task="M1-04"
      summary="Weekly capacity summaries calculated deterministically from schedules and planned task hours."
    />
  );
}
