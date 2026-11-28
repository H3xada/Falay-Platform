import { MembersPanel } from "@/components/MembersPanel";
import { PageHeader } from "@/components/PageHeader";
import { WorkspaceSetup } from "@/components/WorkspaceSetup";

export const metadata = { title: "Settings" };

export default function Page() {
  return (
    <>
      <PageHeader title="Settings" description="Members, roles, skills, holidays and teams." />
      <div className="stack">
        <MembersPanel />
        <WorkspaceSetup />
      </div>
    </>
  );
}
