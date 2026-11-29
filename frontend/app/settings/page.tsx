"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, type LLMSettings, type SettingSource } from "@/lib/api";
import { Alert, Badge, Button, Card, Field, inputCls, SectionTitle, Spinner } from "@/components/ui";

const SOURCE_LABEL: Record<SettingSource, string> = {
  file: "저장된 값",
  env: "환경 변수",
  default: "기본값",
};

export default function SettingsPage() {
  const [settings, setSettings] = useState<LLMSettings | null>(null);
  const [apiBase, setApiBase] = useState("");
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const load = useCallback(async () => {
    try {
      const s = await api.getLLMSettings();
      setSettings(s);
      setApiBase(s.api_base);
      setModel(s.model);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "설정을 불러오지 못했습니다.");
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function save() {
    if (busy) return;
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      const patch: { api_base?: string; model?: string; api_key?: string } = {};
      // 변경된 필드만 전송 — API 키는 새 값을 입력한 경우에만
      if (apiBase.trim() !== settings?.api_base) patch.api_base = apiBase.trim();
      if (model.trim() !== settings?.model) patch.model = model.trim();
      if (apiKey.trim()) patch.api_key = apiKey.trim();
      const s = await api.saveLLMSettings(patch);
      setSettings(s);
      setApiBase(s.api_base);
      setModel(s.model);
      setApiKey("");
      setSaved(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "설정을 저장하지 못했습니다.");
    } finally {
      setBusy(false);
    }
  }

  function sourceOf(key: string): string | null {
    return settings?.source?.[key] ?? null;
  }

  function SourceBadge({ field }: { field: "api_base" | "model" | "api_key" }) {
    const src = sourceOf(field);
    if (!src) return null;
    const label = (SOURCE_LABEL as Record<string, string>)[src] ?? src;
    return (
      <Badge tone={src === "file" ? "accent" : "muted"} title={`현재 값의 출처: ${label}`}>
        {label}
      </Badge>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-6 py-10">
      <header>
        <Link href="/" className="text-xs text-muted hover:text-accent-deep">← 홈으로</Link>
        <div className="mt-4 h-1 w-12 bg-accent" />
        <h1 className="mt-4 font-display text-3xl tracking-tight">LLM 설정</h1>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-soft">
          OpenAI 호환 LLM 서버 정보를 관리합니다. 저장한 값은 즉시 적용되며,
          우선순위는 <b>저장된 값 &gt; 환경 변수 &gt; 기본값</b>입니다.
        </p>
      </header>

      {settings === null && !error ? (
        <div className="flex justify-center py-12"><Spinner label="설정 불러오는 중…" /></div>
      ) : (
        <section className="mt-8">
          <Card>
            <SectionTitle sub="저장 후 재시작 없이 다음 요청부터 적용됩니다.">LLM 서버</SectionTitle>
            <div className="grid gap-5">
              <Field label="API Base URL" hint="예: http://localhost:1234/v1">
                <input
                  className={inputCls}
                  value={apiBase}
                  onChange={(e) => { setApiBase(e.target.value); setSaved(false); }}
                  placeholder="http://localhost:1234/v1"
                />
              </Field>
              <div className="-mt-3 flex justify-end"><SourceBadge field="api_base" /></div>

              <Field label="모델 이름" hint="예: gpt-4o, llama-3.1-8b-instruct">
                <input
                  className={inputCls}
                  value={model}
                  onChange={(e) => { setModel(e.target.value); setSaved(false); }}
                  placeholder="gpt-4o"
                />
              </Field>
              <div className="-mt-3 flex justify-end"><SourceBadge field="model" /></div>

              <Field
                label="API 키"
                hint={settings?.api_key_masked ? `현재: ${settings.api_key_masked} (변경하려면 새 값을 입력)` : "설정된 API 키가 없습니다"}
              >
                <input
                  className={inputCls}
                  type="password"
                  value={apiKey}
                  onChange={(e) => { setApiKey(e.target.value); setSaved(false); }}
                  placeholder="sk-…"
                  autoComplete="off"
                />
              </Field>
              <div className="-mt-3 flex justify-end"><SourceBadge field="api_key" /></div>

              <div className="flex items-center gap-3">
                <Button onClick={() => void save()} disabled={busy}>
                  {busy ? "저장 중…" : "설정 저장"}
                </Button>
                {saved && <span className="text-sm text-accent-deep">✓ 저장되었습니다</span>}
              </div>

              {error && <Alert kind="error">{error}</Alert>}
            </div>
          </Card>
        </section>
      )}
    </div>
  );
}