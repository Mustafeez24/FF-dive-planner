from collections import defaultdict
from dataclasses import dataclass, field

from planner.bookings import Booking
from planner.rules import INSTRUCTOR, SITE_A, SITE_B
from planner.scheduler import Plan

MANDATORY = "mandatory"
ADVISORY = "advisory"


@dataclass
class Check:
    rule: str
    sop: str
    level: str
    problems: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.problems


def validate(plan: Plan, bookings: list[Booking]) -> list[Check]:
    checks = [
        _every_guest_scheduled(plan, bookings),
        _batch_cap(plan),
        _site_flow(plan),
        _double_dive_site_switch(plan),
        _double_dive_spacing(plan),
        _ow_fun_ratio(plan),
        _dsd_ratio(plan),
        _one_group_per_batch(plan),
        _role_boundaries(plan),
        _continuity(plan),
        _dm_tail(plan),
        _instructor_break(plan),
        _workload(plan),
        _boat_capacity(plan),
        _ow_priority(plan),
    ]
    return checks


def mandatory_passed(checks: list[Check]) -> bool:
    return all(c.passed for c in checks if c.level == MANDATORY)


def _guest_key(b: Booking) -> str:
    return f"{b.booking_id}|{b.guest_name}"


def _every_guest_scheduled(plan: Plan, bookings: list[Booking]) -> Check:
    check = Check("Every booked guest is scheduled for all booked dives", "SOP 1-2", MANDATORY)
    dives = defaultdict(int)
    for a in plan.assignments:
        for g in a.unit.guests:
            dives[_guest_key(g)] += len(a.batches)
    for b in bookings:
        got = dives.get(_guest_key(b), 0)
        if got != b.dives:
            check.problems.append(f"{b.guest_name} is booked for {b.dives} dive(s) but scheduled for {got}.")
    for unit, reason in plan.unscheduled:
        check.problems.append(f"Group {unit.id} could not be scheduled: {reason}")
    return check


def _batch_cap(plan: Plan) -> Check:
    check = Check(f"No more than {plan.rules.max_batches} batches", "SOP 2 Four-Batch Daily Cap", MANDATORY)
    for b in plan.batches_used():
        if not 1 <= b <= plan.rules.max_batches:
            check.problems.append(f"Batch {b} is outside batches 1 to {plan.rules.max_batches}.")
    return check


def _site_flow(plan: Plan) -> Check:
    check = Check("All Site A batches finish before any Site B batch", "SOP 2 Sequential Site Flow", MANDATORY)
    sites = [plan.rules.site(b) for b in plan.batches_used()]
    if SITE_B in sites and SITE_A in sites[sites.index(SITE_B):]:
        check.problems.append(f"Site order is {' -> '.join(sites)}.")
    return check


def _double_dive_site_switch(plan: Plan) -> Check:
    check = Check("Double-dive guests do Dive 1 at Site A and Dive 2 at Site B", "SOP 2 Mandatory Site Switch", MANDATORY)
    for a in plan.assignments:
        if len(a.batches) == 2:
            first, second = (plan.rules.site(b) for b in sorted(a.batches))
            if (first, second) != (SITE_A, SITE_B):
                check.problems.append(f"Group {a.unit.id} dives at {first} then {second}.")
    return check


def _double_dive_spacing(plan: Plan) -> Check:
    gap = plan.rules.double_dive_min_gap_batches
    check = Check(f"At least {gap} full batch out of the water between a guest's dives",
                  "SOP 2 No Back-to-Back Double Dives", MANDATORY)
    for a in plan.assignments:
        batches = sorted(a.batches)
        for first, second in zip(batches, batches[1:]):
            if second - first - 1 < gap:
                check.problems.append(f"Group {a.unit.id} dives in batches {first} and {second}.")
    return check


def _ow_fun_ratio(plan: Plan) -> Check:
    check = Check("OW and Fun Dive groups are at most 1:3", "SOP 1 Strict Supervision Ratios", MANDATORY)
    for a in plan.assignments:
        if not a.unit.activity.dsd and len(a.unit.guests) > a.unit.activity.max_divers_per_leader:
            check.problems.append(f"Group {a.unit.id} has {len(a.unit.guests)} divers for one leader.")
    return check


def _dsd_ratio(plan: Plan) -> Check:
    check = Check("DSD guests are strictly 1:1 underwater", "SOP 1 Strict Supervision Ratios", MANDATORY)
    for a in plan.assignments:
        if a.unit.activity.dsd and len(a.unit.guests) != 1:
            check.problems.append(f"Group {a.unit.id} has {len(a.unit.guests)} DSD guests for one instructor.")
    return check


