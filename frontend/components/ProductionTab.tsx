"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, assetUrl, type AssetOut, type ContinuityResult, type EpisodeOut, type JobOut } from "@/lib/api";
import {
  Alert, Badge, Button, Card, EmptyState, Spinner, SectionTitle,
} from "@/components/ui";

interface FlatShot {
  shot: { id: number; number: number; camera: Record<string, string> | null; action: string | null; character_codes: string[] };
  sceneTitle: string;
  epNumber: number;
}

function flattenShots(episodes: EpisodeOut[]): FlatShot[] {
  const out: FlatShot[] = [];
  for (const ep of episodes) {
    for (const s of ep.scenes) {
      for (const shot of s.shots) {
        out.push({ shot, sceneTitle: s.title ?? `장면 ${s.number}`, epNumber: ep.number });
      }
    }
  }
  return out;
}

const CATEGORY_LABEL: Record<string, string> = {
  face: "얼굴",
  outfit: "의상",
  prop: "소품",
  lighting: "조명",
  space: "공간",
};

function categoryLabel(cat: string): string {
  return CATEGORY_LABEL[cat] ?? cat;
}

function JobBadge({ status }: { status: string }) {
  const tone = status === "SUCCEEDED" ? "accent" : status === "FAILED" ? "ink" : "muted";
  const label: Record<string, string> = {
    PENDING: "대기 중",
    RUNNING: "실행 중",
    SUCCEEDED: "완료",
    FAILED: "실패",
  };
  return <Badge tone={tone as "accent" | "ink" | "muted"}>{label[status] ?? status}</Badge>;
}

function AssetThumb({ a, kind }: { a: AssetOut; kind: string }) {
  if (kind === "image") {
    return (
      <a href={assetUrl(a.id)} target="_blank" rel="noreferrer" className="block">
        <img src={assetUrl(a.id)} alt={`이미지 ${a.id}`} className="h-32 w-auto rounded border border-line" />
      </a>
    );
  }
  return (
    <a href={assetUrl(a.id)} target="_blank" rel="noreferrer" className="block">
      <video src={assetUrl(a.id)} controls className="h-32 w-auto rounded border border-line" />
    </a>
  );
}

