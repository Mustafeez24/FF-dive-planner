"""Load activity catalogue from JSON configuration."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_ACTIVITIES = Path(__file__).resolve().parent.parent / "config" / "activities.json"


@dataclass(frozen=True)
class ActivityConfig:
    """Full activity configuration from the catalogue."""
    code: str
    name: str
    category: str
    description: str
    guests_per_booking: int
    dive_duration_minutes: int
    number_of_dives: int
    course_days: int
    course_stage: int | None
    instructor_required: bool
    divemaster_required: bool
    fun_dive_staff_required: bool
    classification: str
    requires_boat: bool
    planner_participation: bool
    configuration_status: str
    source_url: str
    price_inr: int
    duration_hours: float
    max_depth_m: int
    min_age: int
    swim_test_required: bool
    certification: bool
    agency: str
    notes: str


def load_activity_configs(path: Path = DEFAULT_ACTIVITIES) -> dict[str, ActivityConfig]:
    """Load all activity configurations from the JSON file."""
    raw = json.loads(Path(path).read_text())
    configs = {}
    for a in raw["activities"]:
        configs[a["code"]] = ActivityConfig(
            code=a["code"],
            name=a["name"],
            category=a["category"],
            description=a["description"],
            guests_per_booking=a["guests_per_booking"],
            dive_duration_minutes=a["dive_duration_minutes"],
            number_of_dives=a["number_of_dives"],
            course_days=a["course_days"],
            course_stage=a["course_stage"],
            instructor_required=a["instructor_required"],
            divemaster_required=a["divemaster_required"],
            fun_dive_staff_required=a["fun_dive_staff_required"],
            classification=a["classification"],
            requires_boat=a["requires_boat"],
            planner_participation=a["planner_participation"],
            configuration_status=a["configuration_status"],
            source_url=a["source_url"],
            price_inr=a["price_inr"],
            duration_hours=a["duration_hours"],
            max_depth_m=a["max_depth_m"],
            min_age=a["min_age"],
            swim_test_required=a["swim_test_required"],
            certification=a["certification"],
            agency=a["agency"],
            notes=a["notes"],
        )
    return configs


def get_categories(path: Path = DEFAULT_ACTIVITIES) -> list[str]:
    """Get list of activity categories."""
    raw = json.loads(Path(path).read_text())
    return raw["categories"]


def get_activities_for_planner(configs: dict[str, ActivityConfig]) -> dict[str, dict[str, Any]]:
    """Convert activity configs to the format expected by the planner's rules.toml activities section.
    
    Only includes activities that participate in daily planning and are configured.
    """
    result = {}
    for code, config in configs.items():
        if not config.planner_participation:
            continue
        if config.configuration_status != "configured":
            continue
        
        # Determine allowed dives based on the activity
        if config.number_of_dives == 0:
            allowed_dives = [0]
        else:
            allowed_dives = [config.number_of_dives]
        
        # Determine leader roles
        leader_roles = []
        if config.instructor_required:
            leader_roles.append("INSTRUCTOR")
        if config.divemaster_required:
            leader_roles.append("DIVEMASTER")
        if config.fun_dive_staff_required:
            leader_roles.append("FUN_DIVE_STAFF")
        if not leader_roles:
            leader_roles = ["INSTRUCTOR"]  # default fallback
        
        # Determine max divers per leader
        if config.classification == "course" and config.course_stage is not None:
            max_divers = 1 if config.course_stage <= 2 else 3
        elif config.classification == "ocean" and config.number_of_dives > 0:
            max_divers = 3
        else:
            max_divers = 1
        
        # Determine other properties
        certified = config.certification and config.classification != "course"
        dsd = config.classification == "ocean" and not config.certification and config.course_days == 0
        dedicated_gear = config.classification in ("course", "ocean") and not dsd
        dm_tail_applies = config.fun_dive_staff_required and config.classification == "ocean"
        one_cylinder_for_all_dives = config.number_of_dives > 1 and config.dive_duration_minutes == 20
        
        result[code] = {
            "label": config.name,
            "allowed_dives": allowed_dives,
            "dives": config.number_of_dives,
            "minutes_per_dive": config.dive_duration_minutes if config.dive_duration_minutes > 0 else 40,
            "duration_confirmed": config.configuration_status == "configured",
            "leader_roles": leader_roles,
            "max_divers_per_leader": max_divers,
            "certified": certified,
            "dsd": dsd,
            "dedicated_gear": dedicated_gear,
            "dm_tail_applies": dm_tail_applies,
            "one_cylinder_for_all_dives": one_cylinder_for_all_dives,
        }
    return result