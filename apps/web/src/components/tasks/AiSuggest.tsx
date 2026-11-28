"use client";

import { describeError, type Skill, type TaskAnalysis } from "@zorvak/api-client";
import { useEffect, useState } from "react";

import { Alert, Button } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { formatHours } from "@/lib/people";
import { usePreferences, useT } from "@/lib/preferences";

type Proposal = NonNullable<TaskAnalysis["proposal"]>;

/** Asks the configured AI for a reviewable suggestion. Nothing is applied unless the user
 * presses a "Use" button, and nothing is saved until the task form is saved. */
export function AiSuggest({ orgId, title, description, skills, disabled, onUseEstimate, onAddSkills, onProposal }: {
  orgId: string; title: string; description: string; skills: Skill[]; disabled: boolean;
  onUseEstimate: (hours: string) => void; onAddSkills: (ids: string[]) => void;
  /** The current suggestion (id and hour range), or null when there is none. */
  onProposal?: (proposal: { id: string; low: number; high: number } | null) => void;
}) {
  const t = useT();
  const { locale } = usePreferences();
  const [enabled, setEnabled] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<TaskAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    getApiClient().GET("/api/v1/organizations/{org_id}/ai/status", { params: { path: { org_id: orgId } } })
      .then((r) => { if (live) setEnabled(r.data?.enabled === true); })
      .catch(() => { if (live) setEnabled(false); });
    return () => { live = false; };
  }, [orgId]);

  if (enabled === null) return null;
  if (!enabled) {
    return <p className="muted">{t("AI suggestions are turned off for this workspace. You can fill in the details yourself.", "اقتراحات الذكاء الاصطناعي متوقفة في مساحة العمل هذه. يمكنك تعبئة التفاصيل بنفسك.")}</p>;
  }

  async function ask() {
    setBusy(true); setError(null); setResult(null); onProposal?.(null);
    try {
      const r = await getApiClient().POST("/api/v1/organizations/{org_id}/ai/task-analysis", {
        params: { path: { org_id: orgId } }, body: { title, description, locale },
      });
      if (r.data) {
        setResult(r.data);
        const p = r.data.proposal;
        if (p && r.data.id) onProposal?.({ id: r.data.id, low: Number(p.effort_low_hours), high: Number(p.effort_high_hours) });
      } else setError(describeError(r.error).message);
    } catch {
      setError(t("Could not reach the server. Check your connection and try again.", "تعذّر الوصول إلى الخادم. تحقق من الاتصال وحاول مرة أخرى."));
    } finally {
      setBusy(false);
    }
  }

  function dismiss() {
    const id = result?.id;
    setResult(null);
    onProposal?.(null);
    if (id) {
      void getApiClient().POST("/api/v1/organizations/{org_id}/ai/proposals/{proposal_id}/review", {
        params: { path: { org_id: orgId, proposal_id: id } }, body: { decision: "rejected" },
      }).catch(() => undefined);
    }
  }

  const reasons: Record<string, string> = {
    unconfigured: t("AI is not set up.", "الذكاء الاصطناعي غير مُعدّ."),
    disabled: t("AI is turned off for this workspace.", "الذكاء الاصطناعي متوقف في مساحة العمل هذه."),
    unavailable: t("The AI service did not respond.", "لم تستجب خدمة الذكاء الاصطناعي."),
    timed_out: t("The AI service took too long.", "استغرقت خدمة الذكاء الاصطناعي وقتاً طويلاً."),
    invalid_output: t("The AI answer could not be trusted, so it was discarded.", "تعذّر الوثوق بإجابة الذكاء الاصطناعي فتم تجاهلها."),
  };

  return (
    <section className="ai-suggest" aria-live="polite">
      <Button variant="secondary" busy={busy} disabled={disabled || !title.trim()} onClick={ask}>
        {t("Suggest with AI", "اقتراح بالذكاء الاصطناعي")}
      </Button>
      {!title.trim() && <p className="muted">{t("Write a title first.", "اكتب عنواناً أولاً.")}</p>}
      {error && <Alert>{error}</Alert>}
      {result?.mode === "deterministic_fallback" && <Alert tone="info">
        {t("No AI suggestion this time.", "لا يوجد اقتراح من الذكاء الاصطناعي هذه المرة.")} {reasons[result.fallback_reason ?? "unavailable"]} {t("You can fill in the details yourself.", "يمكنك تعبئة التفاصيل بنفسك.")}
      </Alert>}
      {result?.proposal && <ProposalView proposal={result.proposal} skills={skills}
        onUseEstimate={onUseEstimate} onAddSkills={onAddSkills} onDismiss={dismiss} />}
    </section>
  );
}

