"use client";

import { describeError, type AISettings, type AISettingsInput, type AITestResult } from "@zorvak/api-client";
import { useEffect, useState, type FormEvent } from "react";

import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { useT } from "@/lib/preferences";
import { useSession } from "@/lib/session";

type Mode = AISettings["mode"];
type Preset = NonNullable<AISettingsInput["preset"]>;
type Protocol = NonNullable<AISettingsInput["protocol"]>;

/** Known services. "Other" covers any server that speaks the OpenAI Chat Completions API. */
export const PRESETS: { id: Preset; name: string; protocol: Protocol; url: string; needsKey: boolean }[] = [
  { id: "openai", name: "OpenAI", protocol: "openai_compatible", url: "https://api.openai.com/v1", needsKey: true },
  { id: "anthropic", name: "Anthropic (Claude)", protocol: "anthropic", url: "https://api.anthropic.com", needsKey: true },
  { id: "gemini", name: "Google Gemini", protocol: "openai_compatible", url: "https://generativelanguage.googleapis.com/v1beta/openai", needsKey: true },
  { id: "mistral", name: "Mistral", protocol: "openai_compatible", url: "https://api.mistral.ai/v1", needsKey: true },
  { id: "groq", name: "Groq", protocol: "openai_compatible", url: "https://api.groq.com/openai/v1", needsKey: true },
  { id: "deepseek", name: "DeepSeek", protocol: "openai_compatible", url: "https://api.deepseek.com/v1", needsKey: true },
  { id: "openrouter", name: "OpenRouter", protocol: "openai_compatible", url: "https://openrouter.ai/api/v1", needsKey: true },
  { id: "ollama", name: "Ollama", protocol: "openai_compatible", url: "http://localhost:11434/v1", needsKey: false },
  { id: "lmstudio", name: "LM Studio", protocol: "openai_compatible", url: "http://localhost:1234/v1", needsKey: false },
  { id: "other", name: "", protocol: "openai_compatible", url: "", needsKey: false },
];

