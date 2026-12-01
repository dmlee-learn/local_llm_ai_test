const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: { "Content-Type": "application/json", ...options?.headers },
    });
  } catch (e) {
    // 네트워크 오류 (백엔드 미기동 / CORS / 타임아웃) — "Failed to fetch" 대신 원인 명시
    const reason = e instanceof Error ? e.message : String(e);
    throw new Error(`백엔드 서버에 연결하지 못했습니다 (${API_BASE}). 서버가 실행 중인지 확인하세요. [${reason}]`);
  }
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (body.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* 본문이 JSON이 아닌 경우 */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

function json(method: string, body?: unknown): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) };
}

// ---------------------------------------------------------------- 타입
export interface StylePreset {
  id: string;
  name: string;
  prompt: string;
}

export interface Project {
  id: number;
  title: string;
  description: string | null;
  status: string;
  created_at: string;
  /** 검토(REVIEW) 대기 중인 캐릭터·세계관 수 — 승인 대기 뱃지용 */
  pending_reviews: number;
  style: string | null;
  style_presets: StylePreset[];
}

export interface StyleOut {
  selected: string | null;
  presets: StylePreset[];
}

export interface DocumentOut {
  id: number;
  project_id: number;
  filename: string | null;
  char_count: number;
  created_at: string;
}

export interface DocumentContentOut extends DocumentOut {
  content_text: string | null;
}

/** 캐릭터 / 세계관 설정 통합 출력 (BibleOut) */
export interface BibleEntry {
  id: number;
  entity_type: "character" | "world_setting";
  name: string | null;
  character_code: string | null;
  version: number;
  status: string;
  content: Record<string, unknown>;
}

export interface ShotOut {
  id: number;
  number: number;
  camera: Record<string, string> | null;
  action: string | null;
  character_codes: string[];
  asset_id: number | null;
}

export interface SceneOut {
  id: number;
  number: number;
  title: string | null;
  location: string | null;
  time_of_day: string | null;
  summary: string | null;
  shots: ShotOut[];
}

export interface EpisodeOut {
  id: number;
  number: number;
  title: string | null;
  summary: string | null;
  scenes: SceneOut[];
}

export interface ApprovalOut {
  id: number;
  project_id: number;
  entity_type: string;
  entity_id: number;
  version: number | null;
  decision: string;
  comment: string | null;
  approved_by: string;
  created_at: string;
}

export interface BatchShotResult {
  shot_id: number;
  prompt_generated: boolean;
  job_id: number | null;
  error: string | null;
}

export interface BatchGenerateOut {
  results: BatchShotResult[];
  total: number;
}

export interface GenerateResult {
  job_id: number;
  status: string;
  result: Record<string, unknown> | null;
  error: string | null;
}

export interface JobOut {
  job_id: number;
  kind: string;
  status: string;
  result: Record<string, unknown> | null;
  error: string | null;
  created_at: string | null;
  assets: { id: number; kind: string; file_path: string | null }[];
}

export interface AssetOut {
  id: number;
  shot_id: number | null;
  kind: string;
  file_path: string | null;
  job_id: number | null;
  created_at: string | null;
}

export interface ContinuityIssue {
  category: string;
  severity: string;
  character: string | null;
  description: string;
  suggestion: string;
}

export interface ContinuityResult {
  consistent: boolean;
  summary: string;
  issues: ContinuityIssue[];
}

/** 생성 결과물 미리보기 URL (백엔드 자재 서빙 엔드포인트) */
export function assetUrl(assetId: number): string {
  return `${API_BASE}/api/assets/${assetId}`;
}

export interface LLMSettings {
  api_base: string;
  api_key_masked: string;
  model: string;
  source: Record<string, string>;
}

export interface ComfyUISettings {
  base_url: string;
  source: Record<string, string>;
}

export type SettingSource = "file" | "env" | "default";

/** Story Agent 분석 결과 (StorySettings) */
export interface AnalysisResult {
  title: string;
  genre: string[];
  synopsis: string;
  themes: string[];
  tone: string | null;
  characters: { name: string; role: string | null; brief: string | null }[];
  episodes: { number: number; title: string; summary: string | null }[];
}

export const STATUS_LABEL: Record<string, string> = {
  DRAFT: "초안",
  GENERATING: "생성 중",
  REVIEW: "검토 대기",
  APPROVED: "승인됨",
  REJECTED: "반려됨",
  REVISION: "수정 필요",
  FAILED: "실패",
};

