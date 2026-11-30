import { CircleCheck, CircleX, TriangleAlert } from "lucide-react";
import type { PlanOut, ValidationCheck } from "@/lib/types";
import { Badge, Card, CardHeader } from "../ui";

function CheckRow({ check }: { check: ValidationCheck }) {
  const mandatory = check.level === "mandatory";
  const Icon = check.passed ? CircleCheck : mandatory ? CircleX : TriangleAlert;
  const color = check.passed ? "text-pass" : mandatory ? "text-fail" : "text-warn";
  const result = check.passed ? "PASS" : mandatory ? "FAIL" : "WARN";
  return (
    <li className="px-5 py-3" data-testid="validation-check">
      <div className="flex flex-wrap items-start gap-3">
        <Icon className={`mt-0.5 size-4 shrink-0 ${color}`} aria-hidden />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-ink">{check.rule}</p>
          <p className="text-xs text-ink-soft">{check.sop}</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone={mandatory ? "navy" : "neutral"}>{mandatory ? "Mandatory" : "Advisory"}</Badge>
          <Badge tone={check.passed ? "pass" : mandatory ? "fail" : "warn"}>{result}</Badge>
        </div>
      </div>
      {check.problems.length > 0 && (
        <ul className={`mt-2 list-disc pl-12 text-sm ${color}`}>
          {check.problems.map((p, i) => <li key={`${i}-${p}`}>{p}</li>)}
        </ul>
      )}
    </li>
  );
}

export function ValidationPanel({ plan }: { plan: PlanOut }) {
  const { validation } = plan;
  return (
    <Card>
      <CardHeader
        title="SOP validation"
        description={`${validation.checks.length} checks. A plan passes only when every mandatory check passes.`}
        actions={
          <Badge tone={validation.mandatory_passed ? "pass" : "fail"}>
            {validation.mandatory_passed ? "Mandatory: PASS" : `Mandatory: FAIL (${validation.mandatory_failed})`}
          </Badge>
        }
      />
      <ul className="divide-y divide-line">
        {validation.checks.map((c) => <CheckRow key={c.rule} check={c} />)}
      </ul>
    </Card>
  );
}
