// 백엔드(FastAPI) 클라이언트. 모든 API 호출은 이 모듈을 통해서만 수행한다.

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

// ---------- 타입 ----------

export interface Project {
  id: number;
  title: string;
  description?: string | null;
  created_at: string;
}

export interface SourceDocument {
  id: number;
  filename: string;
  content_text: string;
  file_path?: string | null;
  char_count: number;
  created_at: string;
}

export interface AnalysisCharacter {
  name: string;
  role?: string;
  description?: string;
}

export interface AnalysisEpisode {
  title: string;
  summary?: string;
}

export interface AnalysisResult {
  logline?: string;
  themes?: string[];
  characters?: AnalysisCharacter[];
  episodes?: AnalysisEpisode[];
}

export type BibleStatus = "DRAFT" | "REVIEW" | "APPROVED" | "REJECTED";

export interface CharacterData {
  appearance?: {
    age?: number | null;
    hair?: string;
    eyes?: string;
    face_shape?: string;
  };
  personality?: { traits?: string[]; speech_style?: string };
  default_outfit?: { description?: string };
  visual_constraints?: string[];
}

export interface WorldData {
  era?: string;
  setting?: string;
  locations?: string[];
  props?: string[];
  lighting_rules?: string[];
  color_palette?: string[];
}

export interface BibleEntry {
  kind: "character" | "world";
  id: number;
  name: string;
  version: number;
  status: BibleStatus;
  data: CharacterData & WorldData;
}

export interface ShotOut {
  id: number;
  number: number;
  camera?: { shot_size?: string; angle?: string; movement?: string } | null;
  action?: string | null;
  character_codes?: string[];
}

export interface SceneOut {
  id: number;
  number: number;
  title?: string | null;
  location?: string | null;
  time_of_day?: string | null;
  summary?: string | null;
  shots: ShotOut[];
}

export interface EpisodeOut {
  id: number;
  number: number;
  title?: string | null;
  summary?: string | null;
  scenes: SceneOut[];
}

// LLM 설정 (backend/api/settings.py)
export type SettingSource = "file" | "env" | "default";

export interface LLMSettings {
  api_base: string;
  model: string;
  api_key_masked: string;
  source?: Record<string, SettingSource>;
}

// ---------- 클라이언트 ----------

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* 본문이 JSON이 아닌 경우 */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  // 프로젝트
  listProjects: () => request<Project[]>("/api/projects"),
  getProject: (id: number) => request<Project>(`/api/projects/${id}`),
  createProject: (title: string, description?: string) =>
    request<Project>("/api/projects", {
      method: "POST",
      body: JSON.stringify({ title, ...(description && { description }) }),
    }),
  deleteProject: (id: number) =>
    request<void>(`/api/projects/${id}`, { method: "DELETE" }),

  // 원작 문서
  listDocuments: (pid: number) =>
    request<SourceDocument[]>(`/api/projects/${pid}/documents`),
  addTextDocument: (pid: number, text: string) =>
    request<SourceDocument>(`/api/projects/${pid}/documents`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  uploadDocument: async (pid: number, file: File): Promise<SourceDocument> => {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${API_BASE}/api/projects/${pid}/documents/upload`, {
      method: "POST",
      body: form,
    });
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try {
        const body = await res.json();
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      } catch { /* ignore */ }
      throw new Error(detail);
    }
    return res.json() as Promise<SourceDocument>;
  },

  // 바이블 (분석 → 승인 → 생성)
  analyzeBible: (pid: number, text?: string) =>
    request<AnalysisResult>(`/api/projects/${pid}/bible/analyze`, {
      method: "POST",
      body: JSON.stringify(text ? { text } : {}),
    }),
  buildBible: (pid: number, analysis?: AnalysisResult, text?: string) =>
    request<BibleEntry[]>(`/api/projects/${pid}/bible/build`, {
      method: "POST",
      body: JSON.stringify({
        ...(analysis && { analysis }),
        ...(text && { text }),
      }),
    }),
  listCharacters: (pid: number) =>
    request<BibleEntry[]>(`/api/projects/${pid}/bible/characters`),
  getWorld: (pid: number) => request<BibleEntry>(`/api/projects/${pid}/bible/world`),

  // 시나리오 분해
  breakdownScript: (pid: number, synopsis: string) =>
    request<EpisodeOut[]>(`/api/projects/${pid}/script/breakdown`, {
      method: "POST",
      body: JSON.stringify({ synopsis }),
    }),
  saveScript: (pid: number, synopsis: string, episodes?: EpisodeOut[]) =>
    request<EpisodeOut[]>(`/api/projects/${pid}/script/save`, {
      method: "POST",
      body: JSON.stringify({
        synopsis,
        ...(episodes && { episodes }),
      }),
    }),
  listScripts: (pid: number) => request<EpisodeOut[]>(`/api/projects/${pid}/script`),

  // LLM 설정
  getLLMSettings: () => request<LLMSettings>("/api/settings/llm"),
  saveLLMSettings: (patch: { api_base?: string; api_key?: string; model?: string }) =>
    request<LLMSettings>("/api/settings/llm", {
      method: "PUT",
      body: JSON.stringify(patch),
    }),
};

// ---------- 포맷 헬퍼 ----------

export function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString("ko-KR", {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return iso;
  }
}

export const STATUS_LABEL: Record<BibleStatus, string> = {
  DRAFT: "초안",
  REVIEW: "검토 중",
  APPROVED: "승인됨",
  REJECTED: "반려됨",
};
