"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, type SourceDocument } from "@/lib/api";
import {
  Alert, Badge, Button, Card, EmptyState, Field, inputCls, SectionTitle, Spinner,
} from "@/components/ui";

export default function DocumentsTab({ projectId }: { projectId: number }) {
  const [docs, setDocs] = useState<SourceDocument[] | null>(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    try {
      setDocs(await api.listDocuments(projectId));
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
                <li key={d.id} className="flex items-center justify-between gap-4 py-3">
                  <div>
                    <p className="text-sm font-medium">{d.filename ?? "텍스트 문서"}</p>
                    <p className="mt-0.5 text-xs text-muted">
                      {new Date(d.created_at).toLocaleDateString("ko-KR")} ·{" "}
                      {d.char_count.toLocaleString()}자
                    </p>
                  </div>
                  <Badge tone={d.filename ? "accent" : undefined}>
                    {d.filename ? "파일" : "텍스트"}
                  </Badge>
                </li>
              ))}
            </ul>
          </Card>
        )}
      </section>
    </div>
  );
}
