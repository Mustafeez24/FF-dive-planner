from collections import defaultdict
from dataclasses import dataclass, field

from planner.scheduler import Plan


@dataclass
class BatchLogistics:
    batch: int
    site: str
    guests: int
    staff_in_water: int
    guest_cylinders: int
    staff_cylinders: int
    reuse_dependent: int

    @property
    def cylinders(self) -> int:
        return self.guest_cylinders + self.staff_cylinders


@dataclass
class Logistics:
    batches: list[BatchLogistics]
    emergency_spares: int
    contingency_cylinders: int
    possible_savings: list[str]
    dedicated_gear_sets: list[str]
    dsd_shared_pool_size: int
    dsd_sanitisations: int
    self_geared: list[str]
    spare_weight_belts: int
    notes: list[str] = field(default_factory=list)

    @property
    def routine_cylinders(self) -> int:
        return sum(b.cylinders for b in self.batches)

    @property
    def full_cylinders_needed(self) -> int:
        return self.routine_cylinders + self.emergency_spares


def compute_logistics(plan: Plan) -> Logistics:
    rules = plan.rules
    per_batch: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    contingency = 0
    certified_reuse = 0
    dsd_per_batch: dict[int, int] = defaultdict(int)

    for a in plan.assignments:
        activity = a.unit.activity
        for index, b in enumerate(sorted(a.batches)):
            row = per_batch[b]
            row["guests"] += len(a.unit.guests)
            row["staff"] += 1 + (1 if a.tail else 0)
            row["staff_cyl"] += 1 + (1 if a.tail else 0)
            if activity.one_cylinder_for_all_dives and index > 0:
                row["reuse"] += len(a.unit.guests)
                contingency += len(a.unit.guests)
            else:
                row["guest_cyl"] += len(a.unit.guests)
            if activity.certified and index > 0:
                certified_reuse += len(a.unit.guests)
            if activity.dsd:
                dsd_per_batch[b] += len(a.unit.guests)

    batches = [
        BatchLogistics(b, rules.site(b), r["guests"], r["staff"], r["guest_cyl"], r["staff_cyl"], r["reuse"])
        for b, r in sorted(per_batch.items())
    ]

    savings = []
    if certified_reuse:
        savings.append(f"Up to {certified_reuse} certified-guest Dive 2 cylinder(s) can be reused if they read "
                       f"{rules.certified_guest_reuse_min_bar}+ bar on the surface.")
    for member in plan.working_staff():
        dives = len(plan.in_water(member.name))
        if member.low_air_consumption and dives >= 2:
            savings.append(f"{member.name} may run two 40-minute blocks on one cylinder if starting Dive 2 with "
                           f"{rules.instructor_reuse_min_bar}+ bar ({rules.max_depth_m} m profile).")

    guests = [g for a in plan.assignments for g in a.unit.guests]
    dsd_guests = sum(len(a.unit.guests) for a in plan.assignments if a.unit.activity.dsd)
    pool = max(dsd_per_batch.values(), default=0)

    return Logistics(
        batches=batches,
        emergency_spares=rules.emergency_spares,
        contingency_cylinders=contingency,
        possible_savings=savings,
        dedicated_gear_sets=[g.guest_name for a in plan.assignments if a.unit.activity.dedicated_gear
                             for g in a.unit.guests if not g.self_geared],
        dsd_shared_pool_size=pool,
        dsd_sanitisations=max(dsd_guests - pool, 0),
        self_geared=[g.guest_name for g in guests if g.self_geared],
        spare_weight_belts=sum(1 for g in guests if g.self_geared),
    )
