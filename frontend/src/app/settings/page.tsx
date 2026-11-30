"use client";

import Link from "next/link";
import { Alert, Badge, Button, Card, CardHeader, PageHeader, Spinner, StatCard, TableWrap, TD, TH } from "@/components/ui";
import { API_BASE, getHealth, getSettings } from "@/lib/api";
import { roleLabel } from "@/lib/format";
import { useApi } from "@/lib/hooks";

export default function SettingsPage() {
  const rules = useApi(getSettings);
  const health = useApi(getHealth);
  const r = rules.data;

  return (
    <>
      <PageHeader
        title="Settings"
        description="The operating rules the planner applies. They are read-only here: they come from the confirmed operations configuration on the server, and changing one means editing that configuration and restarting the API."
      />
      <div className="flex flex-col gap-6">
        <Card>
          <CardHeader title="Connection" description="Where this app sends its requests." />
          <div className="flex flex-wrap items-center gap-4 p-5 text-sm">
            <div>
              <p className="text-ink-soft">API base URL</p>
              <p className="font-mono font-medium text-navy-900" data-testid="api-base">{API_BASE}</p>
            </div>
            <div>
              <p className="text-ink-soft">Status</p>
              {health.loading ? <Badge tone="neutral">Checking…</Badge> : health.error ? <Badge tone="fail">Unreachable</Badge> : <Badge tone="pass">Connected</Badge>}
            </div>
            <Button variant="secondary" onClick={health.reload}>Check again</Button>
            <p className="basis-full text-xs text-ink-soft">Change the URL with NEXT_PUBLIC_API_BASE_URL in frontend/.env.local, then restart the frontend.</p>
          </div>
          {health.error && <div className="px-5 pb-5"><Alert tone="error" title={health.error.message} /></div>}
        </Card>

        {rules.loading && <Card><Spinner label="Loading rules" /></Card>}
        {rules.error && <Alert tone="error" title={rules.error.message} action={<Button variant="secondary" onClick={rules.reload}>Retry</Button>} />}

        {r && (
          <>
            {r.unconfirmed.length > 0 ? (
              <Alert tone="warning" title="Unconfirmed assumptions">
                <ul>{r.unconfirmed.map((u) => <li key={u}>{u}</li>)}</ul>
              </Alert>
            ) : (
              <Alert tone="success">Every operating rule below is confirmed. No assumptions are open.</Alert>
            )}

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard label="Maximum batches" value={r.max_batches} hint={r.sites.map((s, i) => `B${i + 1}: ${s}`).join(" · ")} />
              <StatCard label="OW course batches" value={r.ow_preferred_batches.join(" and ")} hint="Course priority" />
              <StatCard label="Break between double dives" value={`${r.double_dive_min_gap_batches} batch`} hint="Plus a Site A to Site B switch" />
              <StatCard label="Workload target" value={`${r.target_underwater_minutes} min`} hint={r.target_is_hard_cap ? "Hard daily cap per person" : "Target only"} />
            </div>

            <Card>
              <CardHeader title="Supervision and continuity" />
              <dl className="grid gap-x-8 gap-y-3 p-5 text-sm sm:grid-cols-2">
                <div><dt className="text-ink-soft">Divemaster tail</dt><dd className="font-medium">Groups of {r.dm_tail_fun_group_size} Fun Divers ({r.dm_tail_mode === "always" ? "always" : "mixed experience or rental gear only"})</dd></div>
                <div><dt className="text-ink-soft">Boat capacity per batch</dt><dd className="font-medium">{r.boat_capacity_per_batch ?? "No limit"}</dd></div>
              </dl>
            </Card>

            <Card>
              <CardHeader title="Activities" />
              <TableWrap>
                <table className="w-full min-w-[42rem] border-collapse">
                  <thead className="border-b border-line bg-foam">
                    <tr>{["Activity", "Dives", "Minutes per dive", "Divers per leader", "Who may lead", "Duration"].map((h) => <th key={h} className={TH}>{h}</th>)}</tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {r.activities.map((a) => (
                      <tr key={a.code}>
                        <td className={`${TD} font-medium`}>{a.label}</td>
                        <td className={TD}>{a.dives}</td>
                        <td className={TD}>{a.minutes_per_dive}</td>
                        <td className={TD}>1:{a.max_divers_per_leader}</td>
                        <td className={TD}>{a.leader_roles.map(roleLabel).join(", ")}</td>
                        <td className={TD}><Badge tone={a.duration_confirmed ? "pass" : "warn"}>{a.duration_confirmed ? "Confirmed" : "Unconfirmed"}</Badge></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableWrap>
            </Card>
            <p className="text-sm text-ink-soft">Staff are managed on the <Link href="/staff" className="font-medium text-ocean-700 underline">Staff Management</Link> page.</p>
          </>
        )}
      </div>
    </>
  );
}
