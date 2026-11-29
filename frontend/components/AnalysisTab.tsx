"use client";

import { useState } from "react";
import { api, type AnalysisResult } from "@/lib/api";

type AnalysisChar = { name: string; role?: string | null };
type AnalysisEp = { title: string; summary?: string | null };
type LooseResult = Partial<AnalysisResult> & { logline?: string; characters?: AnalysisChar[]; episodes?: AnalysisEp[] };
import {
  Alert, Badge, Button, Card, EmptyState, Field, inputCls, SectionTitle, Spinner,
} from "@/components/ui";

export default function AnalysisTab({ projectId }: { projectId: number }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState<LooseResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [building, setBuilding] = useState(false);
  const [built, setBuilt] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function analyze() {
    if (busy) return;
    setBusy(true);
    setBuilt(false);
    setError(null);
    try {
      setResult(await api.analyzeSource(projectId, text.trim() || undefined));
    } catch (e) {
      setError(e instanceof Error ? e.message : "분석에 실패했습니다.");
    } finally {
      setBusy(false);
    }
  }

  async function build() {
    if (!result || building) return;
    setBuilding(true);
    setError(null);
    try {
      await api.buildBible(projectId, result);
      setBuilt(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "바이블 생성에 실패했습니다.");
    } finally {
      setBuilding(false);
    }
  }

  return (
    <div>
      <Card>
        <SectionTitle>원작 분석</SectionTitle>
        <Field label="직접 입력할 텍스트 (선택)">
          <textarea
            className={`${inputCls} min-h-28`}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="비워두면 등록된 원작 문서를 분석에 사용합니다."
          />
        </Field>
        <div className="mt-4 flex items-center gap-3">
          <Button onClick={() => void analyze()} disabled={busy}>
            {busy ? "분석 중… (수 분 소요)" : "분석 실행"}
          </Button>
          {busy && <Spinner />}
        </div>
      </Card>

      {error && (
        <div className="mt-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}
      {built && (
        <div className="mt-4">
          <Alert kind="success">
            바이블이 생성되었습니다. “바이블” 탭에서 캐릭터와 세계관 설정을 확인하세요.
          </Alert>
        </div>
      )}

      {result && (
        <section className="mt-8">
          <SectionTitle>분석 결과</SectionTitle>
          <Card>
            <dl className="grid gap-4 sm:grid-cols-2">
              <div>
                <dt className="text-xs font-medium text-muted">로그라인</dt>
                <dd className="mt-1 text-sm leading-relaxed">{result.logline}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium text-muted">주제</dt>
                <dd className="mt-1 flex flex-wrap items-center gap-2">
                  {(result.themes ?? []).length === 0 ? (
                    <span className="text-sm text-muted">추출된 주제가 없습니다.</span>
                  ) : (
                    (result.themes ?? []).map((t) => (
                      <Badge key={t}>{t}</Badge>
                    ))
                  )}
                </dd>
              </div>
            </dl>

            <h3 className="mt-6 text-sm font-semibold">등장 인물</h3>
            {(result.characters ?? []).length === 0 ? (
              <p className="mt-2 text-sm text-muted">인물이 추출되지 않았습니다.</p>
            ) : (
              <ul className="mt-2 divide-y divide-line">
                {(result.characters ?? []).map((c) => (
                  <li key={c.name} className="flex items-baseline gap-3 py-2 text-sm">
                    <span className="font-medium">{c.name}</span>
                    <span className="text-muted">{c.role}</span>
                  </li>
                ))}
              </ul>
            )}

            <h3 className="mt-6 text-sm font-semibold">에피소드 구성</h3>
            {(result.episodes ?? []).length === 0 ? (
              <p className="mt-2 text-sm text-muted">에피소드가 추출되지 않았습니다.</p>
            ) : (
              <ol className="mt-2 space-y-3">
                {(result.episodes ?? []).map((ep, i) => (
                  <li key={i} className="rounded-lg border border-line bg-wash/50 p-3">
                    <p className="text-sm font-medium">{ep.title}</p>
                    <p className="mt-1 text-sm leading-relaxed text-soft">{ep.summary}</p>
                  </li>
                ))}
              </ol>
            )}

            <div className="mt-6 flex items-center gap-3 border-t border-line pt-4">
              <Button onClick={() => void build()} disabled={building}>
                {building ? "생성 중…" : "분석 결과를 바이블로 저장"}
              </Button>
              <span className="text-xs text-muted">
                캐릭터·세계관 설정이 버전 관리되어 저장됩니다.
              </span>
            </div>
          </Card>
        </section>
      )}

      {!result && !busy && (
        <EmptyState title="아직 분석 결과가 없습니다" desc='원작을 등록한 뒤 “분석 실행”을 눌러보세요.' />
      )}
    </div>
  );
}
