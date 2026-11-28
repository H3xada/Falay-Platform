import { AiSettingsPanel } from "@/components/AiSettingsPanel";
import { MembersPanel } from "@/components/MembersPanel";
import { LocalizedHeader } from "@/components/LocalizedHeader";
import { WorkspaceSetup } from "@/components/WorkspaceSetup";

export const metadata = { title: "Settings" };

export default function Page() {
  return (
    <>
      <LocalizedHeader
        title={["Settings", "الإعدادات"]}
        description={["Members, roles, skills, holidays, teams and AI.", "الأعضاء والأدوار والمهارات والعطلات والفرق والذكاء الاصطناعي."]}
      />
      <div className="stack">
        <MembersPanel />
        <WorkspaceSetup />
        <AiSettingsPanel />
      </div>
    </>
  );
}