def _one_group_per_batch(plan: Plan) -> Check:
    check = Check("Each staff member is with only one group per batch", "SOP 1 ratios", MANDATORY)
    for name in plan.staff:
        seen = defaultdict(list)
        for b, a, _ in plan.in_water(name):
            seen[b].append(a.unit.id)
        for b, groups in seen.items():
            if len(groups) > 1:
                check.problems.append(f"{name} is with {', '.join(groups)} in batch {b}.")
    return check


def _role_boundaries(plan: Plan) -> Check:
    check = Check("Only instructors lead OW and DSD; tails are Divemasters or Fun Dive staff",
                  "SOP 1 Role Boundaries", MANDATORY)
    for a in plan.assignments:
        leader = plan.staff[a.leader]
        if leader.role not in a.unit.activity.leader_roles:
            check.problems.append(f"{leader.name} ({leader.role}) cannot lead {a.unit.activity.label} group {a.unit.id}.")
        if a.tail and plan.staff[a.tail].role not in plan.rules.tail_roles:
            check.problems.append(f"{a.tail} cannot act as a tail on group {a.unit.id}.")
    return check


def _continuity(plan: Plan) -> Check:
    check = Check("Multi-dive guests keep the same instructor for all dives", "SOP 1 Instructor Continuity", MANDATORY)
    leaders = defaultdict(set)
    for a in plan.assignments:
        for g in a.unit.guests:
            leaders[_guest_key(g)].add(a.leader)
    for key, names in leaders.items():
        if len(names) > 1:
            check.problems.append(f"{key.split('|', 1)[1]} has more than one leader: {', '.join(sorted(names))}.")
    return check


def _dm_tail(plan: Plan) -> Check:
    check = Check(f"Groups of {plan.rules.dm_tail_fun_group_size} Fun Divers have a Divemaster tail",
                  "SOP 1 ratios, SOP 6", MANDATORY)
    for a in plan.assignments:
        if a.unit.needs_tail and not a.tail:
            check.problems.append(f"Group {a.unit.id} has no Divemaster tail.")
        if a.tail and a.tail == a.leader:
            check.problems.append(f"Group {a.unit.id} uses {a.leader} as both leader and tail.")
    return check


def _instructor_break(plan: Plan) -> Check:
    gap = plan.rules.ow_break_batches
    check = Check("Instructors get a one-batch surface break between OW dives and DSDs",
                  "SOP 1 Mandatory Instructor Breaks", MANDATORY)
    for name, member in plan.staff.items():
        if member.role != INSTRUCTOR:
            continue
        ow = {b for b, a, slot in plan.in_water(name) if slot == "leader" and a.unit.activity.code == "OW"}
        dsd = {b for b, a, slot in plan.in_water(name) if slot == "leader" and a.unit.activity.dsd}
        for b in sorted(dsd):
            if any(b - k in ow for k in range(1, gap + 1)):
                check.problems.append(f"{name} takes a DSD in batch {b} straight after an OW batch.")
    return check


def _workload(plan: Plan) -> Check:
    rules = plan.rules
    level = MANDATORY if rules.treat_target_as_cap else ADVISORY
    check = Check(f"Underwater minutes per staff member within the {rules.target_minutes}-minute target",
                  "SOP 1 Workload Parity", level)
    for member in plan.working_staff():
        minutes = plan.underwater_minutes(member.name)
        applies = member.role == INSTRUCTOR or rules.workload_applies_to_dive_staff
        if applies and minutes > rules.target_minutes:
            check.problems.append(f"{member.name} is scheduled for {minutes} underwater minutes.")
    return check


def _boat_capacity(plan: Plan) -> Check:
    cap = plan.rules.boat_capacity_per_batch
    check = Check("Guests and in-water staff per batch fit the boat", "Not in SOP (CEO to confirm)",
                  MANDATORY if cap > 0 else ADVISORY)
    if cap <= 0:
        return check
    people = defaultdict(int)
    for a in plan.assignments:
        for b in a.batches:
            people[b] += len(a.unit.guests) + 1 + (1 if a.tail else 0)
    for b, n in sorted(people.items()):
        if n > cap:
            check.problems.append(f"Batch {b} has {n} people for a capacity of {cap}.")
    return check


def _ow_priority(plan: Plan) -> Check:
    preferred = plan.rules.ow_preferred_batches
    check = Check(f"OW course dives in batches {' and '.join(map(str, preferred))}", "SOP 2 Course Priority", MANDATORY)
    for a in plan.assignments:
        if a.unit.activity.code == "OW" and not set(a.batches) <= set(preferred):
            check.problems.append(f"Group {a.unit.id} dives in batches {a.batches}.")
    return check
