import { PlannedPage } from "@/components/PlannedPage";

export const metadata = { title: "My Work" };

export default function Page() {
  return (
    <PlannedPage
      title="My Work"
      description="Your tasks, estimates and blockers."
      task="M1-07"
      summary="Your own tasks, status updates, blockers and estimate-correction requests."
    />
  );
}
