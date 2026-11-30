"use client";

import { Package } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Alert, Badge, Card, CardHeader, EmptyState, PageHeader, Spinner, StatCard, TableWrap, TD, TH } from "@/components/ui";
import { useAppState } from "@/context/AppState";
import { formatDate } from "@/lib/format";
import type { Logistics, PlanOut } from "@/lib/types";

function NameList({ names, none }: { names: string[]; none: string }) {
  if (names.length === 0) return <p className="text-sm text-ink-soft">{none}</p>;
  return (
    <ul className="flex flex-wrap gap-1.5">
      {names.map((n) => <li key={n}><Badge tone="ocean">{n}</Badge></li>)}
    </ul>
  );
}

function Reuse({ l }: { l: Logistics }) {
  const t = l.reuse_thresholds;
  return (
    <Card>
      <CardHeader title="Cylinder reuse requirements" description="Reuse is only allowed when the pressure on the surface meets these minimums." />
      <div className="flex flex-col gap-4 p-5 text-sm text-ink">
        {l.contingency_cylinders > 0 ? (
          <Alert tone="warning">
            Keep <strong>{l.contingency_cylinders}</strong> extra full cylinder(s) on the Ready rack for 2x20 DSD guests whose cylinder reads under {t.dsd_2x20_min_bar} bar after Dive 1. Emergency spares cannot be used for this.
          </Alert>
        ) : (
          <p className="text-ink-soft">This plan has no 2x20 DSD guests, so no contingency cylinders are needed.</p>
        )}
        <dl className="grid gap-x-8 gap-y-2 sm:grid-cols-2">
          {[
            ["2x20 DSD guest, one cylinder for both dives", `at least ${t.dsd_2x20_min_bar} bar after Dive 1`],
            ["Instructor running two 40-minute blocks on one cylinder", `at least ${t.instructor_min_bar} bar at the start of Dive 2`],
            ["Certified multi-dive guest reusing a Dive 1 cylinder", `at least ${t.certified_guest_min_bar} bar on the surface`],
            ["Every diver and instructor surfaces with", `at least ${t.surface_reserve_bar} bar`],
            ["Maximum depth", `${t.max_depth_m} m unless a course standard requires deeper`],
          ].map(([k, v]) => (
            <div key={k} className="flex flex-col"><dt className="text-ink-soft">{k}</dt><dd className="font-medium">{v}</dd></div>
          ))}
        </dl>
        {l.possible_savings.length > 0 && (
          <div>
            <h3 className="mb-1 font-semibold text-navy-900">Possible savings</h3>
            <ul className="list-disc space-y-1 pl-5">{l.possible_savings.map((s) => <li key={s}>{s}</li>)}</ul>
          </div>
        )}
      </div>
    </Card>
  );
}

