"use client";

import { useCallback, useEffect, useState } from "react";
import { api, STATUS_LABEL, type AssetOut, type BibleEntry } from "@/lib/api";
import { Alert, Badge, Button, Card, EmptyState, SectionTitle, Spinner } from "@/components/ui";

const PROVENANCE_LABEL: Record<string, string> = {
  SOURCE: "원작",
  INFERRED: "추론",
  GENERATED: "창작",
  USER_APPROVED: "확정",
};

/** {value, provenance} 구조에서 사람 친화적 표시. 원본 객체가 아니면 null. */
function provenanceOf(value: unknown): { text: string; prov?: string } | null {
  if (typeof value !== "object" || value === null) return null;
  const v = value as Record<string, unknown>;
  if (!("value" in v)) return null;
  const text =
    typeof v.value === "object" && v.value !== null
      ? JSON.stringify(v.value)
      : Array.isArray(v.value)
        ? v.value.map(String).join(", ")
        : String(v.value);
  const prov = typeof v.provenance === "string" ? v.provenance : undefined;
  return { text, prov };
}

function ValueNode({ value }: { value: unknown }) {
  const p = provenanceOf(value);
  if (p) {
    return (
      <span className="inline-flex flex-wrap items-center gap-1.5">
        <span>{p.text}</span>
        {p.prov && (
          <Badge tone={p.prov === "USER_APPROVED" ? "accent" : "muted"}>
            {PROVENANCE_LABEL[p.prov] ?? p.prov}
          </Badge>
        )}
      </span>
    );
  }
  if (Array.isArray(value)) {
    return <span>{value.map((x) => (typeof x === "object" && x !== null ? JSON.stringify(x) : String(x))).join(", ")}</span>;
  }
  if (typeof value === "object" && value !== null) {
    const nested = value as Record<string, unknown>;
    const entries = Object.entries(nested);
    return (
      <span className="block space-y-1">
        {entries.map(([k, v]) => (
          <span key={k} className="block text-sm">
            <span className="text-muted">{k}: </span>
            <ValueNode value={v} />
          </span>
        ))}
      </span>
    );
  }
  return <span>{String(value)}</span>;
}

function ContentList({ data }: { data: Record<string, unknown> }) {
  const entries = Object.entries(data);
  if (entries.length === 0) return <p className="text-sm text-muted">내용이 없습니다.</p>;
  return (
    <dl className="space-y-2">
      {entries.map(([key, value]) => (
        <div key={key}>
          <dt className="text-xs font-medium text-muted">{key}</dt>
          <dd className="mt-0.5 text-sm leading-relaxed">
            <ValueNode value={value} />
          </dd>
        </div>
      ))}
    </dl>
  );
}

