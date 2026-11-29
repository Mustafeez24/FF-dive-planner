import random
from dataclasses import dataclass, field
from datetime import date
from itertools import product

from planner.bookings import Booking
from planner.grouping import Unit, build_units
from planner.rules import DIVEMASTER, INSTRUCTOR, Rules
from planner.staff import ADDITIONAL, FREELANCER, REGULAR, StaffMember

KIND_RANK = {REGULAR: 0, ADDITIONAL: 1, FREELANCER: 2}
ROLE_LABEL = {INSTRUCTOR: "Instructor", DIVEMASTER: "Divemaster", "FUN_DIVE_STAFF": "Fun Dive Guide"}


@dataclass
class Assignment:
    unit: Unit
    batches: tuple[int, ...]
    leader: str
    tail: str | None = None


@dataclass
class Plan:
    dive_date: date
    rules: Rules
    staff: dict[str, StaffMember]
    assignments: list[Assignment]
    unscheduled: list[tuple[Unit, str]] = field(default_factory=list)

    def batches_used(self) -> list[int]:
        return sorted({b for a in self.assignments for b in a.batches})

    def in_water(self, name: str) -> list[tuple[int, Assignment, str]]:
        rows = []
        for a in self.assignments:
            for b in a.batches:
                if a.leader == name:
                    rows.append((b, a, "leader"))
                if a.tail == name:
                    rows.append((b, a, "tail"))
        return sorted(rows, key=lambda r: r[0])

    def underwater_minutes(self, name: str) -> int:
        return sum(a.unit.minutes_per_dive for _, a, _ in self.in_water(name))

    def freelancers(self) -> list[StaffMember]:
        return [s for s in self.staff.values() if s.kind == FREELANCER]

    def working_staff(self) -> list[StaffMember]:
        return [s for s in self.staff.values() if self.in_water(s.name)]


def dive_patterns(dives: int, rules: Rules, activity_code: str = "") -> list[tuple[int, ...]]:
    """Batch combinations allowed for a guest's dives (SOP 2 site flow, spacing, site switch, OW priority)."""
    batches = range(1, rules.max_batches + 1)
    if dives == 1:
        patterns = [(b,) for b in batches]
    else:
        site_a = [b for b in batches if b <= rules.site_a_batches]
        site_b = [b for b in batches if b > rules.site_a_batches]
        patterns = [(a, b) for a, b in product(site_a, site_b) if b - a - 1 >= rules.double_dive_min_gap_batches]
    if activity_code == "OW":
        patterns = [p for p in patterns if set(p) <= set(rules.ow_preferred_batches)]
    return patterns


def schedule(bookings: list[Booking], rules: Rules, staff: list[StaffMember], dive_date: date,
             attempts: int = 60, seed: int = 7) -> Plan:
    units = build_units(bookings, rules)
    rng = random.Random(seed)
    orders = [sorted(units, key=_priority)]
    for _ in range(attempts):
        shuffled = units[:]
        rng.shuffle(shuffled)
        orders.append(sorted(shuffled, key=lambda u: _priority(u)[0]))
        orders.append(shuffled)
    best = None
    for order in orders:
        plan = _Builder(rules, staff, dive_date).run(order)
        if best is None or _cost(plan) < _cost(best):
            best = plan
    return best


def _priority(unit: Unit) -> tuple[int, int]:
    code = unit.activity.code
    if code == "OW":
        rank = 0
    elif unit.activity.dsd and unit.dives > 1:
        rank = 1
    elif unit.needs_tail:
        rank = 2
    elif unit.dives > 1:
        rank = 3
    elif unit.activity.dsd:
        rank = 4
    else:
        rank = 5
    return rank, -len(unit.guests)


def _cost(plan: Plan) -> tuple:
    loads = [plan.underwater_minutes(s.name) for s in plan.working_staff()]
    freelance = plan.freelancers()
    return (
        len(plan.unscheduled),
        len(freelance),
        sum(1 for s in freelance if s.role == INSTRUCTOR),
        max(loads, default=0) - min(loads, default=0),
        sum(x * x for x in loads),
    )


@dataclass
class _Load:
    batches: set[int] = field(default_factory=set)
    ow_batches: set[int] = field(default_factory=set)
    dsd_batches: set[int] = field(default_factory=set)
    minutes: int = 0


