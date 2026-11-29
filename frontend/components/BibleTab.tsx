"use client";

import { useCallback, useEffect, useState } from "react";
import { api, STATUS_LABEL, type BibleEntry } from "@/lib/api";
import { Alert, Badge, Button, Card, EmptyState, SectionTitle, Spinner } from "@/components/ui";

function ContentList({ data }: { data: Record<string, unknown> }) {
  const entries = Object.entries(data);
  if (entries.length === 0) return <p className="text-sm text-muted">내용이 없습니다.</p>;
  return (
    <dl className="space-y-2">
      {entries.map(([key, value]) => (
        <div key={key}>
          <dt className="text-xs font-medium text-muted">{key}</dt>
          <dd className="mt-0.5 text-sm leading-relaxed">
            {typeof value === "object" && value !== null ? (
              <span className="break-all font-mono text-xs">{JSON.stringify(value)}</span>
            ) : Array.isArray(value) ? (
              value.join(", ")
            ) : (
              String(value)
            )}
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

export default function BibleTab({ projectId }: { projectId: number }) {
  const [characters, setCharacters] = useState<BibleEntry[] | null>(null);
  const [world, setWorld] = useState<BibleEntry | null>(null);
  const [error, setError] = useState<string | null>(null);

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

  if (error) return <Alert kind="error">{error}</Alert>;
  if (characters === null) {
    return (
      <div className="flex justify-center py-12">
        <Spinner />
      </div>
    );
  }

  return (
    <div>
      <section>
        <SectionTitle>캐릭터</SectionTitle>
        {characters.length === 0 ? (
          <EmptyState title="아직 캐릭터가 없습니다" desc='“분석” 탭에서 원작을 분석한 뒤 바이블을 생성하세요.' />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {characters.map((c) => (
              <EntryCard key={c.id} entry={c} projectId={projectId} onRefresh={() => void load()} />
            ))}
          </div>
        )}
      </section>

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