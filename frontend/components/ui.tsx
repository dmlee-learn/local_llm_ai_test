import { ReactNode } from "react";

// 공용 UI 프리미티브. 스크립트 페이지 콘셉트에 맞춘 절제된 스타일.

export function Button({
  variant = "primary",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "outline" | "ghost";
}) {
  const base =
    "inline-flex items-center justify-center gap-1.5 rounded px-3.5 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-accent";
  const styles = {
    primary: "bg-accent text-white hover:bg-accent-deep",
    outline: "border border-line bg-card text-ink hover:border-muted",
    ghost: "text-soft hover:text-ink",
  }[variant];
  return <button className={`${base} ${styles} ${className}`} {...props} />;
}

export function Card({
  className = "",
  children,
}: {
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className={`rounded border border-line bg-card ${className}`}>
      {children}
    </div>
  );
}

export function Badge({
  tone = "muted",
  title,
  children,
}: {
  tone?: "ink" | "dashed" | "accent" | "muted";
  title?: string;
  children: ReactNode;
}) {
  const styles = {
    ink: "border-ink/50 bg-transparent text-ink",
    dashed: "border-dashed border-muted bg-transparent text-soft",
    accent: "border-accent/40 bg-accent/5 text-accent-deep",
    muted: "border-line bg-wash text-soft",
  }[tone];
  return (
    <span
      title={title}
      className={`inline-flex items-center rounded-sm border px-1.5 py-0.5 text-[11px] leading-none ${styles}`}
    >
      {children}
    </span>
  );
}

export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium text-ink">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
    </label>
  );
}

export const inputCls =
  "w-full rounded border border-line bg-white px-3 py-2 text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none";

export function Spinner({ label }: { label?: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm text-soft">
      <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
        <circle
          cx="12"
          cy="12"
          r="10"
          stroke="currentColor"
          strokeOpacity="0.25"
          strokeWidth="3"
        />
        <path
          d="M22 12a10 10 0 0 0-10-10"
          stroke="currentColor"
          strokeWidth="3"
          strokeLinecap="round"
        />
      </svg>
      {label}
    </span>
  );
}

export function Alert({
  kind = "error",
  children,
}: {
  kind?: "error" | "success";
  children: ReactNode;
}) {
  const cls =
    kind === "error"
      ? "border-accent/40 bg-accent/5 text-accent-deep"
      : "border-ink/25 bg-wash text-ink";
  return (
    <div className={`rounded border px-3 py-2.5 text-sm ${cls}`}>{children}</div>
  );
}

export function EmptyState({
  title,
  desc,
  action,
}: {
  title: string;
  desc?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-2 rounded border border-dashed border-line px-6 py-14 text-center">
      <p className="font-display text-lg text-ink">{title}</p>
      {desc && <p className="max-w-md text-sm text-muted">{desc}</p>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function SectionTitle({
  children,
  sub,
}: {
  children: ReactNode;
  sub?: string;
}) {
  return (
    <header className="mb-4">
      <h2 className="font-display text-xl font-semibold text-ink">{children}</h2>
      {sub && <p className="mt-1 text-sm text-muted">{sub}</p>}
    </header>
  );
}