export default function ProductionTab({ projectId }: { projectId: number }) {
  const [episodes, setEpisodes] = useState<EpisodeOut[] | null>(null);
  const [selectedShot, setSelectedShot] = useState<number | null>(null);
  const [prompts, setPrompts] = useState<{ image: string; video: string } | null>(null);
  const [busy, setBusy] = useState<null | "prompts" | "gen-image" | "gen-video">(null);
  const [error, setError] = useState<string | null>(null);
  const [job, setJob] = useState<JobOut | null>(null);
  const [assets, setAssets] = useState<AssetOut[]>([]);
  const [continuity, setContinuity] = useState<ContinuityResult | null>(null);
  const [continuityBusy, setContinuityBusy] = useState(false);
  const [seed, setSeed] = useState("");
  const [refImageId, setRefImageId] = useState<number | "">("");
  const pollRef = useRef<number | null>(null);
  const contPollRef = useRef<number | null>(null);

  const loadEpisodes = useCallback(async () => {
    try {
      setEpisodes(await api.script(projectId));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "시나리오를 불러오지 못했습니다.");
    }
  }, [projectId]);

  const loadAssets = useCallback(async () => {
    try {
      setAssets(await api.assets(projectId, selectedShot ?? undefined));
    } catch {
      // 자재가 없는 초기 상태 — 무시
    }
  }, [projectId, selectedShot]);

  useEffect(() => { void loadEpisodes(); }, [loadEpisodes]);
  useEffect(() => { void loadAssets(); }, [loadAssets]);

  useEffect(() => {
    async function loadPrompts() {
      if (selectedShot == null) {
        setPrompts({ image: "", video: "" });
        return;
      }
      try {
        const p = await api.getShotPrompts(projectId, selectedShot);
        setPrompts({ image: p.image_prompt ?? "", video: p.video_prompt ?? "" });
      } catch {
        setPrompts({ image: "", video: "" });
      }
    }
    void loadPrompts();
  }, [projectId, selectedShot]);

  useEffect(() => {
    return () => {
      if (pollRef.current != null) window.clearInterval(pollRef.current);
      if (contPollRef.current != null) window.clearInterval(contPollRef.current);
    };
  }, []);

  useEffect(() => {
    setContinuity(null);
  }, [selectedShot]);

  function startPolling(jobId: number) {
    if (pollRef.current != null) window.clearInterval(pollRef.current);
    pollRef.current = window.setInterval(async () => {
      try {
        const j = await api.getJob(projectId, jobId);
        setJob(j);
        if (j.status === "SUCCEEDED" || j.status === "FAILED") {
          if (pollRef.current != null) window.clearInterval(pollRef.current);
          pollRef.current = null;
          void loadAssets();
        }
      } catch {
        // 폴링 중 일시 오류 — 다음 사이클에 재시도
      }
    }, 2000);
  }

  function startContinuityPolling(jobId: number) {
    if (contPollRef.current != null) window.clearInterval(contPollRef.current);
    contPollRef.current = window.setInterval(async () => {
      try {
        const j = await api.getContinuityJob(projectId, jobId);
        if (j.status === "SUCCEEDED" && j.result) {
          if (contPollRef.current != null) window.clearInterval(contPollRef.current);
          contPollRef.current = null;
          setContinuity(j.result);
          setContinuityBusy(false);
        } else if (j.status === "FAILED") {
          if (contPollRef.current != null) window.clearInterval(contPollRef.current);
          contPollRef.current = null;
          setContinuityBusy(false);
          setError(j.error ?? "연속성 검수에 실패했습니다.");
        }
      } catch {
        // 폴링 중 일시 오류 — 다음 사이클에 재시도
      }
    }, 2000);
  }

  async function runContinuityCheck() {
    if (selectedShot == null || continuityBusy) return;
    setContinuityBusy(true);
    setError(null);
    try {
      const r = await api.checkContinuity(projectId, selectedShot);
      startContinuityPolling(r.job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "연속성 검수 요청에 실패했습니다.");
      setContinuityBusy(false);
    }
  }

  async function makePrompts() {
    if (selectedShot == null || busy) return;
    if (!window.confirm("기존 프롬프트가 있으면 LLM 생성 결과로 덮어씁니다. 계속할까요?")) return;
    setBusy("prompts");
    setError(null);
    try {
      const p = await api.makeShotPrompts(projectId, selectedShot);
      setPrompts({ image: p.image_prompt, video: p.video_prompt });
    } catch (e) {
      setError(e instanceof Error ? e.message : "프롬프트 생성에 실패했습니다.");
    } finally {
      setBusy(null);
    }
  }

  async function generate(kind: "image" | "video") {
    if (selectedShot == null || busy) return;
    setBusy(kind === "image" ? "gen-image" : "gen-video");
    setError(null);
    setJob(null);
    try {
      const payload: { shot_id: number; kind: string; seed?: number; reference_image_id?: number } = {
        shot_id: selectedShot,
        kind,
      };
      const s = parseInt(seed, 10);
      if (!Number.isNaN(s)) payload.seed = s;
      if (kind === "video" && refImageId !== "") payload.reference_image_id = refImageId;
      const g = await api.generate(projectId, payload);
      setJob({ job_id: g.job_id, kind, status: g.status, result: null, error: g.error, created_at: null, assets: [] });
      startPolling(g.job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "생성 요청에 실패했습니다.");
      setBusy(null);
    }
  }

  const shots = episodes ? flattenShots(episodes) : [];

  if (error && !episodes) return <Alert kind="error">{error}</Alert>;
  if (episodes === null) {
    return <div className="flex justify-center py-12"><Spinner /></div>;
  }

  return (
    <div>
      <SectionTitle sub="컷을 선택해 프롬프트를 만들고 ComfyUI로 이미지/영상을 생성하세요.">
        이미지·영상 제작
      </SectionTitle>

      {shots.length === 0 ? (
        <EmptyState title="제작할 컷이 없습니다" desc='"시나리오·콘티" 탭에서 줄거리를 분해하고 저장한 뒤 다시 오세요.' />
      ) : (
        <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
          <Card className="max-h-[70vh] overflow-y-auto p-4">
            <h3 className="mb-3 text-sm font-semibold text-ink">컷 목록</h3>
            <ul className="space-y-1.5">
              {shots.map(({ shot, sceneTitle, epNumber }) => (
                <li key={shot.id}>
                  <button
                    onClick={() => { setSelectedShot(shot.id); setJob(null); }}
                    className={`w-full rounded px-3 py-2 text-left text-sm transition-colors ${
                      selectedShot === shot.id ? "bg-accent/10 text-accent-deep" : "text-soft hover:bg-wash"
                    }`}
                  >
                    <span className="font-medium">EP{epNumber} · S{shot.number}</span>
                    <span className="block truncate text-xs text-muted">{sceneTitle}</span>
                    {shot.camera && <span className="block truncate text-xs text-muted">카메라: {JSON.stringify(shot.camera)}</span>}
                  </button>
                </li>
              ))}
            </ul>
          </Card>

          <div className="space-y-4">
            {selectedShot == null ? (
              <EmptyState title="왼쪽에서 컷을 선택하세요" />
            ) : (
              <>
                <Card className="p-4">
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-ink">프롬프트</h3>
                    <Button onClick={() => void makePrompts()} disabled={busy !== null}>
                      {busy === "prompts" ? "생성 중…" : "프롬프트 생성 (LLM)"}
                    </Button>
                  </div>
                  {error && <div className="mb-3"><Alert kind="error">{error}</Alert></div>}
                  {prompts === null ? (
                    <div className="flex justify-center py-6"><Spinner label="프롬프트 불러오는 중…" /></div>
                  ) : (
                    <div className="space-y-3">
                      <div>
                        <p className="mb-1 text-xs font-medium text-muted">이미지 (Flux) — 직접 수정 가능</p>
                        <textarea
                          className="min-h-28 w-full rounded border border-line bg-white px-3 py-2 text-xs leading-relaxed text-ink placeholder:text-muted focus:border-accent focus:outline-none"
                          value={prompts.image}
                          onChange={(e) => setPrompts({ ...prompts, image: e.target.value })}
                          placeholder="이미지 프롬프트를 입력하거나 LLM으로 생성하세요."
                        />
                      </div>
                      <div>
                        <p className="mb-1 text-xs font-medium text-muted">영상 (Wan) — 직접 수정 가능</p>
                        <textarea
                          className="min-h-28 w-full rounded border border-line bg-white px-3 py-2 text-xs leading-relaxed text-ink placeholder:text-muted focus:border-accent focus:outline-none"
                          value={prompts.video}
                          onChange={(e) => setPrompts({ ...prompts, video: e.target.value })}
                          placeholder="영상 프롬프트를 입력하거나 LLM으로 생성하세요."
                        />
                      </div>
                      <div className="flex flex-wrap items-end gap-3 rounded border border-line bg-wash/40 p-3">
                        <label className="block">
                          <span className="mb-1 block text-xs font-medium text-muted">시드 (선택, 재생성 시 일관성)</span>
                          <input
                            className="w-32 rounded border border-line bg-white px-2 py-1.5 text-xs text-ink focus:border-accent focus:outline-none"
                            value={seed}
                            onChange={(e) => setSeed(e.target.value)}
                            placeholder="123456"
                            inputMode="numeric"
                          />
                        </label>
                        <label className="block">
                          <span className="mb-1 block text-xs font-medium text-muted">I2V 참조 이미지 (영상 생성용)</span>
                          <select
                            className="rounded border border-line bg-white px-2 py-1.5 text-xs text-ink focus:border-accent focus:outline-none"
                            value={refImageId}
                            onChange={(e) => setRefImageId(e.target.value === "" ? "" : Number(e.target.value))}
                          >
                            <option value="">자동 (최신 이미지)</option>
                            {assets.filter((a) => a.kind === "image").map((a) => (
                              <option key={a.id} value={a.id}>이미지 #{a.id}</option>
                            ))}
                          </select>
                        </label>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <Button onClick={() => void generate("image")} disabled={busy !== null || !prompts.image.trim()}>
                          {busy === "gen-image" ? "이미지 생성 중…" : "이미지 생성"}
                        </Button>
                        <Button variant="outline" onClick={() => void generate("video")} disabled={busy !== null || !prompts.video.trim()}>
                          {busy === "gen-video" ? "영상 생성 중…" : "영상 생성 (I2V)"}
                        </Button>
                      </div>
                    </div>
                  )}
                </Card>

                {job && (
                  <Card className="p-4">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-ink">생성 작업 #{job.job_id}</h3>
                      <JobBadge status={job.status} />
                    </div>
                    {job.status === "FAILED" && job.error && (
                      <div className="mt-2"><Alert kind="error">{job.error}</Alert></div>
                    )}
                    {(job.status === "PENDING" || job.status === "RUNNING") && (
                      <div className="mt-3 flex items-center gap-2 text-sm text-muted"><Spinner /> ComfyUI에서 생성 중입니다…</div>
                    )}
                  </Card>
                )}

                <Card className="p-4">
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-ink">연속성 검수</h3>
                    <Button
                      variant="outline"
                      onClick={() => void runContinuityCheck()}
                      disabled={continuityBusy || !prompts?.image.trim()}
                    >
                      {continuityBusy ? "검수 중…" : "연속성 검수 (LLM)"}
                    </Button>
                  </div>
                  <p className="mb-3 text-xs text-muted">
                    이 컷의 프롬프트를 저장된 캐릭터 바이블·세계관과 대조해 외형/의상/소품/조명/공간 불일치를 찾습니다.
                  </p>
                  {continuityBusy && !continuity && (
                    <div className="flex items-center gap-2 text-sm text-muted"><Spinner /> 검수 중입니다…</div>
                  )}
                  {continuity && (
                    <div className="space-y-3">
                      <Alert kind={continuity.consistent ? "success" : "error"}>
                        {continuity.consistent ? "✓ 큰 문제 없음" : `⚠ ${continuity.issues.length}개 불일치`}
                        {continuity.summary && <span className="ml-2">{continuity.summary}</span>}
                      </Alert>
                      {continuity.issues.map((issue, i) => (
                        <div key={i} className="rounded border border-line bg-wash/50 p-3 text-sm">
                          <div className="flex flex-wrap items-center gap-2">
                            <Badge tone={issue.severity === "critical" ? "ink" : issue.severity === "major" ? "accent" : "muted"}>
                              {issue.severity}
                            </Badge>
                            <span className="font-medium">{categoryLabel(issue.category)}</span>
                            {issue.character && <span className="text-muted">· {issue.character}</span>}
                          </div>
                          <p className="mt-1.5 leading-relaxed text-soft">{issue.description}</p>
                          {issue.suggestion && (
                            <p className="mt-1.5 text-xs leading-relaxed text-muted">
                              <span className="font-medium text-ink">수정 제안:</span> {issue.suggestion}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              </>
            )}

            <Card className="p-4">
              <h3 className="mb-3 text-sm font-semibold text-ink">생성 결과물 {selectedShot != null && "(선택된 컷)"}</h3>
              {assets.length === 0 ? (
                <p className="text-sm text-muted">아직 생성된 결과물이 없습니다.</p>
              ) : (
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  {assets.map((a) => (
                    <div key={a.id} className="space-y-1">
                      <AssetThumb a={a} kind={a.kind} />
                      <p className="text-xs text-muted">{a.kind} · #{a.id}</p>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}