function EntryCard({ entry, projectId, onRefresh }: { entry: BibleEntry; projectId: number; onRefresh: () => void }) {
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState<null | "approve" | "reject">(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(decision: "APPROVED" | "REJECTED") {
    if (busy) return;
    setBusy(decision === "APPROVED" ? "approve" : "reject");
    setError(null);
    try {
      await api.submitApproval(projectId, {
        entity_type: entry.entity_type,
        entity_id: entry.id,
        version: entry.version,
        decision,
        comment: comment.trim() || undefined,
      });
      setComment("");
      onRefresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "승인 처리에 실패했습니다.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <Card className="flex flex-col gap-3">
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-display text-lg">{entry.name ?? "세계관"}</h3>
        <div className="flex shrink-0 items-center gap-2">
          <Badge>v{entry.version}</Badge>
          <Badge tone={entry.status === "APPROVED" ? "accent" : entry.status === "REJECTED" ? "ink" : "muted"}>
            {STATUS_LABEL[entry.status] ?? entry.status}
          </Badge>
        </div>
      </div>
      <ContentList data={entry.content} />
      <div className="mt-2 border-t border-line pt-3">
        {error && <Alert kind="error">{error}</Alert>}
        <textarea
          className="mt-2 w-full rounded border border-line bg-white px-3 py-2 text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none"
          placeholder="의견 (선택) — 반려 시 이유를 남겨주세요"
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          rows={2}
        />
        <div className="mt-2 flex gap-2">
          <Button onClick={() => void submit("APPROVED")} disabled={busy !== null}>
            {busy === "approve" ? "승인 중…" : "승인"}
          </Button>
          <Button variant="outline" onClick={() => void submit("REJECTED")} disabled={busy !== null}>
            {busy === "reject" ? "반려 중…" : "반려"}
          </Button>
        </div>
      </div>
    </Card>
  );
}

function CharacterImageSection({ entry, projectId }: { entry: BibleEntry; projectId: number }) {
  const [assets, setAssets] = useState<AssetOut[]>([]);
  const [jobId, setJobId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAssets = useCallback(async () => {
    if (!entry.character_code) return;
    try {
      setAssets(await api.characterAssets(projectId, entry.character_code));
    } catch { /* ignore */ }
  }, [projectId, entry.character_code]);

  useEffect(() => { void loadAssets(); }, [loadAssets]);

  useEffect(() => {
    if (jobId == null) return;
    const t = setInterval(async () => {
      try {
        const job = await api.getJob(projectId, jobId);
        if (job.status === "SUCCEEDED" || job.status === "FAILED") {
          clearInterval(t);
          setJobId(null);
          void loadAssets();
          if (job.status === "FAILED") setError(job.error ?? "이미지 생성에 실패했습니다.");
        }
      } catch { /* ignore */ }
    }, 3000);
    return () => clearInterval(t);
  }, [jobId, projectId, loadAssets]);

  async function generate() {
    if (jobId != null) return;
    setError(null);
    try {
      const res = await api.characterImage(projectId, entry.id);
      setJobId(res.job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "이미지 생성 요청에 실패했습니다.");
      setJobId(null);
    }
  }

  const assetUrl = (a: AssetOut) =>
    a.id ? `${process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000"}/api/assets/${a.id}` : null;

  return (
    <div className="mt-2 flex flex-col gap-2 border-t border-line pt-2">
      <div className="flex items-center gap-2">
        <Button variant="outline" onClick={() => void generate()} disabled={jobId != null}>
          {jobId != null ? "생성 중…" : "이미지 생성"}
        </Button>
        {jobId != null && <Spinner />}
      </div>
      {error && <Alert kind="error">{error}</Alert>}
      {assets.length > 0 && (
        <div className="flex gap-2 overflow-x-auto">
          {assets.map((a) => {
            const url = assetUrl(a);
            if (!url) return null;
            return (
              <img key={a.id} src={url} alt="" className="h-24 w-24 shrink-0 rounded border border-line object-cover" />
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function BibleTab({ projectId }: { projectId: number }) {
  const [characters, setCharacters] = useState<BibleEntry[] | null>(null);
  const [world, setWorld] = useState<BibleEntry | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [approveAllBusy, setApproveAllBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const chars = await api.characters(projectId);
      setCharacters(chars);
      setWorld(await api.world(projectId));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "바이블을 불러오지 못했습니다.");
    }
  }, [projectId]);

  useEffect(() => { void load(); }, [load]);

  async function handleApproveAll() {
    setApproveAllBusy(true);
    setError(null);
    try {
      const res = await api.approveAll(projectId);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "일괄 승인에 실패했습니다.");
    } finally {
      setApproveAllBusy(false);
    }
  }

  if (error) return <Alert kind="error">{error}</Alert>;
  if (characters === null) {
    return (
      <div className="flex justify-center py-12">
        <Spinner />
      </div>
    );
  }

  const hasPending = characters.some((c) => c.status === "DRAFT" || c.status === "REVIEW");

  return (
    <div>
      <div className="mb-4 flex items-center justify-between">
        <SectionTitle>캐릭터</SectionTitle>
        {hasPending && (
          <Button variant="outline" onClick={() => void handleApproveAll()} disabled={approveAllBusy}>
            {approveAllBusy ? "일괄 승인 중…" : "일괄 승인"}
          </Button>
        )}
      </div>
      {characters.length === 0 ? (
        <EmptyState title="아직 캐릭터가 없습니다" desc='“분석” 탭에서 원작을 분석한 뒤 바이블을 생성하세요.' />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {characters.map((c) => (
            <div key={c.id} className="flex flex-col gap-2">
              <EntryCard entry={c} projectId={projectId} onRefresh={() => void load()} />
              {c.entity_type === "character" && <CharacterImageSection entry={c} projectId={projectId} />}
            </div>
          ))}
        </div>
      )}

      <section className="mt-10">
        <SectionTitle>세계관</SectionTitle>
        {world ? (
          <EntryCard entry={world} projectId={projectId} onRefresh={() => void load()} />
        ) : (
          <EmptyState title="아직 세계관 설정이 없습니다" />
        )}
      </section>
    </div>
  );
}