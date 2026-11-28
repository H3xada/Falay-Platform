import { PlannedPage } from "@/components/PlannedPage";

export const metadata = { title: "My Work" };

export default function Page() {
  return (
    <PlannedPage
      title={["My Work", "عملي"]}
      description={["Your tasks, estimates and blockers.", "مهامك وتقديراتك والعوائق."]}
      summary={[
        "Your own tasks, status updates, blockers and estimate corrections will appear here.",
        "ستظهر هنا مهامك وتحديثات حالتها والعوائق وتصحيحات التقديرات.",
      ]}
    />
  );
}
