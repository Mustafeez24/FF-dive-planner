import { CircleCheck, CircleX } from "lucide-react";
import { formatDate, formatDateTime } from "@/lib/format";
import type { PlanOut } from "@/lib/types";
import { Badge, cx } from "../ui";

export function PlanBanner({ plan }: { plan: PlanOut }) {
  const { validation } = plan;
  const failed = validation.checks.filter((c) => c.level === "mandatory" && !c.passed);
  const pass = validation.mandatory_passed;
  const Icon = pass ? CircleCheck : CircleX;
  return (
    <div
      role={pass ? "status" : "alert"}
      aria-label="SOP validation result"
      className={cx("rounded-xl border p-5", pass ? "border-pass/30 bg-pass-bg" : "border-fail/40 bg-fail-bg")}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <Icon className={cx("mt-0.5 size-6 shrink-0", pass ? "text-pass" : "text-fail")} aria-hidden />
          <div>
            <h2 className={cx("text-lg font-semibold", pass ? "text-pass" : "text-fail")}>
              {pass ? "Mandatory SOP checks: PASS" : "Mandatory SOP checks: FAIL. This plan is not approved."}
            </h2>
            <p className="mt-0.5 text-sm text-ink">
              {pass
                ? `Every mandatory check passed for ${formatDate(plan.dive_date)}.${validation.advisory_warnings ? ` ${validation.advisory_warnings} advisory warning(s) to review.` : ""}`
                : `${failed.length} mandatory check(s) failed for ${formatDate(plan.dive_date)}. Do not use this plan for operations until the problems below are resolved.`}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {plan.source === "sample" && <Badge tone="warn">Sample data, not real bookings</Badge>}
          <Badge tone="neutral">Generated {formatDateTime(plan.created_at)}</Badge>
        </div>
      </div>
      {!pass && (
        <ul className="mt-4 space-y-2" data-testid="failed-checks">
          {failed.map((c) => (
            <li key={c.rule} className="rounded-lg bg-white/70 px-4 py-2.5 text-sm">
              <p className="font-semibold text-fail">{c.rule} <span className="font-normal text-ink-soft">({c.sop})</span></p>
              <ul className="mt-1 list-disc pl-5 text-ink">
                {c.problems.map((p, i) => <li key={`${i}-${p}`}>{p}</li>)}
              </ul>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
