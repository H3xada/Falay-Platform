import { PlannedPage } from "@/components/PlannedPage";

export const metadata = { title: "Settings" };

export default function Page() {
  return (
    <PlannedPage
      title="Settings"
      description="Workspace, members, schedules and optional AI."
      task="M1-01"
      summary="Workspace members and roles, timezone, thresholds and AI (disabled by default)."
    />
  );
}
