import { PlannedPage } from "@/components/PlannedPage";

export const metadata = { title: "Tasks" };

export default function Page() {
  return (
    <PlannedPage
      title="Tasks"
      description="Plan, estimate and track team work."
      task="M1-03"
      summary="Task creation, estimates, required skills and status tracking."
    />
  );
}
