export interface RailStage {
  key: string;
  label: string;
  state: "done" | "active" | "pending";
  detail?: string;
}

/** 파이프라인 진행 상태 레일 (원작 → 분석·바이블 → 시나리오 …) */
export function PipelineRail({ stages }: { stages: RailStage[] }) {
  return (
    <div className="rail">
      {stages.map((stage, i) => (
        <div key={stage.key} className="rail-item">
          <div className={`rail-stage rail-${stage.state}`}>
            <span className="rail-dot" />
            <span className="rail-label">{stage.label}</span>
            {stage.detail && <span className="rail-detail">{stage.detail}</span>}
          </div>
          {i < stages.length - 1 && (
            <span className={`rail-line ${stage.state === "done" ? "rail-line-done" : ""}`} />
          )}
        </div>
      ))}
    </div>
  );
}
