from typing import Any
from pydantic import BaseModel


class ActivityConfig(BaseModel):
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


class ActivityCatalogue(BaseModel):
    version: str
    source: str
    activities: list[ActivityConfig]
    categories: list[str]