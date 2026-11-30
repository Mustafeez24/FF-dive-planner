from collections import Counter

from planner.bookings import Booking
from planner.logistics import Logistics
from planner.rules import DIVEMASTER, FUN_DIVE_STAFF, INSTRUCTOR, Rules
from planner.scheduler import Plan
from planner.staff import ADDITIONAL, FREELANCER, REGULAR
from planner.validator import MANDATORY, Check, mandatory_passed

SAFETY_CHECKLIST = [
    "Environmental go/no-go (swell, current, visibility, boat traffic) before Batch 1 and again before moving to Site B. Suspend DSDs if surface chop prevents calm shallow-water acclimation.",
    "Cap profiles at {max_depth} m unless a course standard requires deeper. Every diver and instructor surfaces with at least {reserve} bar.",
    "DSD skill gate in standing-depth water before every DSD tour: regulator recovery, regulator clearing, mask clearing.",
    "Physical BWRAF buddy check (BCD, Weights, Releases, Air, Final check) before every splash.",
    "Oxygen kit, first-aid kit, SMB and recall device staged at the entry point or boat deck.",
    "Physical headcount logged before entry and immediately on exit, every batch.",
    "Two separated cylinder zones, Full (Ready) and Empty (Expended), with {spares} emergency spares that never go to a routine batch.",
    "Sanitise every shared DSD regulator and mask (strip, fresh-water rinse, sanitise mouthpiece) before it goes to a new guest.",
    "Inspect self-geared guests' BCDs, regulators and computers before Batch 1 load-out.",
    "Surface support during Batches 3 and 4 washes, disinfects and hangs unused gear sets so wrap-up takes under 30 minutes.",
    "Any exception to these rules needs sign-off from the Operations Lead before splash.",
]


def safety_checklist(rules: Rules) -> list[str]:
    return [item.format(max_depth=rules.max_depth_m, reserve=rules.surface_reserve_bar, spares=rules.emergency_spares)
            for item in SAFETY_CHECKLIST]


