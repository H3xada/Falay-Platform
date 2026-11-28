import { PlannedPage } from "@/components/PlannedPage";

export const metadata = { title: "Intelligence" };

export default function Page() {
  return (
    <PlannedPage
      title={["Intelligence", "الذكاء"]}
      description={[
        "Suggestions for who could take work, explained and approved by a manager.",
        "اقتراحات لمن يمكنه تولي العمل، مع الشرح، ويعتمدها المدير.",
      ]}
      summary={[
        "Falay will suggest options with clear reasons. Nothing is ever assigned automatically.",
        "سيقترح فلي خيارات مع أسباب واضحة. لا يُسند أي شيء تلقائياً أبداً.",
      ]}
    />
  );
}
