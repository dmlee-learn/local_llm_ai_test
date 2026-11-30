const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...options?.headers },
  });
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
export interface Project {
  id: number;
  title: string;
  description: string | null;
  status: string;
  created_at: string;
  /** 검토(REVIEW) 대기 중인 캐릭터·세계관 수 — 승인 대기 뱃지용 */
  pending_reviews: number;
}

export interface DocumentOut {
  id: number;
  project_id: number;
  filename: string | null;
  char_count: number;
  created_at: string;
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
  camera: string | null;
  action: string | null;
  character_codes: string[];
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

  // documents
  documents: (projectId: number) => request<DocumentOut[]>(`/api/projects/${projectId}/documents`),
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

  // settings
  getLLMSettings: () => request<LLMSettings>("/api/settings/llm"),
  saveLLMSettings: (patch: { api_base?: string; api_key?: string; model?: string }) =>
    request<LLMSettings>("/api/settings/llm", json("PUT", patch)),

  // generate (프롬프트 생성 + ComfyUI 비동기 생성)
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
