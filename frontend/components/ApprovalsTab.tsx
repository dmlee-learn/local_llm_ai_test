"use client";

import { useCallback, useEffect, useState } from "react";
import { api, STATUS_LABEL, type ApprovalOut } from "@/lib/api";
import { Alert, Badge, Card, EmptyState, SectionTitle, Spinner } from "@/components/ui";

const DECISION_LABEL: Record<string, string> = {
  APPROVED: "승인",
  REJECTED: "반려",
  REVISION: "수정 요청",
};

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleString("ko-KR", { hour12: false });
  } catch {
    return iso;
  }
}

export default function ApprovalsTab({ projectId }: { projectId: number }) {
  const [items, setItems] = useState<ApprovalOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setItems(await api.approvals(projectId));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "승인 이력을 불러오지 못했습니다.");
    }
  }, [projectId]);

  useEffect(() => { void load(); }, [load]);

  if (error) return <Alert kind="error">{error}</Alert>;
  if (items === null) {
    return (
      <div className="flex justify-center py-12">
        <Spinner />
      </div>
    );
  }

  return (
    <div>
      <SectionTitle sub="바이블 탭에서 캐릭터/세계관 항목을 직접 승인 또는 반려할 수 있습니다. 여기서는 전체 이력을 확인할 수 있습니다.">
        승인 이력
      </SectionTitle>
      {items.length === 0 ? (
        <EmptyState title="아직 승인 기록이 없습니다" desc='"바이블" 탭에서 항목을 승인하거나 반려하면 여기에 기록됩니다.' />
      ) : (
        <div className="space-y-2">
          {items.map((a) => (
            <Card key={a.id} className="flex flex-col gap-2 px-4 py-3">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone={a.decision === "APPROVED" ? "accent" : a.decision === "REJECTED" ? "ink" : "muted"}>
                  {DECISION_LABEL[a.decision] ?? a.decision}
                </Badge>
                <span className="text-sm font-medium">
                  {a.entity_type === "character" ? "캐릭터" : a.entity_type === "world_setting" ? "세계관" : a.entity_type}
                </span>
                {a.version != null && <Badge tone="dashed">v{a.version}</Badge>}
                <span className="ml-auto text-xs text-muted">{formatTime(a.created_at)}</span>
              </div>
              {a.comment && <p className="text-sm leading-relaxed text-soft">{a.comment}</p>}
              <p className="text-xs text-muted">승인자: {a.approved_by}</p>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}