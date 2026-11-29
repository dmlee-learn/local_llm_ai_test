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

// ---------------------------------------------------------------- API
export const api = {
  // projects
  projects: () => request<Project[]>("/api/projects"),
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
    request<Record<string, unknown>>(`/api/projects/${projectId}/bible/analyze`, json("POST", { text })),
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
    request<Record<string, unknown>>(`/api/projects/${projectId}/script/breakdown`, json("POST", { synopsis, episodes })),
  saveScript: (projectId: number, synopsis: string, episodes?: Record<string, unknown>[]) =>
    request<EpisodeOut[]>(`/api/projects/${projectId}/script/save`, json("POST", { synopsis, episodes })),
  script: (projectId: number) => request<EpisodeOut[]>(`/api/projects/${projectId}/script`),

  // approvals
  approvals: (projectId: number) => request<ApprovalOut[]>(`/api/projects/${projectId}/approvals`),
  submitApproval: (
    projectId: number,
    payload: { entity_type: string; entity_id: number; version?: number; decision: string; comment?: string },
  ) => request<ApprovalOut>(`/api/projects/${projectId}/approvals`, json("POST", payload)),
};
