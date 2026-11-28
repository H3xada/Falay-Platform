import { MembersPanel } from "@/components/MembersPanel";
import { PageHeader } from "@/components/PageHeader";

export const metadata = { title: "Settings" };

export default function Page() {
  return (
    <>
      <PageHeader title="Settings" description="Workspace members and their roles." />
      <MembersPanel />
    </>
  );
}
