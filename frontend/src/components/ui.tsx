import { CircleAlert, CircleCheck, Info, Loader2, TriangleAlert } from "lucide-react";
import type { ButtonHTMLAttributes, ComponentType, ReactNode } from "react";

export function cx(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-start justify-between gap-4 print:hidden">
      <div className="min-w-0">
        <h1 className="text-2xl font-semibold tracking-tight text-navy-900">{title}</h1>
        {description && <p className="mt-1 max-w-3xl text-sm text-ink-soft">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return <section className={cx("rounded-xl border border-line bg-white shadow-sm", className)}>{children}</section>;
}

export function CardHeader({ title, description, actions }: { title: ReactNode; description?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-5 py-4">
      <div className="min-w-0">
        <h2 className="text-base font-semibold text-navy-900">{title}</h2>
        {description && <p className="mt-0.5 text-sm text-ink-soft">{description}</p>}
      </div>
      {actions}
    </div>
  );
}

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

const BUTTON_STYLES: Record<ButtonVariant, string> = {
  primary: "bg-ocean-700 text-white hover:bg-navy-800 disabled:hover:bg-ocean-700",
  secondary: "border border-line bg-white text-navy-900 hover:bg-ocean-50",
  ghost: "text-ocean-700 hover:bg-ocean-50",
  danger: "border border-fail/30 bg-white text-fail hover:bg-fail-bg",
};

export function Button({
  variant = "primary", loading = false, icon: Icon, children, className, disabled, type = "button", ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  loading?: boolean;
  icon?: ComponentType<{ className?: string }>;
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={cx(
        "inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors",
        "disabled:cursor-not-allowed disabled:opacity-50", BUTTON_STYLES[variant], className,
      )}
      {...rest}
    >
      {loading ? <Loader2 className="size-4 animate-spin" aria-hidden /> : Icon && <Icon className="size-4" aria-hidden />}
      {children}
    </button>
  );
}

export type Tone = "neutral" | "ocean" | "reef" | "navy" | "outline" | "pass" | "fail" | "warn";

const BADGE_STYLES: Record<Tone, string> = {
  neutral: "bg-slate-100 text-slate-700",
  ocean: "bg-ocean-100 text-ocean-700",
  reef: "bg-reef-100 text-reef-700",
  navy: "bg-navy-800 text-white",
  outline: "border border-ocean-700 text-ocean-700",
  pass: "bg-pass-bg text-pass",
  fail: "bg-fail-bg text-fail",
  warn: "bg-warn-bg text-warn",
};

export function Badge({ tone = "neutral", children, className }: { tone?: Tone; children: ReactNode; className?: string }) {
  return (
    <span className={cx("inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium", BADGE_STYLES[tone], className)}>
      {children}
    </span>
  );
}

type AlertTone = "error" | "success" | "warning" | "info";

const ALERT_STYLES: Record<AlertTone, { box: string; icon: ComponentType<{ className?: string }> }> = {
  error: { box: "border-fail/30 bg-fail-bg text-fail", icon: CircleAlert },
  success: { box: "border-pass/30 bg-pass-bg text-pass", icon: CircleCheck },
  warning: { box: "border-warn/30 bg-warn-bg text-warn", icon: TriangleAlert },
  info: { box: "border-ocean-300 bg-ocean-50 text-ocean-700", icon: Info },
};

export function Alert({ tone = "info", title, children, action }: { tone?: AlertTone; title?: string; children?: ReactNode; action?: ReactNode }) {
  const { box, icon: Icon } = ALERT_STYLES[tone];
  return (
    <div role={tone === "error" || tone === "warning" ? "alert" : "status"} className={cx("flex gap-3 rounded-lg border px-4 py-3 text-sm", box)}>
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={cx(title && "mt-1", "[&_ul]:list-disc [&_ul]:pl-5")}>{children}</div>}
      </div>
      {action}
    </div>
  );
}

export function ProblemList({ problems }: { problems: string[] }) {
  if (problems.length === 0) return null;
  return (
    <ul>
      {problems.map((p, i) => <li key={`${i}-${p}`}>{p}</li>)}
    </ul>
  );
}

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center justify-center gap-2 py-12 text-sm text-ink-soft">
      <Loader2 className="size-5 animate-spin text-ocean-600" aria-hidden />
      <span>{label}…</span>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, children, action }: {
  icon: ComponentType<{ className?: string }>; title: string; children?: ReactNode; action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-3 px-6 py-12 text-center">
      <span className="flex size-12 items-center justify-center rounded-full bg-ocean-50 text-ocean-700">
        <Icon className="size-6" aria-hidden />
      </span>
      <h3 className="text-base font-semibold text-navy-900">{title}</h3>
      {children && <p className="max-w-md text-sm text-ink-soft">{children}</p>}
      {action && <div className="mt-1 flex flex-wrap justify-center gap-2">{action}</div>}
    </div>
  );
}

export function StatCard({ label, value, hint, tone = "neutral" }: {
  label: string; value: ReactNode; hint?: ReactNode; tone?: "neutral" | "pass" | "fail" | "warn";
}) {
  const accent = { neutral: "text-navy-900", pass: "text-pass", fail: "text-fail", warn: "text-warn" }[tone];
  return (
    <div className="rounded-xl border border-line bg-white p-4 shadow-sm" data-testid="stat-card">
      <p className="text-xs font-medium uppercase tracking-wide text-ink-soft">{label}</p>
      <p className={cx("mt-1 text-2xl font-semibold", accent)}>{value}</p>
      {hint && <p className="mt-0.5 text-xs text-ink-soft">{hint}</p>}
    </div>
  );
}

export function TableWrap({ children }: { children: ReactNode }) {
  return <div className="overflow-x-auto">{children}</div>;
}

export const TH = "whitespace-nowrap px-4 py-2.5 text-left text-xs font-semibold uppercase tracking-wide text-ink-soft";
export const TD = "px-4 py-3 align-top text-sm";
