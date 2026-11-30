"use client";

import { Trash2, Users } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { AddStaffForm } from "@/components/staff/AddStaffForm";
import { Alert, Badge, Button, Card, CardHeader, PageHeader, ProblemList, Spinner, TableWrap, TD, TH } from "@/components/ui";
import { useAppState } from "@/context/AppState";
import { type ApiError, getStaff, removeStaff, toApiError } from "@/lib/api";
import { formatDate, roleLabel, staffTypeLabel } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import type { PlanOut, StaffAssignment, StaffList } from "@/lib/types";

interface StaffRow {
  name: string;
  role: string;
  kind: string;
  id?: string;
  assignment?: StaffAssignment;
}

function buildRows(list: StaffList, plan: PlanOut | null): StaffRow[] {
  const assignments = new Map((plan?.staff ?? []).map((s) => [s.name, s]));
  const rows: StaffRow[] = [...list.regular, ...list.additional].map((s) => ({
    name: s.name, role: s.role, kind: s.kind, id: s.id ?? undefined, assignment: assignments.get(s.name),
  }));
  const known = new Set(rows.map((r) => r.name));
  (plan?.staff ?? []).filter((a) => !known.has(a.name)).forEach((a) => rows.push({ name: a.name, role: a.role, kind: a.kind, assignment: a }));
  return rows;
}

function StaffTable({ rows, hasPlan, onRemove, removing }: {
  rows: StaffRow[]; hasPlan: boolean; onRemove?: (row: StaffRow) => void; removing?: string | null;
}) {
  return (
    <TableWrap>
      <table className="w-full min-w-[44rem] border-collapse">
        <thead className="border-b border-line bg-foam">
          <tr>
            {["Name", "Role", "Staff type", "Assigned batches", "Underwater minutes", "Assigned groups"].map((h) => <th key={h} className={TH}>{h}</th>)}
            {onRemove && <th className={TH}><span className="sr-only">Actions</span></th>}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map((r) => {
            const a = r.assignment;
            const idle = hasPlan ? <span className="text-ink-soft">Not in this plan</span> : <span className="text-ink-soft">-</span>;
            return (
              <tr key={`${r.kind}-${r.name}`}>
                <td className={`${TD} font-medium text-navy-900`}>{r.name}</td>
                <td className={TD}>{roleLabel(r.role)}</td>
                <td className={TD}><Badge tone={r.kind === "regular" ? "navy" : r.kind === "additional" ? "ocean" : "warn"}>{staffTypeLabel(r.kind)}</Badge></td>
                <td className={TD}>{a ? (a.batches.length ? a.batches.join(", ") : "None") : idle}</td>
                <td className={TD}>{a ? `${a.underwater_minutes} / ${a.minutes_cap}` : idle}</td>
                <td className={TD}>{a ? (a.groups.length ? a.groups.map((g) => g.as_tail ? `${g.group_id} (tail)` : g.group_id).join(", ") : "None") : idle}</td>
                {onRemove && (
                  <td className={TD}>
                    {r.id && (
                      <Button variant="danger" icon={Trash2} loading={removing === r.id} onClick={() => onRemove(r)} aria-label={`Remove ${r.name}`}>Remove</Button>
                    )}
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </TableWrap>
  );
}

function Section({ title, description, rows, empty, ...rest }: {
  title: string; description?: string; rows: StaffRow[]; empty: string; hasPlan: boolean;
  onRemove?: (row: StaffRow) => void; removing?: string | null;
}) {
  return (
    <Card>
      <CardHeader title={title} description={description} actions={<Badge tone="neutral">{rows.length}</Badge>} />
      {rows.length === 0 ? <p className="px-5 py-6 text-sm text-ink-soft">{empty}</p> : <StaffTable rows={rows} {...rest} />}
    </Card>
  );
}

export default function StaffPage() {
  const { plan } = useAppState();
  const staff = useApi(getStaff);
  const [removing, setRemoving] = useState<string | null>(null);
  const [removeError, setRemoveError] = useState<ApiError | null>(null);

  async function onRemove(row: StaffRow) {
    if (!row.id) return;
    setRemoving(row.id);
    setRemoveError(null);
    try {
      await removeStaff(row.id);
      staff.reload();
    } catch (e) {
      setRemoveError(toApiError(e));
    } finally {
      setRemoving(null);
    }
  }

  const rows = staff.data ? buildRows(staff.data, plan) : [];
  const fun = rows.filter((r) => r.role === "FUN_DIVE_STAFF");
  const rest = rows.filter((r) => r.role !== "FUN_DIVE_STAFF");
  const hasPlan = plan !== null;

  return (
    <>
      <PageHeader
        title="Staff Management"
        description="Regular staff come from the operations configuration. The scheduler decides who is assigned where; nothing on this page changes a role or an assignment."
      />
      <div className="flex flex-col gap-6">
        {plan ? (
          <Alert tone="info">
            Assignments shown are from the plan for <strong>{formatDate(plan.dive_date)}</strong>
            {plan.source === "sample" ? " (sample data)" : ""}. <Link href="/planner" className="font-medium underline">Open the plan</Link>
          </Alert>
        ) : (
          <Alert tone="info">No plan has been generated yet, so batches, minutes and groups are empty. Generate a plan on the Daily Planner.</Alert>
        )}

        {staff.loading && <Card><Spinner label="Loading staff" /></Card>}
        {staff.error && <Alert tone="error" title={staff.error.message} action={<Button variant="secondary" onClick={staff.reload}>Retry</Button>} />}
        {removeError && <Alert tone="error" title={removeError.message}><ProblemList problems={removeError.problems} /></Alert>}

        {staff.data && (
          <>
            <Section title="Regular staff" description="Always included in every plan." rows={rest.filter((r) => r.kind === "regular")} empty="No regular staff are configured." hasPlan={hasPlan} />
            <Section
              title="Additional staff"
              description="Added here and included only when selected on the Daily Planner."
              rows={rest.filter((r) => r.kind === "additional")}
              empty="No additional staff have been added."
              hasPlan={hasPlan} onRemove={onRemove} removing={removing}
            />
            <Section
              title="Freelance instructors"
              description="Added by the planner only when the day needs more instructors."
              rows={rest.filter((r) => r.kind === "freelancer" && r.role === "INSTRUCTOR")}
              empty={hasPlan ? "This plan needs no freelance instructors." : "Freelancers appear once a plan needs them."}
              hasPlan={hasPlan}
            />
            <Section
              title="Freelance Divemasters"
              description="Added by the planner only when the day needs more Divemasters."
              rows={rest.filter((r) => r.kind === "freelancer" && r.role === "DIVEMASTER")}
              empty={hasPlan ? "This plan needs no freelance Divemasters." : "Freelancers appear once a plan needs them."}
              hasPlan={hasPlan}
            />
            {fun.length > 0 && <Section title="Fun Dive staff" rows={fun} empty="" hasPlan={hasPlan} />}

            <Card>
              <CardHeader title="Add a staff member" description="The role and details you enter are used exactly as given." actions={<Users className="size-5 text-ocean-700" aria-hidden />} />
              <AddStaffForm roles={staff.data.roles} onAdded={staff.reload} />
            </Card>
          </>
        )}
      </div>
    </>
  );
}
