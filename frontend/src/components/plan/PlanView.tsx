import { UserX } from "lucide-react";
import type { PlanOut } from "@/lib/types";
import { Alert, Card, CardHeader, ProblemList } from "../ui";
import { BatchCard } from "./BatchCard";
import { PlanBanner } from "./PlanBanner";
import { SummaryStats } from "./SummaryStats";
import { ValidationPanel } from "./ValidationPanel";

export function PlanView({ plan }: { plan: PlanOut }) {
  const roles = new Map(plan.staff.map((s) => [s.name, s.role]));
  const roleOf = (name: string) => roles.get(name);
  return (
    <div className="flex flex-col gap-6" data-testid="plan-view">
      <PlanBanner plan={plan} />
      <SummaryStats plan={plan} />

      {plan.booking_problems.length > 0 && (
        <Alert tone="warning" title="Some booking rows were skipped">
          <ProblemList problems={plan.booking_problems} />
        </Alert>
      )}

      {plan.unscheduled.length > 0 && (
        <Card className="border-fail/40">
          <CardHeader
            title={<span className="inline-flex items-center gap-2 text-fail"><UserX className="size-4" aria-hidden />Unscheduled guests</span>}
            description="These guests could not be placed without breaking a mandatory rule."
          />
          <ul className="divide-y divide-line" data-testid="unscheduled">
            {plan.unscheduled.map((u) => (
              <li key={u.group_id} className="px-5 py-3 text-sm">
                <p className="font-medium text-navy-900">{u.guests.join(", ")} <span className="font-normal text-ink-soft">· {u.activity_label}</span></p>
                <p className="mt-0.5 text-fail">{u.reason}</p>
              </li>
            ))}
          </ul>
        </Card>
      )}

      <section aria-label="Batches">
        <h2 className="mb-3 text-base font-semibold text-navy-900">Batches</h2>
        <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-4">
          {plan.batches.map((b) => <BatchCard key={b.number} batch={b} roleOf={roleOf} />)}
        </div>
      </section>

      <ValidationPanel plan={plan} />
    </div>
  );
}
