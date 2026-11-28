import { MembersPanel } from "@/components/MembersPanel";
import { LocalizedHeader } from "@/components/LocalizedHeader";
import { WorkspaceSetup } from "@/components/WorkspaceSetup";

export const metadata = { title: "Settings" };

export default function Page() {
  return (
    <>
      <LocalizedHeader
        title={["Settings", "الإعدادات"]}
        description={["Members, roles, skills, holidays and teams.", "الأعضاء والأدوار والمهارات والعطلات والفرق."]}
      />
      <div className="stack">
        <MembersPanel />
        <WorkspaceSetup />
      </div>
    </>
  );
}
