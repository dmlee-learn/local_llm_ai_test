"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, type Project } from "@/lib/api";
import {
  Alert, Button, Card, EmptyState, Field, inputCls, SectionTitle, Spinner,
} from "@/components/ui";

export default function Home() {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setProjects(await api.projects());
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "프로젝트 목록을 불러오지 못했습니다.");
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function createProject() {
    if (!title.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      await api.createProject(title.trim(), description.trim() || undefined);
      setTitle("");
      setDescription("");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "프로젝트 생성에 실패했습니다.");
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    if (!window.confirm("이 프로젝트와 관련 데이터를 모두 삭제할까요?")) return;
    try {
      await api.deleteProject(id);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "프로젝트 삭제에 실패했습니다.");
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-6 py-10">
      <header>
        <Link href="/settings" className="text-xs text-muted hover:text-accent-deep">LLM 설정</Link>
        <div className="mt-4 h-1 w-12 bg-accent" />
        <h1 className="mt-4 font-display text-3xl tracking-tight">AI 드라마 제작 에이전트</h1>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-soft">
          소설·줄거리를 업로드하면 작품 분석, 캐릭터 바이블, 세계관 설정, 시나리오·콘티 분해까지
          단계별로 만들어 드립니다. 각 단계의 결과는 승인 후 다음 단계로 이어집니다.
        </p>
      </header>

      <section className="mt-8">
        <Card>
          <SectionTitle>새 프로젝트</SectionTitle>
          <div className="grid gap-4 sm:grid-cols-[1fr_2fr_auto] sm:items-end">
            <Field label="작품 제목">
              <input
                className={inputCls}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="예: 밤의 서점"
              />
            </Field>
            <Field label="설명 (선택)">
              <input
                className={inputCls}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="작품에 대한 간단한 설명"
              />
            </Field>
            <Button onClick={() => void createProject()} disabled={busy || !title.trim()}>
              {busy ? "생성 중…" : "프로젝트 생성"}
            </Button>
          </div>
        </Card>
      </section>

      {error && (
        <div className="mt-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}

      <section className="mt-10">
        <SectionTitle>프로젝트</SectionTitle>
        {projects === null ? (
          <div className="flex justify-center py-12"><Spinner /></div>
        ) : projects.length === 0 ? (
          <EmptyState title="아직 프로젝트가 없습니다" desc="위에서 첫 프로젝트를 만들어 보세요." />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {projects.map((p) => (
              <Card key={p.id} className="relative transition-shadow hover:shadow-md">
                <Link href={`/projects/${p.id}`} className="block">
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="font-display text-lg leading-snug">{p.title}</h2>
                    {p.pending_reviews > 0 && (
                      <span className="shrink-0 rounded-sm border border-accent/40 bg-accent/5 px-1.5 py-0.5 text-[11px] leading-none text-accent-deep">
                        승인 대기 {p.pending_reviews}
                      </span>
                    )}
                  </div>
                  {p.description && (
                    <p className="mt-2 line-clamp-2 text-sm text-soft">{p.description}</p>
                  )}
                  <p className="mt-3 text-xs text-muted">
                    생성일 {new Date(p.created_at).toLocaleDateString("ko-KR")}
                  </p>
                </Link>
                <button
                  onClick={() => void remove(p.id)}
                  className="absolute right-3 bottom-3 rounded px-2 py-1 text-xs text-muted transition-colors hover:bg-wash hover:text-danger"
                  title="프로젝트 삭제"
                >
                  삭제
                </button>
              </Card>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