function Checklist({ items }: { items: string[] }) {
  const [done, setDone] = useState<Set<number>>(new Set());
  const toggle = (i: number) => setDone((cur) => {
    const next = new Set(cur);
    if (next.has(i)) next.delete(i); else next.add(i);
    return next;
  });
  return (
    <Card>
      <CardHeader
        title="Operational safety checklist"
        description="Nothing is completed automatically. Tick each item as it is done; ticks are not saved."
        actions={<Badge tone={done.size === items.length ? "pass" : "neutral"}>{done.size} of {items.length} checked</Badge>}
      />
      <ul className="divide-y divide-line" data-testid="safety-checklist">
        {items.map((item, i) => (
          <li key={item}>
            <label className="flex cursor-pointer items-start gap-3 px-5 py-3 text-sm text-ink hover:bg-foam">
              <input type="checkbox" className="mt-1" checked={done.has(i)} onChange={() => toggle(i)} />
              <span>{item}</span>
            </label>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function Content({ plan }: { plan: PlanOut }) {
  const l = plan.logistics;
  return (
    <div className="flex flex-col gap-6">
      <Alert tone="info">
        Logistics for the plan of <strong>{formatDate(plan.dive_date)}</strong>{plan.source === "sample" ? " (sample data, not real bookings)" : ""}.
      </Alert>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard label="Guest cylinders" value={l.guest_cylinders} />
        <StatCard label="Staff cylinders" value={l.staff_cylinders} />
        <StatCard label="Total routine cylinders" value={l.routine_cylinders} />
        <StatCard label="Emergency spares" value={l.emergency_spares} hint="Never used in routine batches" />
        <StatCard label="Full cylinders needed" value={l.full_cylinders_needed} hint="Routine plus spares" />
      </div>

      <Card>
        <CardHeader title="Cylinders by batch" />
        <TableWrap>
          <table className="w-full min-w-[40rem] border-collapse" data-testid="batch-cylinders">
            <thead className="border-b border-line bg-foam">
              <tr>{["Batch", "Site", "Guests", "Staff in water", "Guest cylinders", "Staff cylinders", "Total", "Reused (pressure check)"].map((h) => <th key={h} className={TH}>{h}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-line">
              {l.batches.map((b) => (
                <tr key={b.batch}>
                  <td className={`${TD} font-medium`}>{b.batch}</td>
                  <td className={TD}><Badge tone={b.site === "Site A" ? "ocean" : "reef"}>{b.site}</Badge></td>
                  <td className={TD}>{b.guests}</td>
                  <td className={TD}>{b.staff_in_water}</td>
                  <td className={TD}>{b.guest_cylinders}</td>
                  <td className={TD}>{b.staff_cylinders}</td>
                  <td className={`${TD} font-medium`}>{b.cylinders}</td>
                  <td className={TD}>{b.reuse_dependent}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableWrap>
      </Card>

      <Reuse l={l} />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Gear sets" />
          <div className="flex flex-col gap-4 p-5">
            <div>
              <h3 className="mb-1.5 text-sm font-semibold text-navy-900">Dedicated gear sets ({l.dedicated_gear_sets.length})</h3>
              <p className="mb-1.5 text-xs text-ink-soft">Tagged by name for the whole day: multi-dive OW and Fun Dive guests.</p>
              <NameList names={l.dedicated_gear_sets} none="No dedicated sets needed." />
            </div>
            <div>
              <h3 className="mb-1.5 text-sm font-semibold text-navy-900">Shared DSD gear pool</h3>
              <p className="text-sm text-ink">
                At least <strong>{l.dsd_shared_pool_size}</strong> set(s). Match consecutive-batch guests by body size; <strong>{l.dsd_sanitisations}</strong> regulator and mask sanitisation(s) between guests.
              </p>
            </div>
          </div>
        </Card>
        <Card>
          <CardHeader title="Self-geared guests" />
          <div className="flex flex-col gap-4 p-5">
            <div>
              <h3 className="mb-1.5 text-sm font-semibold text-navy-900">Inspect before Batch 1 load-out</h3>
              <p className="mb-1.5 text-xs text-ink-soft">Personal BCD, regulator and computer.</p>
              <NameList names={l.self_geared} none="No self-geared guests in this plan." />
            </div>
            <div>
              <h3 className="mb-1.5 text-sm font-semibold text-navy-900">Spare weight belts</h3>
              <p className="text-sm text-ink"><strong>{l.spare_weight_belts}</strong> (one per self-geared diver).</p>
            </div>
          </div>
        </Card>
      </div>

      <Checklist items={plan.safety_checklist} />
    </div>
  );
}

export default function LogisticsPage() {
  const { plan, planStatus, planError } = useAppState();
  return (
    <>
      <PageHeader title="Logistics" description="Cylinders, gear and the operational safety checklist for the current plan, as calculated by the planner engine." />
      {planStatus === "loading" ? (
        <Card><Spinner label="Loading the latest plan" /></Card>
      ) : planStatus === "error" && planError ? (
        <Alert tone="error" title={planError.message} />
      ) : !plan ? (
        <Card>
          <EmptyState
            icon={Package}
            title="No logistics yet"
            action={<Link href="/planner" className="rounded-lg bg-ocean-700 px-4 py-2 text-sm font-medium text-white hover:bg-navy-800">Go to the Daily Planner</Link>}
          >
            Logistics are calculated when a plan is generated.
          </EmptyState>
        </Card>
      ) : (
        <Content plan={plan} />
      )}
    </>
  );
}