class _Builder:
    def __init__(self, rules: Rules, staff: list[StaffMember], dive_date: date):
        self.rules = rules
        self.dive_date = dive_date
        self.staff: dict[str, StaffMember] = {s.name: s for s in staff}
        self.load: dict[str, _Load] = {s.name: _Load() for s in staff}
        self.people_in_batch: dict[int, int] = {b: 0 for b in range(1, rules.max_batches + 1)}
        self.units_in_batch: dict[int, int] = {b: 0 for b in range(1, rules.max_batches + 1)}
        self.assignments: list[Assignment] = []
        self.unscheduled: list[tuple[Unit, str]] = []
        self.freelance_count: dict[str, int] = {}

    def run(self, units: list[Unit]) -> Plan:
        for unit in units:
            choice = self._best_choice(unit)
            if choice is None:
                self.unscheduled.append((unit, self._why_unschedulable(unit)))
                continue
            _, pattern, leader, tail = choice
            leader_name = self._commit_member(leader, unit, pattern, as_leader=True)
            tail_name = self._commit_member(tail, unit, pattern, as_leader=False) if tail else None
            for b in pattern:
                self.people_in_batch[b] += len(unit.guests) + 1 + (1 if tail else 0)
                self.units_in_batch[b] += 1
            self.assignments.append(Assignment(unit, pattern, leader_name, tail_name))
        return Plan(self.dive_date, self.rules, self.staff, self.assignments, self.unscheduled)

    def _best_choice(self, unit: Unit):
        best = None
        for pattern in dive_patterns(unit.dives, self.rules, unit.activity.code):
            if not self._boat_has_room(unit, pattern):
                continue
            for leader in self._options(unit.activity.leader_roles, "leader"):
                if not self._can_take(leader, unit, pattern, as_leader=True):
                    continue
                tails = [None]
                if unit.needs_tail:
                    tails = [t for t in self._options(self.rules.tail_roles, "tail")
                             if t != leader and self._can_take(t, unit, pattern, as_leader=False)]
                for tail in tails:
                    score = self._score(unit, pattern, leader, tail)
                    if best is None or score < best[0]:
                        best = (score, pattern, leader, tail)
        return best

    def _options(self, roles: tuple[str, ...], slot: str) -> list:
        existing = [name for name, s in self.staff.items() if s.role in roles]
        hireable = [r for r in (INSTRUCTOR, DIVEMASTER) if r in roles]
        return existing + [("NEW", r, slot) for r in hireable]

    def _can_take(self, member, unit: Unit, pattern: tuple[int, ...], as_leader: bool) -> bool:
        if isinstance(member, tuple):
            role = member[1]
            load = _Load()
        else:
            role = self.staff[member].role
            load = self.load[member]
        if load.batches & set(pattern):
            return False
        if self.rules.workload_capped(role) and load.minutes + unit.underwater_minutes > self.rules.target_minutes:
            return False
        if as_leader and role == INSTRUCTOR:
            gap = self.rules.ow_break_batches
            if unit.activity.dsd and any(b - k in load.ow_batches for b in pattern for k in range(1, gap + 1)):
                return False
            if unit.activity.code == "OW" and any(b + k in load.dsd_batches for b in pattern for k in range(1, gap + 1)):
                return False
        return True

    def _boat_has_room(self, unit: Unit, pattern: tuple[int, ...]) -> bool:
        cap = self.rules.boat_capacity_per_batch
        people = len(unit.guests) + 1 + (1 if unit.needs_tail else 0)
        return cap <= 0 or all(self.people_in_batch[b] + people <= cap for b in pattern)

    def _score(self, unit: Unit, pattern, leader, tail) -> tuple:
        members = [m for m in (leader, tail) if m is not None]
        new = sum(1 for m in members if isinstance(m, tuple))
        new_instructors = sum(1 for m in members if isinstance(m, tuple) and m[1] == INSTRUCTOR)
        kind = sum(KIND_RANK[self.staff[m].kind] for m in members if not isinstance(m, tuple))
        leader_is_instructor = not isinstance(leader, tuple) and self.staff[leader].role == INSTRUCTOR
        spends_instructor = int(leader_is_instructor and DIVEMASTER in unit.activity.leader_roles)
        leader_minutes = 0 if isinstance(leader, tuple) else self.load[leader].minutes
        crowding = sum(self.units_in_batch[b] for b in pattern)
        return (new, new_instructors, kind, spends_instructor, leader_minutes, crowding, pattern)

    def _commit_member(self, member, unit: Unit, pattern: tuple[int, ...], as_leader: bool) -> str:
        if isinstance(member, tuple):
            role = member[1]
            self.freelance_count[role] = self.freelance_count.get(role, 0) + 1
            name = f"Freelance {ROLE_LABEL[role]} {self.freelance_count[role]}"
            self.staff[name] = StaffMember(name, role, FREELANCER, True, False)
            self.load[name] = _Load()
            member = name
        load = self.load[member]
        load.batches.update(pattern)
        load.minutes += unit.underwater_minutes
        if as_leader and unit.activity.code == "OW":
            load.ow_batches.update(pattern)
        if as_leader and unit.activity.dsd:
            load.dsd_batches.update(pattern)
        return member

    def _why_unschedulable(self, unit: Unit) -> str:
        if self.rules.treat_target_as_cap and unit.underwater_minutes > self.rules.target_minutes:
            return (f"{unit.underwater_minutes} underwater minutes exceed the {self.rules.target_minutes}-minute "
                    "target for a single staff member.")
        if not dive_patterns(unit.dives, self.rules, unit.activity.code):
            return "No batch combination satisfies the Site A to Site B and one-batch break rules."
        return "Every batch combination is full for the configured boat capacity."
