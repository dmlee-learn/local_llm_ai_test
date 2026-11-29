const STAMP_MAP: Record<string, { label: string; cls: string }> = {
  APPROVED: { label: "승인", cls: "stamp-approved" },
  REJECTED: { label: "반려", cls: "stamp-rejected" },
  REVISION: { label: "수정요청", cls: "stamp-review" },
  REVIEW: { label: "검토중", cls: "stamp-review" },
  GENERATING: { label: "생성중", cls: "stamp-generating" },
  DRAFT: { label: "초안", cls: "stamp-draft" },
};

export function Stamp({ status, animate = false }: { status: string; animate?: boolean }) {
  const entry = STAMP_MAP[status] ?? { label: status, cls: "stamp-draft" };
  return (
    <span className={`stamp ${entry.cls} ${animate ? "stamp-in" : ""}`}>
      {entry.label}
    </span>
  );
}
