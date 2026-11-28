import { PlannedPage } from "@/components/PlannedPage";

export const metadata = { title: "Team" };

export default function Page() {
  return (
    <PlannedPage
      title="Team"
      description="People, verified skills and weekly task capacity."
      task="M1-02"
      summary="Profiles, manager-verified skills, schedules and leave."
    />
  );
}
