import { plural } from "@/lib/format";
import type { PlanOut } from "@/lib/types";
import { Badge, StatCard } from "../ui";

export function SummaryStats({ plan, showDate = false }: { plan: PlanOut; showDate?: boolean }) {
  const s = plan.summary;
  const dateLabel = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(`${plan.dive_date}T00:00:00Z`));
  return (
    <div className={`grid gap-4 sm:grid-cols-2 ${showDate ? "lg:grid-cols-5" : "lg:grid-cols-3"}`} data-testid="summary-stats">
      {showDate && <StatCard label="Dive date" value={dateLabel} hint={plan.source === "sample" ? "Sample data" : plan.source_name} />}
      <StatCard label="Bookings" value={s.total_bookings} />
      <StatCard label="Guests" value={s.total_guests} />
      <StatCard label="Underwater minutes" value={s.total_underwater_minutes} hint="Guest minutes across all dives" />
      <StatCard label="Batches" value={`${s.batches_used} of ${s.max_batches}`} />
      <StatCard label="Instructors required" value={s.instructors_required} hint={s.freelance_instructors ? `${s.freelance_instructors} freelance` : "No freelance needed"} />
      <StatCard label="Divemasters required" value={s.divemasters_required} hint={s.freelance_divemasters ? `${s.freelance_divemasters} freelance` : "No freelance needed"} />
      <StatCard
        label="Freelancers required"
        value={s.freelancers_required}
        hint={s.freelancers_required ? `${plural(s.freelance_instructors, "instructor")}, ${plural(s.freelance_divemasters, "Divemaster")}` : "Regular and additional staff cover the day"}
        tone={s.freelancers_required ? "warn" : "neutral"}
      />
      <StatCard label="Guests not scheduled" value={s.guests_not_scheduled} tone={s.guests_not_scheduled ? "fail" : "neutral"} />
      <StatCard
        label="SOP validation"
        value={<Badge tone={plan.validation.mandatory_passed ? "pass" : "fail"} className="text-base">{plan.validation.mandatory_passed ? "PASS" : "FAIL"}</Badge>}
        hint={plan.validation.mandatory_passed ? "All mandatory checks passed" : `${plan.validation.mandatory_failed} mandatory check(s) failed`}
      />
    </div>
  );
}
