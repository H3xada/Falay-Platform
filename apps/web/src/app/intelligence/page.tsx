import { PlannedPage } from "@/components/PlannedPage";

export const metadata = { title: "Intelligence" };

export default function Page() {
  return (
    <PlannedPage
      title="Intelligence"
      description="Explainable assignment options that a manager reviews and approves."
      task="M1-05"
      summary="Ranked, explainable recommendations — never automatic assignments."
    />
  );
}