export function AiSettingsPanel() {
  const { workspace } = useSession();
  const orgId = workspace?.organization_id;
  const isAdmin = workspace?.role === "admin";
  const t = useT();
  const [settings, setSettings] = useState<AISettings | null>(null);
  const [mode, setMode] = useState<Mode>("server");
  const [preset, setPreset] = useState<Preset>("openai");
  const [protocol, setProtocol] = useState<Protocol>("openai_compatible");
  const [baseUrl, setBaseUrl] = useState(PRESETS[0]!.url);
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [busy, setBusy] = useState<"save" | "test" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [test, setTest] = useState<AITestResult | null>(null);

  function load(s: AISettings) {
    setSettings(s);
    setMode(s.mode);
    if (s.preset) setPreset(s.preset);
    if (s.protocol) setProtocol(s.protocol);
    if (s.base_url) setBaseUrl(s.base_url);
    setModel(s.model ?? "");
    setApiKey("");
  }

  useEffect(() => {
    if (!orgId || !isAdmin) return;
    getApiClient().GET("/api/v1/organizations/{org_id}/ai/settings", { params: { path: { org_id: orgId } } })
      .then((r) => { if (r.data) load(r.data); else setError(describeError(r.error).message); })
      .catch(() => setError(t("Could not load AI settings.", "تعذّر تحميل إعدادات الذكاء الاصطناعي.")));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orgId, isAdmin]);

  if (!orgId || !isAdmin) return null;

  const current = PRESETS.find((p) => p.id === preset) ?? PRESETS[PRESETS.length - 1]!;
  const draft = (): AISettingsInput => ({
    mode,
    clear_api_key: false,
    ...(mode === "custom" || settings?.mode === "custom"
      ? { protocol, preset, base_url: baseUrl.trim() || null, model: model.trim() || null }
      : {}),
    ...(apiKey.trim() ? { api_key: apiKey.trim() } : {}),
  });

  function choosePreset(id: Preset) {
    const p = PRESETS.find((x) => x.id === id)!;
    setPreset(id);
    setProtocol(p.protocol);
    if (p.id !== "other") setBaseUrl(p.url);
    setTest(null);
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy("save"); setError(null); setSaved(false);
    try {
      const r = await getApiClient().PUT("/api/v1/organizations/{org_id}/ai/settings", {
        params: { path: { org_id: orgId! } }, body: draft(),
      });
      if (r.data) { load(r.data); setSaved(true); } else setError(describeError(r.error).message);
    } catch {
      setError(t("Could not save. Check your connection and try again.", "تعذّر الحفظ. تحقق من الاتصال وحاول مرة أخرى."));
    } finally { setBusy(null); }
  }

  async function runTest() {
    setBusy("test"); setError(null); setTest(null);
    try {
      const r = await getApiClient().POST("/api/v1/organizations/{org_id}/ai/settings/test", {
        params: { path: { org_id: orgId! } }, body: draft(),
      });
      if (r.data) setTest(r.data); else setError(describeError(r.error).message);
    } catch {
      setError(t("Could not reach the server. Check your connection and try again.", "تعذّر الوصول إلى الخادم. تحقق من الاتصال وحاول مرة أخرى."));
    } finally { setBusy(null); }
  }

  async function removeKey() {
    setBusy("save"); setError(null);
    const r = await getApiClient().PUT("/api/v1/organizations/{org_id}/ai/settings", {
      params: { path: { org_id: orgId! } }, body: { ...draft(), api_key: null, clear_api_key: true },
    });
    if (r.data) load(r.data); else setError(describeError(r.error).message);
    setBusy(null);
  }

  const reasons: Record<string, string> = {
    unconfigured: t("Nothing is set up yet.", "لم يُعدّ شيء بعد."),
    disabled: t("AI is turned off.", "الذكاء الاصطناعي متوقف."),
    unavailable: t("The service did not answer. Check the address and the API key.", "لم تستجب الخدمة. تحقق من العنوان ومفتاح API."),
    timed_out: t("The service took too long to answer.", "استغرقت الخدمة وقتاً طويلاً للرد."),
    invalid_output: t("The service answered, but not in a usable way. Try a more capable model.", "ردّت الخدمة لكن بشكل غير صالح. جرّب نموذجاً أقوى."),
  };
  const isLocal = preset === "ollama" || preset === "lmstudio";

  return (
    <Card title={t("AI assistant", "المساعد الذكي")}>
      <form className="stack" onSubmit={save}>
        <p className="muted">{t(
          "Falay can suggest effort, complexity and skills for tasks. Managers always review suggestions before anything is saved. Only task titles, descriptions and skill names are sent to the AI service, never people's details.",
          "يستطيع فلي اقتراح الجهد والتعقيد والمهارات للمهام. يراجع المديرون الاقتراحات دائماً قبل حفظ أي شيء. تُرسل عناوين المهام وأوصافها وأسماء المهارات فقط إلى خدمة الذكاء الاصطناعي، ولا تُرسل بيانات الأشخاص أبداً.")}</p>
        {error && <Alert>{error}</Alert>}
        {saved && <Alert tone="success">{t("Saved.", "تم الحفظ.")}</Alert>}
        <fieldset className="task-fieldset" disabled={busy !== null}>
          <legend>{t("Which AI should this workspace use?", "أي ذكاء اصطناعي تستخدمه مساحة العمل هذه؟")}</legend>
          <label className="checkbox"><input type="radio" name="ai-mode" checked={mode === "off"} onChange={() => setMode("off")} />
            {t("Off — no AI suggestions", "متوقف — بدون اقتراحات")}</label>
          <label className="checkbox"><input type="radio" name="ai-mode" checked={mode === "server"} disabled={!settings?.server_default_available}
            onChange={() => setMode("server")} />
            {settings?.server_default_available
              ? t(`This server's AI (${settings.server_model})`, `ذكاء الخادم الافتراضي (${settings.server_model})`)
              : t("This server's AI (not set up on this server)", "ذكاء الخادم الافتراضي (غير مُعدّ على هذا الخادم)")}</label>
          <label className="checkbox"><input type="radio" name="ai-mode" checked={mode === "custom"} onChange={() => setMode("custom")} />
            {t("Our own AI service", "خدمة ذكاء اصطناعي خاصة بنا")}</label>
        </fieldset>

        {mode === "custom" && <>
          <label className="field">{t("Service", "الخدمة")}
            <select value={preset} disabled={busy !== null} onChange={(e) => choosePreset(e.target.value as Preset)}>
              {PRESETS.map((p) => <option key={p.id} value={p.id}>
                {p.id === "other" ? t("Other (OpenAI-compatible)", "أخرى (متوافقة مع OpenAI)") : p.id === "ollama" ? t("Ollama (runs on your own server)", "Ollama (يعمل على خادمك)") : p.id === "lmstudio" ? t("LM Studio (runs on your own computer)", "LM Studio (يعمل على جهازك)") : p.name}
              </option>)}
            </select></label>
          {preset === "other" && <label className="field">{t("Connection type", "نوع الاتصال")}
            <select value={protocol} disabled={busy !== null} onChange={(e) => setProtocol(e.target.value as Protocol)}>
              <option value="openai_compatible">{t("OpenAI-compatible (most services)", "متوافق مع OpenAI (معظم الخدمات)")}</option>
              <option value="anthropic">{t("Anthropic Messages", "Anthropic Messages")}</option>
            </select></label>}
          <TextField label={t("Model name", "اسم النموذج")} required value={model} disabled={busy !== null} maxLength={200}
            hint={t("Copy the exact model name from your provider's website.", "انسخ اسم النموذج كما هو من موقع مزوّد الخدمة.")}
            onChange={(e) => { setModel(e.target.value); setTest(null); }} />
          <TextField label={t("Service address", "عنوان الخدمة")} value={baseUrl} disabled={busy !== null} maxLength={500} dir="ltr"
            hint={preset === "other" ? t("The base URL from your provider, for example https://example.com/v1", "الرابط الأساسي من مزوّد الخدمة، مثل https://example.com/v1")
              : t("Filled in for you. Change it only if your provider tells you to.", "مُعبّأ تلقائياً. غيّره فقط إذا طلب منك مزوّد الخدمة ذلك.")}
            onChange={(e) => { setBaseUrl(e.target.value); setTest(null); }} />
          {isLocal && !settings?.private_network_allowed && <Alert tone="info">{t(
            "This server does not allow AI services on local addresses. The person who runs the server can allow it with ZORVAK_AI_ALLOW_PRIVATE_NETWORK=true.",
            "لا يسمح هذا الخادم بخدمات ذكاء اصطناعي على عناوين محلية. يمكن لمن يدير الخادم السماح بذلك عبر ZORVAK_AI_ALLOW_PRIVATE_NETWORK=true.")}</Alert>}
          <TextField label={t("API key", "مفتاح API")} type="password" autoComplete="off" value={apiKey} disabled={busy !== null || !settings?.can_store_keys} maxLength={500} dir="ltr"
            placeholder={settings?.has_api_key ? t("Saved — leave empty to keep it", "محفوظ — اتركه فارغاً للإبقاء عليه") : ""}
            hint={!settings?.can_store_keys
              ? t("This server cannot store keys yet. The person who runs it must set ZORVAK_SECRET_KEY.", "لا يستطيع هذا الخادم حفظ المفاتيح بعد. يجب على من يديره ضبط ZORVAK_SECRET_KEY.")
              : current.needsKey ? t("Stored encrypted. Nobody can read it back, not even admins.", "يُحفظ مشفّراً. لا يمكن لأحد قراءته لاحقاً، ولا حتى المسؤولون.")
              : t("Usually not needed for this service.", "غالباً غير مطلوب لهذه الخدمة.")}
            onChange={(e) => { setApiKey(e.target.value); setTest(null); }} />
          {settings?.has_api_key && <div><Button variant="quiet" disabled={busy !== null} onClick={removeKey}>{t("Remove saved key", "حذف المفتاح المحفوظ")}</Button></div>}
        </>}

        {test && (test.ok
          ? <Alert tone="success">{t(`Connected. The AI answered correctly in ${((test.duration_ms ?? 0) / 1000).toFixed(1)} s.`, `تم الاتصال. أجاب الذكاء الاصطناعي بشكل صحيح خلال ${((test.duration_ms ?? 0) / 1000).toFixed(1)} ث.`)}</Alert>
          : <Alert>{t("The test did not work.", "لم ينجح الاختبار.")} {reasons[test.reason ?? "unavailable"]}</Alert>)}

        <div className="form-row">
          {mode !== "off" && <Button variant="secondary" busy={busy === "test"} disabled={busy !== null} onClick={runTest}>{t("Test connection", "اختبار الاتصال")}</Button>}
          <Button type="submit" busy={busy === "save"} disabled={busy !== null}>{t("Save", "حفظ")}</Button>
        </div>
      </form>
    </Card>
  );
}
