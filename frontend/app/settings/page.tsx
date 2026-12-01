"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, type ComfyUISettings, type LLMSettings, type Project, type SettingSource, type StyleOut } from "@/lib/api";
import { Alert, Badge, Button, Card, Field, inputCls, SectionTitle, Spinner } from "@/components/ui";

const SOURCE_LABEL: Record<SettingSource, string> = {
  file: "저장된 값",
  env: "환경 변수",
  default: "기본값",
};

function PresetEditor({
  preset,
  onSave,
  onDelete,
  busy,
}: {
  preset: { id: string; name: string; prompt: string };
  onSave: (name: string, prompt: string) => void;
  onDelete: () => void;
  busy: boolean;
}) {
  const [name, setName] = useState(preset.name);
  const [prompt, setPrompt] = useState(preset.prompt);
  const [error, setError] = useState<string | null>(null);
  const dirty = name !== preset.name || prompt !== preset.prompt;

  async function save() {
    if (busy || !name.trim() || !prompt.trim()) return;
    setError(null);
    try {
      await onSave(name.trim(), prompt.trim());
    } catch (e) {
      setError(e instanceof Error ? e.message : "수정에 실패했습니다.");
    }
  }

  return (
    <div className="grid gap-2 border-t border-line pt-3">
      <div className="flex items-center gap-2">
        <span className="w-14 shrink-0 text-xs font-medium text-muted">이름</span>
        <input className={`${inputCls} !w-auto flex-1`} value={name} onChange={(e) => setName(e.target.value)} />
      </div>
      <div className="flex items-start gap-2">
        <span className="w-14 shrink-0 pt-2 text-xs font-medium text-muted">프롬프트</span>
        <textarea className={`${inputCls} min-h-20 flex-1`} value={prompt} onChange={(e) => setPrompt(e.target.value)} />
      </div>
      {error && <Alert kind="error">{error}</Alert>}
      <div className="flex items-center gap-2 pl-16">
        <Button onClick={() => void save()} disabled={busy || !dirty}>
          {busy ? "저장 중…" : "수정 저장"}
        </Button>
        <Button variant="outline" onClick={() => { if (confirm("이 스타일을 삭제할까요?")) void onDelete(); }} disabled={busy}>
          삭제
        </Button>
      </div>
    </div>
  );
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<LLMSettings | null>(null);
  const [comfyui, setComfyui] = useState<ComfyUISettings | null>(null);
  const [apiBase, setApiBase] = useState("");
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [comfyBase, setComfyBase] = useState("");
  const [busy, setBusy] = useState(false);
  const [comfyBusy, setComfyBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [comfySaved, setComfySaved] = useState(false);

  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState<string>("");
  const [style, setStyle] = useState<StyleOut | null>(null);

  const load = useCallback(async () => {
    try {
      const [s, c] = await Promise.all([api.getLLMSettings(), api.getComfyUISettings()]);
      setSettings(s);
      setComfyui(c);
      setApiBase(s.api_base);
      setModel(s.model);
      setComfyBase(c.base_url);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "설정을 불러오지 못했습니다.");
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  useEffect(() => {
    api.projects().then(setProjects).catch(() => {});
  }, []);

  const loadStyle = useCallback(() => {
    if (!selectedProject) { setStyle(null); return; }
    api.getStyle(Number(selectedProject)).then(setStyle).catch(() => setStyle(null));
  }, [selectedProject]);

  useEffect(() => { void loadStyle(); }, [loadStyle]);

  async function save() {
    if (busy) return;
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      const patch: { api_base?: string; model?: string; api_key?: string } = {};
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

  async function saveComfy() {
    if (comfyBusy) return;
    setComfyBusy(true);
    setError(null);
    setComfySaved(false);
    try {
      const patch: { base_url?: string } = {};
      if (comfyBase.trim() !== comfyui?.base_url) patch.base_url = comfyBase.trim();
      const c = await api.saveComfyUISettings(patch);
      setComfyui(c);
      setComfyBase(c.base_url);
      setComfySaved(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "ComfyUI 설정을 저장하지 못했습니다.");
    } finally {
      setComfyBusy(false);
    }
  }

  const pid = Number(selectedProject);

  async function styleSelect(value: string) {
    if (!selectedProject) return;
    const s = value === "" ? null : value;
    setStyle((prev) => (prev ? { ...prev, selected: s } : prev));
    try {
      setStyle(await api.selectStyle(pid, s));
    } catch (e) {
      setError(e instanceof Error ? e.message : "스타일 선택에 실패했습니다.");
    }
  }

  async function styleAdd(name: string, prompt: string) {
    const id = `style_${Date.now()}`;
    const updated = await api.addStylePreset(pid, { id, name, prompt });
    setStyle(updated);
  }

  async function styleUpdate(presetId: string, name: string, prompt: string) {
    const updated = await api.updateStylePreset(pid, presetId, { name, prompt });
    setStyle(updated);
  }

  async function styleDelete(presetId: string) {
    await api.deleteStylePreset(pid, presetId);
    loadStyle();
  }

  function sourceOf(key: string): string | null {
    return settings?.source?.[key] ?? null;
  }

  function comfySourceOf(key: string): string | null {
    return comfyui?.source?.[key] ?? null;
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

  function ComfySourceBadge({ field }: { field: "base_url" }) {
    const src = comfySourceOf(field);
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
        <h1 className="mt-4 font-display text-3xl tracking-tight">설정</h1>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-soft">
          LLM·ComfyUI 서버 정보를 관리합니다. 저장한 값은 즉시 적용되며,
          우선순위는 <b>저장된 값 &gt; 환경 변수 &gt; 기본값</b>입니다.
        </p>
      </header>

      {settings === null && !error ? (
        <div className="flex justify-center py-12"><Spinner label="설정 불러오는 중…" /></div>
      ) : (
        <div className="mt-8 grid gap-8">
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
            </div>
          </Card>

          <Card>
            <SectionTitle sub="저장 후 다음 생성 요청부터 적용됩니다.">ComfyUI 서버</SectionTitle>
            <div className="grid gap-5">
              <Field label="Base URL" hint="예: http://127.0.0.1:8188">
                <input
                  className={inputCls}
                  value={comfyBase}
                  onChange={(e) => { setComfyBase(e.target.value); setComfySaved(false); }}
                  placeholder="http://127.0.0.1:8188"
                />
              </Field>
              <div className="-mt-3 flex justify-end"><ComfySourceBadge field="base_url" /></div>

              <div className="flex items-center gap-3">
                <Button onClick={() => void saveComfy()} disabled={comfyBusy}>
                  {comfyBusy ? "저장 중…" : "설정 저장"}
                </Button>
                {comfySaved && <span className="text-sm text-accent-deep">✓ 저장되었습니다</span>}
              </div>
            </div>
          </Card>

          <Card>
            <SectionTitle sub="선택한 스타일 프롬프트는 프로젝트의 모든 이미지 생성 시 자동 추가되어 분위기가 유지됩니다.">기본 프롬프트 (전체 분위기)</SectionTitle>
            <div className="grid gap-5">
              <Field label="대상 프로젝트">
                <select
                  className={inputCls}
                  value={selectedProject}
                  onChange={(e) => setSelectedProject(e.target.value)}
                >
                  <option value="">— 선택하세요 —</option>
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>{p.title}</option>
                  ))}
                </select>
              </Field>

              {selectedProject && style && (
                <>
                  <Field label="활성 스타일" hint="이미지·캐릭터 생성 시 해당 프롬프트가 끝에 추가됩니다">
                    <select
                      className={inputCls}
                      value={style.selected ?? ""}
                      onChange={(e) => void styleSelect(e.target.value)}
                    >
                      <option value="">— 없음 —</option>
                      {style.presets.map((p) => (
                        <option key={p.id} value={p.id}>{p.name}</option>
                      ))}
                    </select>
                  </Field>

                  {style.presets.length === 0 && (
                    <p className="text-sm text-muted">등록된 스타일이 없습니다. 아래에서 추가하세요.</p>
                  )}

                  <div className="grid gap-4">
                    {style.presets.map((preset) => (
                      <div key={preset.id}>
                        <div className="mb-1 flex items-center gap-2">
                          <span className="text-sm font-medium text-ink">{preset.name}</span>
                          {style.selected === preset.id && <Badge tone="accent">활성</Badge>}
                        </div>
                        <PresetEditor
                          preset={preset}
                          busy={busy}
                          onSave={(n, p) => void styleUpdate(preset.id, n, p)}
                          onDelete={() => void styleDelete(preset.id)}
                        />
                      </div>
                    ))}
                  </div>

                  <AddPresetForm onAdd={(n, p) => void styleAdd(n, p)} busy={busy} />
                </>
              )}
              {!selectedProject && (
                <p className="text-sm text-muted">프로젝트를 선택하면 스타일 프리셋을 관리할 수 있습니다.</p>
              )}
            </div>
          </Card>

          {error && <Alert kind="error">{error}</Alert>}
        </div>
      )}
    </div>
  );
}

function AddPresetForm({ onAdd, busy }: { onAdd: (name: string, prompt: string) => void; busy: boolean }) {
  const [name, setName] = useState("");
  const [prompt, setPrompt] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    if (busy || !name.trim() || !prompt.trim()) return;
    setError(null);
    try {
      await onAdd(name.trim(), prompt.trim());
      setName("");
      setPrompt("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "추가에 실패했습니다.");
    }
  }

  return (
    <div className="border-t border-line pt-4">
      <p className="mb-2 text-sm font-medium text-soft">새 스타일 추가</p>
      <div className="grid gap-2">
        <div className="flex items-center gap-2">
          <span className="w-14 shrink-0 text-xs font-medium text-muted">이름</span>
          <input className={`${inputCls} !w-auto flex-1`} value={name} onChange={(e) => setName(e.target.value)} placeholder="예: SF, 수채화…" />
        </div>
        <div className="flex items-start gap-2">
          <span className="w-14 shrink-0 pt-2 text-xs font-medium text-muted">프롬프트</span>
          <textarea className={`${inputCls} min-h-20 flex-1`} value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="영문 생성 프롬프트" />
        </div>
      </div>
      {error && <Alert kind="error">{error}</Alert>}
      <div className="mt-2 flex items-center gap-2 pl-16">
        <Button variant="outline" onClick={() => void submit()} disabled={busy || !name.trim() || !prompt.trim()}>
          {busy ? "추가 중…" : "추가"}
        </Button>
      </div>
    </div>
  );
}