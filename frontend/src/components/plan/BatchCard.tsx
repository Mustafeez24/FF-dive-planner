import { Clock, Users, Waves } from "lucide-react";
import { roleLabel } from "@/lib/format";
import type { Batch, GroupInBatch } from "@/lib/types";
import { Badge, cx } from "../ui";

type RoleOf = (name: string) => string | undefined;

function DiveBadge({ group }: { group: GroupInBatch }) {
  if (group.total_dives === 1) return <Badge tone="neutral">Single dive</Badge>;
  return group.dive_number === 1
    ? <Badge tone="navy">Dive 1 of {group.total_dives}</Badge>
    : <Badge tone="outline">Dive {group.dive_number} of {group.total_dives}</Badge>;
}

function GroupRow({ group, roleOf }: { group: GroupInBatch; roleOf: RoleOf }) {
  const leaderRole = roleOf(group.leader);
  const tailRole = group.tail ? roleOf(group.tail) : undefined;
  return (
    <li className="rounded-lg border border-line bg-foam p-3" data-testid="batch-group">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge tone="ocean">{group.activity_label}</Badge>
          <DiveBadge group={group} />
        </div>
        <span className="inline-flex items-center gap-1 text-xs font-medium text-ink-soft">
          <Clock className="size-3.5" aria-hidden />
          {group.minutes} min underwater
        </span>
      </div>
      <p className="mt-2 text-sm font-medium text-navy-900">
        {group.guests.join(", ")}
        <span className="ml-1.5 text-xs font-normal text-ink-soft">
          ({group.guest_count} {group.guest_count === 1 ? "guest" : "guests"})
        </span>
      </p>
      <dl className="mt-2 grid gap-x-4 gap-y-1 text-xs sm:grid-cols-2">
        <div>
          <dt className="inline text-ink-soft">{leaderRole ? roleLabel(leaderRole) : "Leader"}: </dt>
          <dd className="inline font-medium text-ink">{group.leader}</dd>
        </div>
        {group.tail && (
          <div>
            <dt className="inline text-ink-soft">{tailRole ? `${roleLabel(tailRole)} tail` : "Tail"}: </dt>
            <dd className="inline font-medium text-ink">{group.tail}</dd>
          </div>
        )}
      </dl>
    </li>
  );
}

export function BatchCard({ batch, roleOf }: { batch: Batch; roleOf: RoleOf }) {
  const siteA = batch.site === "Site A";
  return (
    <article
      aria-label={`Batch ${batch.number}`}
      className={cx("flex flex-col rounded-xl border bg-white shadow-sm", siteA ? "border-t-4 border-t-ocean-600 border-line" : "border-t-4 border-t-reef-700 border-line")}
    >
      <header className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3">
        <div className="flex items-center gap-2">
          <h3 className="text-base font-semibold text-navy-900">Batch {batch.number}</h3>
          <Badge tone={siteA ? "ocean" : "reef"}>
            <Waves className="size-3" aria-hidden />
            {batch.site}
          </Badge>
        </div>
        <span className="inline-flex items-center gap-1 text-xs text-ink-soft">
          <Users className="size-3.5" aria-hidden />
          {batch.guest_count} {batch.guest_count === 1 ? "guest" : "guests"} · {batch.staff_in_water} in-water staff
        </span>
      </header>
      {batch.groups.length === 0 ? (
        <p className="px-4 py-8 text-center text-sm text-ink-soft">No dives in this batch.</p>
      ) : (
        <ul className="flex flex-col gap-3 p-4">
          {batch.groups.map((g) => <GroupRow key={`${g.group_id}-${g.dive_number}`} group={g} roleOf={roleOf} />)}
        </ul>
      )}
    </article>
  );
}
