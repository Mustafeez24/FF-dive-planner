"use client";

import { CalendarClock, CalendarDays, Upload } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { SummaryStats } from "@/components/plan/SummaryStats";
import { Alert, Badge, Button, Card, CardHeader, EmptyState, PageHeader, Spinner, TableWrap, TD, TH } from "@/components/ui";
import { useAppState } from "@/context/AppState";
import { listPlans } from "@/lib/api";
import { formatDate, formatDateTime, tomorrowIso } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import type { PlanListItem } from "@/lib/types";

function RecentPlans({ items, currentId, onOpen }: { items: PlanListItem[]; currentId?: string; onOpen: (id: string) => void }) {
  return (
    <TableWrap>
      <table className="w-full min-w-[40rem] border-collapse" data-testid="recent-plans">
        <thead className="border-b border-line bg-foam">
          <tr>{["Dive date", "Source", "Guests", "Batches", "Freelancers", "SOP", "Generated", ""].map((h) => <th key={h} className={TH}>{h}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-line">
          {items.map((p) => (
            <tr key={p.id} aria-current={p.id === currentId ? "true" : undefined} className={p.id === currentId ? "bg-ocean-50" : undefined}>
              <td className={`${TD} font-medium`}>{formatDate(p.dive_date)}</td>
              <td className={TD}>{p.source === "sample" ? <Badge tone="warn">Sample data</Badge> : p.source_name}</td>
              <td className={TD}>{p.total_guests}</td>
              <td className={TD}>{p.batches_used}</td>
              <td className={TD}>{p.freelancers_required}</td>
              <td className={TD}><Badge tone={p.approved ? "pass" : "fail"}>{p.approved ? "PASS" : "FAIL"}</Badge></td>
              <td className={TD}>{formatDateTime(p.created_at)}</td>
              <td className={TD}><Button variant="ghost" className="-my-1 py-1" onClick={() => onOpen(p.id)}>Open</Button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableWrap>
  );
}

export default function DashboardPage() {
  const router = useRouter();
  const { plan, planStatus, planError, selectPlan, setDate } = useAppState();
  const recent = useApi(() => listPlans(10), [plan?.id]);
  const tomorrow = tomorrowIso();
  const tomorrowPlan = recent.data?.items.find((p) => p.dive_date === tomorrow);

  function planTomorrow() {
    setDate(tomorrow);
    router.push("/planner");
  }

  async function open(id: string) {
    await selectPlan(id);
    router.push("/planner");
  }

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="Operations summary for the most recent plan. Every figure comes from the planner API."
        actions={
          <>
            <Button variant="secondary" icon={Upload} onClick={() => router.push("/bookings")}>Upload bookings</Button>
            <Button icon={CalendarDays} onClick={planTomorrow}>Generate tomorrow&apos;s plan</Button>
          </>
        }
      />
      <div className="flex flex-col gap-6">
        <Card>
          <div className="flex flex-wrap items-center gap-4 p-5">
            <span className="flex size-10 items-center justify-center rounded-lg bg-ocean-50 text-ocean-700">
              <CalendarClock className="size-5" aria-hidden />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-xs font-medium uppercase tracking-wide text-ink-soft">Upcoming dive date</p>
              <p className="text-lg font-semibold text-navy-900" data-testid="upcoming-date">{formatDate(tomorrow)}</p>
            </div>
            {recent.data && (
              tomorrowPlan
                ? <Badge tone={tomorrowPlan.approved ? "pass" : "fail"}>Plan generated, SOP {tomorrowPlan.approved ? "PASS" : "FAIL"}</Badge>
                : <Badge tone="warn">No plan generated yet</Badge>
            )}
          </div>
        </Card>

        {planStatus === "loading" && <Card><Spinner label="Loading the latest plan" /></Card>}
        {planStatus === "error" && planError && <Alert tone="error" title={planError.message} />}
        {planStatus === "empty" && (
          <Card>
            <EmptyState
              icon={CalendarDays}
              title="No plan generated yet"
              action={
                <>
                  <Button variant="secondary" icon={Upload} onClick={() => router.push("/bookings")}>Upload bookings</Button>
                  <Button icon={CalendarDays} onClick={planTomorrow}>Generate tomorrow&apos;s plan</Button>
                </>
              }
            >
              Upload a booking CSV and generate a plan. The figures on this page appear once a plan exists.
            </EmptyState>
          </Card>
        )}
        {plan && (
          <section aria-label="Latest plan" className="flex flex-col gap-4">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-base font-semibold text-navy-900">Latest plan: {formatDate(plan.dive_date)}</h2>
              {plan.source === "sample" && <Badge tone="warn">Sample data, not real bookings</Badge>}
              <Link href="/planner" className="text-sm font-medium text-ocean-700 underline-offset-2 hover:underline">View batches</Link>
            </div>
            <SummaryStats plan={plan} showDate />
          </section>
        )}

        <Card>
          <CardHeader title="Recent generated plans" description="Most recent first." />
          {recent.loading ? (
            <Spinner label="Loading plans" />
          ) : recent.error ? (
            <div className="p-5"><Alert tone="error" title={recent.error.message} /></div>
          ) : recent.data && recent.data.items.length > 0 ? (
            <RecentPlans items={recent.data.items} currentId={plan?.id} onOpen={open} />
          ) : (
            <EmptyState icon={CalendarDays} title="No plans yet">Generated plans are listed here.</EmptyState>
          )}
        </Card>
      </div>
    </>
  );
}
