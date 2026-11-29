"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, type Project } from "@/lib/api";
import { Alert, Spinner } from "@/components/ui";
import DocumentsTab from "@/components/DocumentsTab";
import AnalysisTab from "@/components/AnalysisTab";
import BibleTab from "@/components/BibleTab";
import ScriptTab from "@/components/ScriptTab";
import ApprovalsTab from "@/components/ApprovalsTab";
import ProductionTab from "@/components/ProductionTab";

const TABS = [
  { key: "documents", label: "원작 문서" },
  { key: "analysis", label: "분석" },
  { key: "bible", label: "바이블" },
  { key: "script", label: "시나리오·콘티" },
  { key: "production", label: "이미지·영상 제작" },
  { key: "approvals", label: "검수·승인" },
] as const;

type TabKey = (typeof TABS)[number]["key"];

export default function ProjectPage() {
  const params = useParams<{ id: string }>();
  const projectId = Number(params?.id);
  const [project, setProject] = useState<Project | null>(null);
  const [tab, setTab] = useState<TabKey>("documents");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!Number.isFinite(projectId)) return;
    api.getProject(projectId)
      .then(setProject)
      .catch((e) => setError(e instanceof Error ? e.message : "프로젝트를 불러오지 못했습니다."));
  }, [projectId]);

  if (error) {
    return (
      <div className="mx-auto max-w-5xl px-6 py-10">
        <Alert kind="error">{error}</Alert>
      </div>
    );
  }
  if (!project) {
    return (
      <div className="flex justify-center py-24">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-6 py-10">
      <Link href="/" className="text-sm text-muted transition-colors hover:text-accent">
        ← 프로젝트 목록
      </Link>
      <h1 className="mt-3 font-display text-3xl tracking-tight">{project.title}</h1>
      {project.description && (
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-soft">{project.description}</p>
      )}

      <nav className="mt-8 flex gap-1 overflow-x-auto border-b border-line">
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`whitespace-nowrap px-4 py-2 text-sm transition-colors ${
              tab === t.key
                ? "border-b-2 border-accent font-medium text-ink"
                : "text-muted hover:text-ink"
            }`}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <div className="mt-6">
        {tab === "documents" && <DocumentsTab projectId={projectId} />}
        {tab === "analysis" && <AnalysisTab projectId={projectId} />}
        {tab === "bible" && <BibleTab projectId={projectId} />}
        {tab === "script" && <ScriptTab projectId={projectId} />}
        {tab === "production" && <ProductionTab projectId={projectId} />}
        {tab === "approvals" && <ApprovalsTab projectId={projectId} />}
      </div>
    </div>
  );
}
