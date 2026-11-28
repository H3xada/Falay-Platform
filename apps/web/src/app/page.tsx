import { PlannedPage } from "@/components/PlannedPage";

export const metadata = { title: { absolute: "Overview · Falay" } };

export default function Page() {
  return (
    <PlannedPage
      title="Overview"
      description="Estimated weekly capacity and potential overload across your team."
      task="M1-04"
      summary="Weekly capacity summaries calculated deterministically from schedules and planned task hours."
    />
  );
}
