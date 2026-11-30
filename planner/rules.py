import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_RULES = Path(__file__).resolve().parent.parent / "config" / "rules.toml"
DEFAULT_ACTIVITIES = Path(__file__).resolve().parent.parent / "config" / "activities.json"

INSTRUCTOR = "INSTRUCTOR"
DIVEMASTER = "DIVEMASTER"
FUN_DIVE_STAFF = "FUN_DIVE_STAFF"
ROLES = (INSTRUCTOR, DIVEMASTER, FUN_DIVE_STAFF)
SITE_A = "Site A"
SITE_B = "Site B"


@dataclass(frozen=True)
class Activity:
    code: str
    label: str
    allowed_dives: tuple[int, ...]
    dives: int
    minutes_per_dive: int
    duration_confirmed: bool
    leader_roles: tuple[str, ...]
    max_divers_per_leader: int
    certified: bool
    dsd: bool
    dedicated_gear: bool
    dm_tail_applies: bool
    one_cylinder_for_all_dives: bool


@dataclass(frozen=True)
class StaffSpec:
    name: str
    role: str
    role_confirmed: bool
    low_air_consumption: bool


@dataclass(frozen=True)
class Rules:
    max_batches: int
    site_a_batches: int
    double_dive_min_gap_batches: int
    ow_preferred_batches: tuple[int, ...]
    boat_capacity_per_batch: int
    dm_tail_fun_group_size: int
    dm_tail_mode: str
    tail_roles: tuple[str, ...]
    ow_break_batches: int
    target_minutes: int
    treat_target_as_cap: bool
    workload_applies_to_dive_staff: bool
    ow_group_by_course_day: bool
    max_depth_m: int
    surface_reserve_bar: int
    dsd_2x20_reuse_min_bar: int
    instructor_reuse_min_bar: int
    certified_guest_reuse_min_bar: int
    emergency_spares: int
    staff: tuple[StaffSpec, ...]
    activities: dict[str, Activity]
    assumptions: tuple[str, ...]

    def site(self, batch: int) -> str:
        return SITE_A if batch <= self.site_a_batches else SITE_B

    def workload_capped(self, role: str) -> bool:
        return self.treat_target_as_cap and (role == INSTRUCTOR or self.workload_applies_to_dive_staff)

    def unconfirmed(self) -> list[str]:
        return list(self.assumptions)


class RulesError(ValueError):
    pass


def load_rules(path: Path = DEFAULT_RULES, activities_path: Path = DEFAULT_ACTIVITIES) -> Rules:
    raw = tomllib.loads(Path(path).read_text())

    # Load base activities from TOML
    activities = {}
    for code, spec in raw["activities"].items():
        activities[code] = Activity(
            code=code,
            label=spec["label"],
            allowed_dives=tuple(spec["allowed_dives"]),
            dives=spec["dives"],
            minutes_per_dive=spec["minutes_per_dive"],
            duration_confirmed=spec["duration_confirmed"],
            leader_roles=tuple(spec["leader_roles"]),
            max_divers_per_leader=spec["max_divers_per_leader"],
            certified=spec["certified"],
            dsd=spec["dsd"],
            dedicated_gear=spec["dedicated_gear"],
            dm_tail_applies=spec["dm_tail_applies"],
            one_cylinder_for_all_dives=spec["one_cylinder_for_all_dives"],
        )

    # Merge extended activities from JSON catalogue
    if activities_path.exists():
        import json
        from planner.activities import get_activities_for_planner, load_activity_configs
        activity_configs = load_activity_configs(activities_path)
        extended_activities = get_activities_for_planner(activity_configs)
        for code, spec in extended_activities.items():
            if code not in activities:  # Don't override core TOML activities
                activities[code] = Activity(
                    code=code,
                    label=spec["label"],
                    allowed_dives=tuple(spec["allowed_dives"]),
                    dives=spec["dives"],
                    minutes_per_dive=spec["minutes_per_dive"],
                    duration_confirmed=spec["duration_confirmed"],
                    leader_roles=tuple(spec["leader_roles"]),
                    max_divers_per_leader=spec["max_divers_per_leader"],
                    certified=spec["certified"],
                    dsd=spec["dsd"],
                    dedicated_gear=spec["dedicated_gear"],
                    dm_tail_applies=spec["dm_tail_applies"],
                    one_cylinder_for_all_dives=spec["one_cylinder_for_all_dives"],
                )

    staff = tuple(StaffSpec(**s) for s in raw.get("staff", []))
    b, sup, w, c = raw["batches"], raw["supervision"], raw["workload"], raw["cylinders"]
    rules = Rules(
        max_batches=b["max_batches"],
        site_a_batches=b["site_a_batches"],
        double_dive_min_gap_batches=b["double_dive_min_gap_batches"],
        ow_preferred_batches=tuple(b["ow_preferred_batches"]),
        boat_capacity_per_batch=b["boat_capacity_per_batch"],
        dm_tail_fun_group_size=sup["dm_tail_fun_group_size"],
        dm_tail_mode=sup["dm_tail_mode"],
        tail_roles=tuple(sup["tail_roles"]),
        ow_break_batches=raw["breaks"]["ow_instructor_break_batches_before_dsd"],
        target_minutes=w["target_underwater_minutes"],
        treat_target_as_cap=w["treat_target_as_cap"],
        workload_applies_to_dive_staff=w["applies_to_dive_staff"],
        ow_group_by_course_day=raw["grouping"]["ow_group_by_course_day"],
        max_depth_m=c["max_depth_m"],
        surface_reserve_bar=c["surface_reserve_bar"],
        dsd_2x20_reuse_min_bar=c["dsd_2x20_reuse_min_bar"],
        instructor_reuse_min_bar=c["instructor_reuse_min_bar"],
        certified_guest_reuse_min_bar=c["certified_guest_reuse_min_bar"],
        emergency_spares=c["emergency_spares"],
        staff=staff,
        activities=activities,
        assumptions=tuple(a["text"] for a in raw.get("assumptions", []) if not a["confirmed"]),
    )
    _check(rules)
    return rules


def _check(rules: Rules) -> None:
    if not 1 <= rules.site_a_batches < rules.max_batches:
        raise RulesError(f"site_a_batches must be between 1 and {rules.max_batches - 1}, not {rules.site_a_batches}.")
    if rules.dm_tail_mode not in ("always", "conditional"):
        raise RulesError(f"dm_tail_mode must be 'always' or 'conditional', not '{rules.dm_tail_mode}'.")
    for s in rules.staff:
        if s.role not in ROLES:
            raise RulesError(f"Staff member '{s.name}' has unknown role '{s.role}'.")
    for a in rules.activities.values():
        if a.dives not in a.allowed_dives:
            raise RulesError(f"Activity {a.code} default dives {a.dives} is not in allowed_dives {a.allowed_dives}.")
        if any(d > 2 for d in a.allowed_dives):
            raise RulesError(f"Activity {a.code} allows more than 2 dives, which the Site A to Site B rule cannot schedule.")


def load_activity_catalogue(path: Path = DEFAULT_ACTIVITIES) -> dict:
    """Load the full activity catalogue for API exposure."""
    import json
    if not path.exists():
        return {"version": "1.0", "activities": [], "categories": []}
    raw = json.loads(Path(path).read_text())
    return raw
