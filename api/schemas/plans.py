from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

Source = Literal["upload", "sample", "manual"]


class PlanSummary(BaseModel):
    total_bookings: int
    total_guests: int
    total_underwater_minutes: int
    batches_used: int
    max_batches: int
    instructors_required: int
    divemasters_required: int
    fun_dive_staff_required: int
    freelancers_required: int
    freelance_instructors: int
    freelance_divemasters: int
    guests_not_scheduled: int


class GroupInBatch(BaseModel):
    group_id: str
    activity_code: str
    activity_label: str
    dive_number: int
    total_dives: int
    guests: list[str]
    guest_count: int
    leader: str
    tail: str | None
    minutes: int


class Batch(BaseModel):
    number: int
    site: str
    groups: list[GroupInBatch]
    guest_count: int
    staff_in_water: int


class Unscheduled(BaseModel):
    group_id: str
    activity_label: str
    guests: list[str]
    reason: str


class StaffGroupRef(BaseModel):
    group_id: str
    as_tail: bool


class StaffAssignment(BaseModel):
    name: str
    role: str
    kind: str
    role_confirmed: bool
    batches: list[int]
    underwater_minutes: int
    minutes_cap: int
    groups: list[StaffGroupRef]


class ValidationCheck(BaseModel):
    rule: str
    sop: str
    level: Literal["mandatory", "advisory"]
    passed: bool
    problems: list[str]


class Validation(BaseModel):
    mandatory_passed: bool
    mandatory_failed: int
    advisory_warnings: int
    checks: list[ValidationCheck]


class BatchLogistics(BaseModel):
    batch: int
    site: str
    guests: int
    staff_in_water: int
    guest_cylinders: int
    staff_cylinders: int
    reuse_dependent: int
    cylinders: int


class ReuseThresholds(BaseModel):
    dsd_2x20_min_bar: int
    instructor_min_bar: int
    certified_guest_min_bar: int
    surface_reserve_bar: int
    max_depth_m: int


class Logistics(BaseModel):
    batches: list[BatchLogistics]
    guest_cylinders: int
    staff_cylinders: int
    routine_cylinders: int
    emergency_spares: int
    full_cylinders_needed: int
    contingency_cylinders: int
    possible_savings: list[str]
    reuse_thresholds: ReuseThresholds
    dedicated_gear_sets: list[str]
    dsd_shared_pool_size: int
    dsd_sanitisations: int
    self_geared: list[str]
    spare_weight_belts: int


class ActivityBreakdown(BaseModel):
    activity_code: str
    activity_label: str
    guests: int
    dives: int
    minutes_per_dive: int
    duration_confirmed: bool
    guest_minutes: int


class PlanListItem(BaseModel):
    id: str
    created_at: datetime
    dive_date: date
    source: Source
    source_name: str
    approved: bool
    total_guests: int
    batches_used: int
    freelancers_required: int
    guests_not_scheduled: int


class PlanList(BaseModel):
    items: list[PlanListItem]
    total: int


class PlanOut(BaseModel):
    id: str
    created_at: datetime
    dive_date: date
    source: Source
    source_name: str
    approved: bool
    summary: PlanSummary
    activities: list[ActivityBreakdown]
    batches: list[Batch]
    unscheduled: list[Unscheduled]
    staff: list[StaffAssignment]
    validation: Validation
    logistics: Logistics
    safety_checklist: list[str]
    booking_problems: list[str]
    unconfirmed: list[str]
    report_formats: list[str]


class Report(BaseModel):
    plan_id: str
    dive_date: date
    file_name: str
    markdown: str
    formats: list[str]
