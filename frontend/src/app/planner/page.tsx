"use client";

import { CalendarDays, Waves } from "lucide-react";
import { useState } from "react";
import { BookingSourceForm, sourceReady } from "@/components/BookingSourceForm";
import { PlanView } from "@/components/plan/PlanView";
import { Alert, Button, Card, CardHeader, EmptyState, PageHeader, ProblemList, Spinner } from "@/components/ui";
import { useAppState } from "@/context/AppState";
import { ApiError, generatePlan, getStaff, toApiError } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { formatDate, roleLabel } from "@/lib/format";

export default function PlannerPage() {
  const { booking, plan, planStatus, planError, setPlan } = useAppState();
  const staff = useApi(getStaff);
  const [selected, setSelected] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  const additional = staff.data?.additional ?? [];
  const ready = sourceReady(booking.source, booking.file, booking.date);

  async function onGenerate() {
    setLoading(true);
    setError(null);
    try {
      setPlan(await generatePlan({ ...booking, staffIds: selected }));
    } catch (e) {
      setError(toApiError(e));
    } finally {
      setLoading(false);
    }
  }

  function toggle(id: string) {
    setSelected((current) => (current.includes(id) ? current.filter((x) => x !== id) : [...current, id]));
  }

  return (
    <>
      <PageHeader
        title="Daily Planner"
        description="Choose the dive date and booking data, then generate the plan. The scheduler assigns every batch, instructor and Divemaster; the SOP validator checks the result."
      />
      <div className="flex flex-col gap-6">
        <Card>
          <CardHeader title="Generate a plan" />
          <div className="p-5">
            <BookingSourceForm disabled={loading}>
              <fieldset disabled={loading}>
                <legend className="text-sm font-medium text-navy-900">Additional staff available on this date</legend>
                {staff.loading ? (
                  <p className="mt-1.5 text-sm text-ink-soft">Loading staff…</p>
                ) : staff.error ? (
                  <div className="mt-1.5"><Alert tone="warning" title={staff.error.message} /></div>
                ) : additional.length === 0 ? (
                  <p className="mt-1.5 text-sm text-ink-soft">
                    No additional staff have been added. Regular staff are always included, and freelancers are added only when the plan needs them. Add staff on the Staff Management page.
                  </p>
                ) : (
                  <ul className="mt-1.5 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {additional.map((s) => (
                      <li key={s.id ?? s.name}>
                        <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-line bg-white px-3 py-2 text-sm">
                          <input type="checkbox" checked={s.id ? selected.includes(s.id) : false} onChange={() => s.id && toggle(s.id)} />
                          <span className="font-medium text-navy-900">{s.name}</span>
                          <span className="text-ink-soft">{roleLabel(s.role)}</span>
                        </label>
                      </li>
                    ))}
                  </ul>
                )}
              </fieldset>
              <div>
                <Button icon={Waves} onClick={onGenerate} loading={loading} disabled={!ready}>Generate plan</Button>
              </div>
            </BookingSourceForm>
          </div>
        </Card>

        {error && (
          <Alert tone="error" title={error.message}>
            <ProblemList problems={error.problems} />
          </Alert>
        )}

        {loading ? (
          <Card><Spinner label="Generating the plan" /></Card>
        ) : plan ? (
          <>
            <h2 className="text-lg font-semibold text-navy-900">Plan for {formatDate(plan.dive_date)}</h2>
            <PlanView plan={plan} />
          </>
        ) : planStatus === "loading" ? (
          <Card><Spinner label="Loading the latest plan" /></Card>
        ) : planStatus === "error" && planError ? (
          <Alert tone="error" title={planError.message} />
        ) : (
          <Card>
            <EmptyState icon={CalendarDays} title="No plan generated yet">
              Select the dive date and booking data above, then choose Generate plan. The result appears here.
            </EmptyState>
          </Card>
        )}
      </div>
    </>
  );
}