// ---------------------------------------------------------------- API
export const api = {
  // projects
  projects: () => request<Project[]>("/api/projects"),
  getProject: (id: number) => request<Project>(`/api/projects/${id}`),
  createProject: (title: string, description?: string) =>
    request<Project>("/api/projects", json("POST", { title, description })),
  deleteProject: (id: number) => request<void>(`/api/projects/${id}`, { method: "DELETE" }),

  // style presets
  getStyle: (projectId: number) => request<StyleOut>(`/api/projects/${projectId}/style`),
  selectStyle: (projectId: number, style: string | null) =>
    request<StyleOut>(`/api/projects/${projectId}/style`, json("PATCH", { style })),
  addStylePreset: (projectId: number, preset: StylePreset) =>
    request<StyleOut>(`/api/projects/${projectId}/style`, json("POST", preset)),
  updateStylePreset: (projectId: number, presetId: string, preset: { name: string; prompt: string }) =>
    request<StyleOut>(`/api/projects/${projectId}/style/${presetId}`, json("PUT", preset)),
  deleteStylePreset: (projectId: number, presetId: string) =>
    request<void>(`/api/projects/${projectId}/style/${presetId}`, { method: "DELETE" }),

  // documents
  documents: (projectId: number) => request<DocumentOut[]>(`/api/projects/${projectId}/documents`),
  getDocument: (projectId: number, documentId: number) =>
    request<DocumentContentOut>(`/api/projects/${projectId}/documents/${documentId}`),
  uploadDocument: async (projectId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<DocumentOut>(`/api/projects/${projectId}/documents/upload`, { method: "POST", body: form });
  },
  addTextDocument: (projectId: number, text: string, filename?: string) =>
    request<DocumentOut>(`/api/projects/${projectId}/documents`, json("POST", { text, filename })),

  // bible
  analyzeSource: (projectId: number, text?: string) =>
    request<AnalysisResult>(`/api/projects/${projectId}/bible/analyze`, json("POST", { text })),
  buildBible: (projectId: number, analysis?: Record<string, unknown>) =>
    request<BibleEntry[]>(`/api/projects/${projectId}/bible/build`, json("POST", { analysis })),
  characters: (projectId: number) => request<BibleEntry[]>(`/api/projects/${projectId}/bible/characters`),
  world: async (projectId: number): Promise<BibleEntry | null> => {
    try {
      return await request<BibleEntry>(`/api/projects/${projectId}/bible/world`);
    } catch (e) {
      if (e instanceof Error && e.message.startsWith("404")) return null;
      throw e;
    }
  },

  // script
  breakdownScript: (projectId: number, synopsis: string, episodes?: Record<string, unknown>[]) =>
    request<EpisodeOut[]>(`/api/projects/${projectId}/script/breakdown`, json("POST", { synopsis, episodes })),
  saveScript: (projectId: number, synopsis: string, episodes?: Record<string, unknown>[]) =>
    request<EpisodeOut[]>(`/api/projects/${projectId}/script/save`, json("POST", { synopsis, episodes })),
  script: (projectId: number) => request<EpisodeOut[]>(`/api/projects/${projectId}/script`),

  // approvals
  approvals: (projectId: number) => request<ApprovalOut[]>(`/api/projects/${projectId}/approvals`),
  submitApproval: (
    projectId: number,
    payload: { entity_type: string; entity_id: number; version?: number; decision: string; comment?: string },
  ) => request<ApprovalOut>(`/api/projects/${projectId}/approvals`, json("POST", payload)),
  approveAll: (projectId: number) =>
    request<{ approved: number; entities: { entity_type: string; entity_id: number; version: number; name: string | null }[] }>(
      `/api/projects/${projectId}/approvals/approve-all`, json("POST", {}),
    ),

  // settings
  getLLMSettings: () => request<LLMSettings>("/api/settings/llm"),
  saveLLMSettings: (patch: { api_base?: string; api_key?: string; model?: string }) =>
    request<LLMSettings>("/api/settings/llm", json("PUT", patch)),
  getComfyUISettings: () => request<ComfyUISettings>("/api/settings/comfyui"),
  saveComfyUISettings: (patch: { base_url?: string }) =>
    request<ComfyUISettings>("/api/settings/comfyui", json("PUT", patch)),

  // generate (프롬프트 생성 + ComfyUI 비동기 생성)
  batchGenerate: (projectId: number, shotIds: number[]) =>
    request<BatchGenerateOut>(`/api/projects/${projectId}/generate/batch`, json("POST", { shot_ids: shotIds })),
  makeShotPrompts: (projectId: number, shotId: number) =>
    request<{ image_prompt: string; video_prompt: string }>(
      `/api/projects/${projectId}/generate/prompts/${shotId}`,
      json("POST"),
    ),
  getShotPrompts: (projectId: number, shotId: number) =>
    request<{ image_prompt: string | null; video_prompt: string | null }>(
      `/api/projects/${projectId}/generate/prompts/${shotId}`,
    ),
  generate: (
    projectId: number,
    payload: { shot_id: number; kind: string; width?: number; height?: number; seed?: number; reference_image_id?: number },
  ) =>
    request<GenerateResult>(`/api/projects/${projectId}/generate`, json("POST", payload)),
  getJob: (projectId: number, jobId: number) =>
    request<JobOut>(`/api/projects/${projectId}/generate/jobs/${jobId}`),
  assets: (projectId: number, shotId?: number) =>
    request<AssetOut[]>(
      `/api/projects/${projectId}/generate/assets${shotId != null ? `?shot_id=${shotId}` : ""}`,
    ),
  characterImage: (projectId: number, characterId: number, seed?: number) =>
    request<{ job_id: number; character_code: string }>(
      `/api/projects/${projectId}/generate/characters/${characterId}/image`,
      json("POST", { width: 1024, height: 1024, seed: seed ?? null }),
    ),
  characterAssets: (projectId: number, characterCode: string) =>
    request<AssetOut[]>(`/api/projects/${projectId}/generate/characters/${characterCode}/assets`),

  // continuity (Phase 2 — 연속성 검수)
  checkContinuity: (projectId: number, shotId: number) =>
    request<{ job_id: number; status: string }>(
      `/api/projects/${projectId}/continuity/check?shot_id=${shotId}`,
      json("POST"),
    ),
  getContinuityJob: (projectId: number, jobId: number) =>
    request<{ job_id: number; kind: string; status: string; result: ContinuityResult | null; error: string | null }>(
      `/api/projects/${projectId}/continuity/jobs/${jobId}`,
    ),
};
