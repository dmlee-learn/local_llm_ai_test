"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, type DocumentContentOut, type DocumentOut } from "@/lib/api";
import {
  Alert, Badge, Button, Card, EmptyState, Field, inputCls, SectionTitle, Spinner,
} from "@/components/ui";

export default function DocumentsTab({
  projectId,
  onUseAsSynopsis,
}: {
  projectId: number;
  onUseAsSynopsis?: (text: string) => void;
}) {
  const [docs, setDocs] = useState<DocumentOut[] | null>(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [viewDoc, setViewDoc] = useState<DocumentContentOut | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    try {
      setDocs(await api.documents(projectId));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "문서 목록을 불러오지 못했습니다.");
    }
  }, [projectId]);

  useEffect(() => { void load(); }, [load]);

  async function addText() {
    if (!text.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      await api.addTextDocument(projectId, text.trim());
      setText("");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "문서 추가에 실패했습니다.");
    } finally {
      setBusy(false);
    }
  }

  async function upload(file: File) {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await api.uploadDocument(projectId, file);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "파일 업로드에 실패했습니다.");
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function openDoc(id: number) {
    try {
      setViewDoc(await api.getDocument(projectId, id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "문서 내용을 불러오지 못했습니다.");
    }
  }

  async function sendToScript(id: number) {
    try {
      const doc = await api.getDocument(projectId, id);
      if (doc.content_text && onUseAsSynopsis) onUseAsSynopsis(doc.content_text);
    } catch (e) {
      setError(e instanceof Error ? e.message : "문서 내용을 불러오지 못했습니다.");
    }
  }

  return (
    <div>
      <Card>
        <SectionTitle>원작 등록</SectionTitle>
        <Field label="텍스트로 추가">
          <textarea
            className={`${inputCls} min-h-28`}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="소설 본문이나 줄거리를 붙여넣으세요."
          />
        </Field>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Button onClick={() => void addText()} disabled={busy || !text.trim()}>
            {busy ? "처리 중…" : "텍스트 추가"}
          </Button>
          <input
            ref={fileRef}
            type="file"
            accept=".txt,.md,.markdown,.docx,.pdf"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void upload(f);
            }}
          />
          <Button variant="ghost" onClick={() => fileRef.current?.click()} disabled={busy}>
            파일 업로드 (.txt / .md / .docx / .pdf)
          </Button>
        </div>
      </Card>

      {error && (
        <div className="mt-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}

      <section className="mt-8">
        <SectionTitle>등록된 문서</SectionTitle>
        {docs === null ? (
          <div className="flex justify-center py-12"><Spinner /></div>
        ) : docs.length === 0 ? (
          <EmptyState title="아직 등록된 원작이 없습니다" />
        ) : (
          <Card>
            <ul className="divide-y divide-line">
              {docs.map((d) => (
                <li key={d.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <button
                    onClick={() => void openDoc(d.id)}
                    className="flex-1 min-w-0 text-left"
                    title="내용 보기"
                  >
                    <p className="truncate text-sm font-medium hover:underline">{d.filename ?? "텍스트 문서"}</p>
                    <p className="mt-0.5 text-xs text-muted">
                      {new Date(d.created_at).toLocaleDateString("ko-KR")} ·{" "}
                      {d.char_count.toLocaleString()}자
                    </p>
                  </button>
                  <div className="flex shrink-0 items-center gap-2">
                    <Badge tone={d.filename ? "accent" : undefined}>
                      {d.filename ? "파일" : "텍스트"}
                    </Badge>
                    <Button variant="ghost" onClick={() => void openDoc(d.id)} className="px-2 py-1 text-xs">
                      보기
                    </Button>
                    {onUseAsSynopsis && (
                      <Button variant="outline" onClick={() => void sendToScript(d.id)} className="px-2 py-1 text-xs">
                        시나리오로
                      </Button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </Card>
        )}
      </section>

      {viewDoc && (
        <section className="mt-8">
          <div className="mb-3 flex items-center justify-between">
            <SectionTitle>문서 내용</SectionTitle>
            <Button variant="ghost" onClick={() => setViewDoc(null)}>닫기</Button>
          </div>
          <Card>
            <p className="mb-2 text-xs text-muted">
              {viewDoc.filename ?? "텍스트 문서"} · {viewDoc.char_count.toLocaleString()}자
            </p>
            <pre className="max-h-96 overflow-auto whitespace-pre-wrap rounded-lg bg-wash p-4 text-sm leading-relaxed">
              {viewDoc.content_text || "(내용이 없습니다)"}
            </pre>
          </Card>
        </section>
      )}
    </div>
  );
}
