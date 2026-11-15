"use client";

import { useCallback, useEffect, useState } from "react";
import { api, type EpisodeOut } from "@/lib/api";
import {
  Alert, Badge, Button, Card, EmptyState, Field, inputCls, SectionTitle, Spinner,
} from "@/components/ui";

function EpisodeCard({ ep }: { ep: EpisodeOut }) {
  return (
    <Card>
      <div className="flex items-baseline gap-3">
        <Badge tone="accent">EP{ep.number}</Badge>
        <h3 className="font-display text-lg">{ep.title ?? `에피소드 ${ep.number}`}</h3>
      </div>
      {ep.summary && (
        <p className="mt-2 text-sm leading-relaxed text-soft">{ep.summary}</p>
      )}

      {ep.scenes.length === 0 ? (
        <p className="mt-4 text-sm text-muted">장면이 없습니다.</p>
      ) : (
        <ol className="mt-4 space-y-3">
          {ep.scenes.map((s) => (
            <li key={s.id} className="rounded-lg border border-line bg-wash/50 p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-sm font-medium">
                  S{s.number}. {s.title ?? "제목 없음"}
                </span>
                {s.location && <Badge>{s.location}</Badge>}
                {s.time_of_day && <Badge>{s.time_of_day}</Badge>}
              </div>
              {s.summary && (
                <p className="mt-2 text-sm leading-relaxed text-soft">{s.summary}</p>
              )}
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}

export default function ScriptTab({ projectId }: { projectId: number }) {
  const [synopsis, setSynopsis] = useState("");
  const [episodes, setEpisodes] = useState<EpisodeOut[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setEpisodes(await api.listScripts(projectId));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "시나리오를 불러오지 못했습니다.");
    }
  }, [projectId]);

  useEffect(() => { void load(); }, [load]);

  async function breakdown() {
    if (!synopsis.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      const data = await api.breakdownScript(projectId, synopsis.trim());
      setEpisodes(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "시나리오 분해에 실패했습니다.");
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!synopsis.trim() || saving) return;
    setSaving(true);
    setError(null);
    try {
      const saved = await api.saveScript(projectId, synopsis.trim());
      setEpisodes(saved);
    } catch (e) {
      setError(e instanceof Error ? e.message : "시나리오 저장에 실패했습니다.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <Card>
        <SectionTitle>줄거리 분해</SectionTitle>
        <Field label="줄거리">
          <textarea
            className={`${inputCls} min-h-32`}
            value={synopsis}
            onChange={(e) => setSynopsis(e.target.value)}
            placeholder="에피소드로 나누기 위한 줄거리를 입력하세요. (바이블의 캐릭터가 먼저 필요해요)"
          />
        </Field>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Button onClick={() => void breakdown()} disabled={busy || !synopsis.trim()}>
            {busy ? "분해 중… (수 분 소요)" : "분해 실행"}
          </Button>
          <Button variant="ghost" onClick={() => void save()} disabled={saving || busy || !synopsis.trim()}>
            {saving ? "저장 중…" : "분해 후 저장"}
          </Button>
        </div>
      </Card>

      {error && (
        <div className="mt-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}

      <section className="mt-8">
        <SectionTitle>에피소드 · 장면</SectionTitle>
        {episodes === null ? (
          <div className="flex justify-center py-12"><Spinner /></div>
        ) : episodes.length === 0 ? (
          <EmptyState title="아직 분해된 시나리오가 없습니다" />
        ) : (
          <div className="space-y-4">
            {episodes.map((ep) => (
              <EpisodeCard key={ep.id} ep={ep} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