def render(plan: Plan, bookings: list[Booking], logistics: Logistics, checks: list[Check],
           booking_problems: list[str]) -> str:
    rules = plan.rules
    out: list[str] = []
    w = out.append
    verdict = "PASS" if mandatory_passed(checks) else "FAIL"

    w(f"# Daily Boat Operations Plan: {plan.dive_date:%A %d %B %Y}")
    w("")
    w(f"**Guests:** {len(bookings)}  |  **Batches:** {len(plan.batches_used())} of {rules.max_batches}  |  "
      f"**Mandatory SOP checks:** {verdict}")
    w("")

    unconfirmed = rules.unconfirmed()
    if unconfirmed or booking_problems or plan.unscheduled:
        w("## Needs attention")
        w("")
        for p in booking_problems:
            w(f"- Booking file: {p}")
        for unit, reason in plan.unscheduled:
            w(f"- Not scheduled, group {unit.id} ({', '.join(g.guest_name for g in unit.guests)}): {reason}")
        for text in unconfirmed:
            w(f"- Unconfirmed: {text}")
        w("")

    w("## Guests by activity")
    w("")
    w("| Activity | Guests | Dives each | Minutes per dive | Guest underwater minutes |")
    w("|---|---|---|---|---|")
    by_activity: dict[tuple, list[Booking]] = {}
    for b in bookings:
        by_activity.setdefault((b.activity, b.dives, b.minutes_per_dive), []).append(b)
    for (code, dives, minutes), rows in sorted(by_activity.items()):
        activity = rules.activities[code]
        flag = "" if activity.duration_confirmed else " (unconfirmed)"
        w(f"| {activity.label} | {len(rows)} | {dives} | {minutes}{flag} | {sum(r.underwater_minutes for r in rows)} |")
    w("")

    w("## Batch plan")
    w("")
    for batch in plan.batches_used():
        w(f"### Batch {batch}: {rules.site(batch)}")
        w("")
        w("| Group | Activity | Dive | Guests | Leader | Tail |")
        w("|---|---|---|---|---|---|")
        for a in sorted(plan.assignments, key=lambda a: a.unit.id):
            if batch not in a.batches:
                continue
            dive_no = sorted(a.batches).index(batch) + 1
            names = ", ".join(g.guest_name for g in a.unit.guests)
            w(f"| {a.unit.id} | {a.unit.activity.label} | {dive_no} of {len(a.batches)} | {names} | "
              f"{a.leader} | {a.tail or '-'} |")
        w("")

    w("## Staff allocation")
    w("")
    w("| Staff | Role | Type | Batches in water | Underwater minutes | Groups |")
    w("|---|---|---|---|---|---|")
    for member in sorted(plan.staff.values(), key=lambda s: ({REGULAR: 0, ADDITIONAL: 1, FREELANCER: 2}[s.kind], s.name)):
        rows = plan.in_water(member.name)
        role = member.role.replace("_", " ").title() + ("" if member.role_confirmed else " (unconfirmed)")
        batches = ", ".join(str(b) for b, _, _ in rows) or "not needed"
        groups = ", ".join(sorted({a.unit.id + (" (tail)" if slot == "tail" else "") for _, a, slot in rows})) or "-"
        w(f"| {member.name} | {role} | {member.kind.title()} | {batches} | "
          f"{plan.underwater_minutes(member.name)} / {rules.target_minutes} | {groups} |")
    w("")

    working = plan.working_staff()
    roles = Counter(s.role for s in working)
    freelance = Counter(s.role for s in plan.freelancers())
    w("## Staff requirement")
    w("")
    w("| Category | Required | Of which freelance |")
    w("|---|---|---|")
    w(f"| Instructors | {roles[INSTRUCTOR]} | {freelance[INSTRUCTOR]} |")
    w(f"| Divemasters | {roles[DIVEMASTER]} | {freelance[DIVEMASTER]} |")
    if roles[FUN_DIVE_STAFF]:
        w(f"| Fun Dive staff | {roles[FUN_DIVE_STAFF]} | {freelance[FUN_DIVE_STAFF]} |")
    w(f"| Regular staff | {', '.join(s.name for s in plan.staff.values() if s.kind == REGULAR)} | - |")
    w("")

    w("## Cylinders and equipment")
    w("")
    w("| Batch | Site | Guests | Staff in water | Guest cylinders | Staff cylinders | Reused (pressure check) |")
    w("|---|---|---|---|---|---|---|")
    for b in logistics.batches:
        w(f"| {b.batch} | {b.site} | {b.guests} | {b.staff_in_water} | {b.guest_cylinders} | {b.staff_cylinders} | {b.reuse_dependent} |")
    w("")
    w(f"- Routine full cylinders: **{logistics.routine_cylinders}**, plus **{logistics.emergency_spares}** "
      f"dedicated emergency spares = **{logistics.full_cylinders_needed}** full cylinders.")
    if logistics.contingency_cylinders:
        w(f"- Keep **{logistics.contingency_cylinders}** extra full cylinder(s) on the Ready rack for 2x20 DSD guests "
          f"whose cylinder reads under {rules.dsd_2x20_reuse_min_bar} bar after Dive 1 (spares cannot be used).")
    for s in logistics.possible_savings:
        w(f"- Possible saving: {s}")
    w(f"- Dedicated gear sets tagged by name ({len(logistics.dedicated_gear_sets)}): "
      f"{', '.join(logistics.dedicated_gear_sets) or 'none'}.")
    w(f"- Shared DSD pool: at least {logistics.dsd_shared_pool_size} set(s), match consecutive-batch guests by "
      f"body size; {logistics.dsd_sanitisations} regulator/mask sanitisation(s) between guests.")
    w(f"- Self-geared guests to inspect before Batch 1: {', '.join(logistics.self_geared) or 'none'}; "
      f"spare weight belts: {logistics.spare_weight_belts}.")
    w("")

    w("## Safety checklist")
    w("")
    for item in safety_checklist(rules):
        w("- [ ] " + item)
    w("")

    w("## SOP compliance")
    w("")
    w("| Rule | SOP | Level | Result |")
    w("|---|---|---|---|")
    for c in checks:
        result = "PASS" if c.passed else "FAIL: " + "; ".join(c.problems)
        if c.level != MANDATORY and not c.passed:
            result = "WARN: " + "; ".join(c.problems)
        w(f"| {c.rule} | {c.sop} | {c.level} | {result} |")
    w("")
    return "\n".join(out)