function ProposalView({ proposal, skills, onUseEstimate, onAddSkills, onDismiss }: {
  proposal: Proposal; skills: Skill[];
  onUseEstimate: (hours: string) => void; onAddSkills: (ids: string[]) => void; onDismiss: () => void;
}) {
  const t = useT();
  const { locale } = usePreferences();
  const known = proposal.suggested_skills.filter((s) => skills.some((k) => k.id === s.id));
  const low = String(proposal.effort_low_hours);
  const high = String(proposal.effort_high_hours);
  const complexity = { low: t("simple", "بسيطة"), medium: t("moderate", "متوسطة"), high: t("complex", "معقدة") }[proposal.complexity];
  const hours = (h: string) => formatHours(Number(h), locale);
  return (
    <div className="ai-proposal">
      <p className="ai-proposal__label">{t("AI suggestion — check it before you use it. Nothing is saved until you press Save.", "اقتراح من الذكاء الاصطناعي — راجعه قبل استخدامه. لا يُحفظ شيء حتى تضغط حفظ.")}</p>
      <p>{proposal.summary}</p>
      <p><strong>{low === high
        ? t(`About ${hours(low)} of work`, `حوالي ${hours(low)} من العمل`)
        : t(`About ${hours(low)} to ${hours(high)} of work`, `حوالي ${hours(low)} إلى ${hours(high)} من العمل`)}</strong>
        {" · "}{t(`Looks ${complexity}`, `تبدو ${complexity}`)}: {proposal.complexity_reason}</p>
      <div className="form-row">
        <Button variant="quiet" onClick={() => onUseEstimate(low)}>{t(`Use ${hours(low)}`, `استخدم ${hours(low)}`)}</Button>
        {high !== low && <Button variant="quiet" onClick={() => onUseEstimate(high)}>{t(`Use ${hours(high)}`, `استخدم ${hours(high)}`)}</Button>}
      </div>
      {proposal.clarification_questions.length > 0 && <>
        <p className="ai-proposal__label">{t("Questions worth answering", "أسئلة تستحق الإجابة")}</p>
        <ul>{proposal.clarification_questions.map((q, i) => <li key={i}>{q}</li>)}</ul>
      </>}
      {proposal.missing_information.length > 0 && <>
        <p className="ai-proposal__label">{t("Missing information", "معلومات ناقصة")}</p>
        <ul>{proposal.missing_information.map((q, i) => <li key={i}>{q}</li>)}</ul>
      </>}
      {proposal.assumptions.length > 0 && <>
        <p className="ai-proposal__label">{t("Assumed", "افتراضات")}</p>
        <ul>{proposal.assumptions.map((q, i) => <li key={i}>{q}</li>)}</ul>
      </>}
      {(known.length > 0 || proposal.unmatched_skills.length > 0) && <>
        <p className="ai-proposal__label">{t("Skills this may need", "مهارات قد تحتاجها")}</p>
        <p>{[...known.map((s) => s.name), ...proposal.unmatched_skills.map((s) => `${s} (${t("not in your skill list", "ليست في قائمة المهارات")})`)].join(locale === "ar" ? "، " : ", ")}</p>
        {known.length > 0 && <Button variant="quiet" onClick={() => onAddSkills(known.map((s) => s.id))}>{t("Add these skills", "أضف هذه المهارات")}</Button>}
      </>}
      <div><Button variant="quiet" onClick={onDismiss}>{t("Dismiss suggestion", "تجاهل الاقتراح")}</Button></div>
    </div>
  );
}
