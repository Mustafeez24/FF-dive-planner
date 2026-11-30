"""Runs the existing planner engine and converts its output to API models. No planning rules live here."""

import csv
import json
import os
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

from api.errors import ApiError
from api.schemas.bookings import BookingPreview, BookingRow, PreviewSummary
from api.schemas.plans import (
    ActivityBreakdown,
    Batch,
    BatchLogistics,
    GroupInBatch,
    Logistics,
    PlanOut,
    PlanSummary,
    ReuseThresholds,
    StaffAssignment,
    StaffGroupRef,
    Unscheduled,
    Validation,
    ValidationCheck,
)
from api.services.reports import FORMATS
from api.services.store import new_id, now
from planner.bookings import ImportResult, load_bookings
from planner.logistics import compute_logistics
from planner.report import render, safety_checklist
from planner.rules import DIVEMASTER, FUN_DIVE_STAFF, INSTRUCTOR, Rules
from planner.scheduler import Plan, schedule
from planner.staff import ADDITIONAL, FREELANCER, REGULAR, StaffMember, load_additional_staff, regular_staff
from planner.validator import MANDATORY, mandatory_passed, validate

REQUIRED = ["booking_id", "guest_name", "date", "activity"]
OPTIONAL = ["dives", "minutes_per_dive", "course_day", "amount", "notes", "experience", "rental_gear",
            "self_geared", "email", "phone"]
KIND_ORDER = {REGULAR: 0, ADDITIONAL: 1, FREELANCER: 2}

MANUAL_SOURCE_NAME = "manual entry"


def _header(path: Path) -> list[str]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [c.strip() for c in (next(csv.reader(f), None) or [])]


def _raw_rows(path: Path) -> list[tuple[int, dict]]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [(n, row) for n, row in enumerate(csv.DictReader(f), start=2)]


def preview_bookings(path: Path, file_name: str, dive_date: date, rules: Rules) -> BookingPreview:
    columns = _header(path)
    missing = [c for c in REQUIRED if c not in columns]
    result = load_bookings(path, rules, dive_date)
    raw = _raw_rows(path)

    file_problems = [p for p in result.problems if not p.startswith("Line ")]
    if not raw:
        file_problems.append("The booking file has no booking rows.")

    rows: list[BookingRow] = []
    dates: set[str] = set()
    for line, row in raw:
        def cell(key: str) -> str:
            return (row.get(key) or "").strip()

        problems = list(result.line_problems.get(line, []))
        if missing:
            problems = ["Required columns are missing from the file."]
        if problems:
            status = "invalid"
        else:
            dates.add(cell("date"))
            status = "valid" if cell("date") == dive_date.isoformat() else "other_date"
        rows.append(BookingRow(
            line=line,
            booking_id=cell("booking_id"),
            guest_name=cell("guest_name"),
            date=cell("date"),
            activity=cell("activity"),
            dives=cell("dives"),
            minutes_per_dive=cell("minutes_per_dive"),
            course_day=cell("course_day"),
            amount=cell("amount"),
            notes=cell("notes"),
            experience=cell("experience"),
            rental_gear=cell("rental_gear"),
            self_geared=cell("self_geared"),
            status=status,
            problems=problems,
            missing_amount=not cell("amount"),
        ))

    return BookingPreview(
        file_name=file_name,
        dive_date=dive_date,
        columns=columns,
        required_columns=REQUIRED,
        optional_columns=OPTIONAL,
        missing_required_columns=missing,
        file_problems=file_problems,
        dates_found=sorted(dates),
        rows=rows,
        summary=PreviewSummary(
            total_rows=len(rows),
            valid_for_date=sum(1 for r in rows if r.status == "valid"),
            invalid=sum(1 for r in rows if r.status == "invalid"),
            other_dates=sum(1 for r in rows if r.status == "other_date"),
            bookings_for_date=len({b.booking_id for b in result.bookings}),
            guests_for_date=len(result.bookings),
            underwater_minutes_for_date=sum(b.underwater_minutes for b in result.bookings),
        ),
        can_generate=not missing and bool(result.bookings),
    )


def _additional_staff(records: list[dict]) -> list[StaffMember]:
    if not records:
        return []
    fd, name = tempfile.mkstemp(prefix="ff-staff-", suffix=".csv")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["name", "role", "low_air_consumption"])
            for r in records:
                writer.writerow([r["name"], r["role"], "yes" if r["low_air_consumption"] else "no"])
        return load_additional_staff(Path(name))
    except ValueError as e:
        raise ApiError(422, "The selected additional staff could not be loaded.", [str(e)]) from e
    finally:
        os.unlink(name)


def generate_plan(path: Path, dive_date: date, rules: Rules, source: str, source_name: str,
                  extra_staff: list[dict]) -> tuple[PlanOut, str]:
    if missing := [c for c in REQUIRED if c not in _header(path)]:
        raise ApiError(422, "The booking file is missing required columns.", [", ".join(missing)])
    result = load_bookings(path, rules, dive_date)
    if not result.bookings:
        raise ApiError(422, f"There are no valid bookings for {dive_date.isoformat()} in this file.",
                       result.problems)

    staff = regular_staff(rules) + _additional_staff(extra_staff)
    names = [s.name.lower() for s in staff]
    if len(names) != len(set(names)):
        raise ApiError(422, "Two staff members share the same name. Rename one before generating the plan.")

    plan = schedule(result.bookings, rules, staff, dive_date)
    checks = validate(plan, result.bookings)
    logistics = compute_logistics(plan)
    markdown = render(plan, result.bookings, logistics, checks, result.problems)
    if source == "sample":
        title, _, rest = markdown.partition("\n")
        markdown = f"{title}\n\n> Source: **sample data**, not real bookings.\n{rest}"
    return _to_model(plan, result, rules, checks, logistics, source, source_name), markdown


def _to_model(plan: Plan, result: ImportResult, rules: Rules, checks, logistics, source: str,
              source_name: str) -> PlanOut:
    working = plan.working_staff()
    roles = Counter(s.role for s in working)
    freelance = Counter(s.role for s in plan.freelancers())
    mandatory_ok = mandatory_passed(checks)

    batches = []
    for number in range(1, rules.max_batches + 1):
        groups = []
        for a in sorted(plan.assignments, key=lambda a: a.unit.id):
            if number not in a.batches:
                continue
            groups.append(GroupInBatch(
                group_id=a.unit.id,
                activity_code=a.unit.activity.code,
                activity_label=a.unit.activity.label,
                dive_number=sorted(a.batches).index(number) + 1,
                total_dives=len(a.batches),
                guests=[g.guest_name for g in a.unit.guests],
                guest_count=len(a.unit.guests),
                leader=a.leader,
                tail=a.tail,
                minutes=a.unit.minutes_per_dive,
            ))
        batches.append(Batch(
            number=number,
            site=rules.site(number),
            groups=groups,
            guest_count=sum(g.guest_count for g in groups),
            staff_in_water=sum(1 + (1 if g.tail else 0) for g in groups),
        ))

    staff = []
    for member in sorted(plan.staff.values(), key=lambda s: (KIND_ORDER[s.kind], s.name)):
        rows = plan.in_water(member.name)
        staff.append(StaffAssignment(
            name=member.name,
            role=member.role,
            kind=member.kind,
            role_confirmed=member.role_confirmed,
            batches=sorted({b for b, _, _ in rows}),
            underwater_minutes=plan.underwater_minutes(member.name),
            minutes_cap=rules.target_minutes,
            groups=[StaffGroupRef(group_id=gid, as_tail=tail)
                    for gid, tail in sorted({(a.unit.id, slot == "tail") for _, a, slot in rows})],
        ))

    activities: dict[tuple, list] = {}
    for b in result.bookings:
        activities.setdefault((b.activity, b.dives, b.minutes_per_dive), []).append(b)

    return PlanOut(
        id=new_id(),
        created_at=now(),
        dive_date=plan.dive_date,
        source=source,
        source_name=source_name,
        approved=mandatory_ok,
        summary=PlanSummary(
            total_bookings=len({b.booking_id for b in result.bookings}),
            total_guests=len(result.bookings),
            total_underwater_minutes=sum(b.underwater_minutes for b in result.bookings),
            batches_used=len(plan.batches_used()),
            max_batches=rules.max_batches,
            instructors_required=roles[INSTRUCTOR],
            divemasters_required=roles[DIVEMASTER],
            fun_dive_staff_required=roles[FUN_DIVE_STAFF],
            freelancers_required=len(plan.freelancers()),
            freelance_instructors=freelance[INSTRUCTOR],
            freelance_divemasters=freelance[DIVEMASTER],
            guests_not_scheduled=sum(len(u.guests) for u, _ in plan.unscheduled),
        ),
        activities=[
            ActivityBreakdown(
                activity_code=code,
                activity_label=rules.activities[code].label,
                guests=len(rows),
                dives=dives,
                minutes_per_dive=minutes,
                duration_confirmed=rules.activities[code].duration_confirmed,
                guest_minutes=sum(r.underwater_minutes for r in rows),
            )
            for (code, dives, minutes), rows in sorted(activities.items())
        ],
        batches=batches,
        unscheduled=[
            Unscheduled(group_id=u.id, activity_label=u.activity.label, guests=[g.guest_name for g in u.guests],
                        reason=reason)
            for u, reason in plan.unscheduled
        ],
        staff=staff,
        validation=Validation(
            mandatory_passed=mandatory_ok,
            mandatory_failed=sum(1 for c in checks if c.level == MANDATORY and not c.passed),
            advisory_warnings=sum(1 for c in checks if c.level != MANDATORY and not c.passed),
            checks=[ValidationCheck(rule=c.rule, sop=c.sop, level=c.level, passed=c.passed, problems=c.problems)
                    for c in checks],
        ),
        logistics=Logistics(
            batches=[BatchLogistics(batch=b.batch, site=b.site, guests=b.guests, staff_in_water=b.staff_in_water,
                                    guest_cylinders=b.guest_cylinders, staff_cylinders=b.staff_cylinders,
                                    reuse_dependent=b.reuse_dependent, cylinders=b.cylinders)
                     for b in logistics.batches],
            guest_cylinders=sum(b.guest_cylinders for b in logistics.batches),
            staff_cylinders=sum(b.staff_cylinders for b in logistics.batches),
            routine_cylinders=logistics.routine_cylinders,
            emergency_spares=logistics.emergency_spares,
            full_cylinders_needed=logistics.full_cylinders_needed,
            contingency_cylinders=logistics.contingency_cylinders,
            possible_savings=logistics.possible_savings,
            reuse_thresholds=ReuseThresholds(
                dsd_2x20_min_bar=rules.dsd_2x20_reuse_min_bar,
                instructor_min_bar=rules.instructor_reuse_min_bar,
                certified_guest_min_bar=rules.certified_guest_reuse_min_bar,
                surface_reserve_bar=rules.surface_reserve_bar,
                max_depth_m=rules.max_depth_m,
            ),
            dedicated_gear_sets=logistics.dedicated_gear_sets,
            dsd_shared_pool_size=logistics.dsd_shared_pool_size,
            dsd_sanitisations=logistics.dsd_sanitisations,
            self_geared=logistics.self_geared,
            spare_weight_belts=logistics.spare_weight_belts,
        ),
        safety_checklist=safety_checklist(rules),
        booking_problems=result.problems,
        unconfirmed=rules.unconfirmed(),
        report_formats=list(FORMATS),
    )


def _manual_entries_to_csv(entries: list[dict], dive_date: date, rules: Rules) -> Path:
    """Convert manual entries to a temporary CSV file for the planner."""
    fd, name = tempfile.mkstemp(prefix="ff-manual-", suffix=".csv")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(REQUIRED + OPTIONAL)
            guest_counter = 1
            for entry in entries:
                activity_code = entry.get("activityCode")
                guest_count = entry.get("guestCount", 1)
                course_day = entry.get("courseDay")
                
                # Get activity details from rules to fill in defaults
                activity = rules.activities.get(activity_code)
                if not activity:
                    raise ApiError(422, f"Unknown activity code: {activity_code}", [activity_code])
                
                dives = activity.dives
                minutes_per_dive = activity.minutes_per_dive
                
                for i in range(guest_count):
                    booking_id = f"MANUAL-{guest_counter}"
                    guest_name = f"Guest {guest_counter}"
                    writer.writerow([
                        booking_id,
                        guest_name,
                        dive_date.isoformat(),
                        activity_code,
                        dives,
                        minutes_per_dive,
                        course_day if course_day else "",
                        "",  # amount
                        "",  # notes
                        "",  # experience
                        "",  # rental_gear
                        "",  # self_geared
                        "",  # email
                        "",  # phone
                    ])
                    guest_counter += 1
        return Path(name)
    except Exception:
        os.unlink(name)
        raise


def generate_plan_from_manual(entries: list[dict], dive_date: date, rules: Rules,
                              extra_staff: list[dict]) -> tuple[PlanOut, str]:
    """Generate a plan from manual activity entries."""
    if not entries:
        raise ApiError(422, "No manual entries provided.")
    
    # Convert manual entries to CSV
    csv_path = _manual_entries_to_csv(entries, dive_date, rules)
    try:
        result = load_bookings(csv_path, rules, dive_date)
        if not result.bookings:
            raise ApiError(422, f"No valid bookings generated from manual entries for {dive_date.isoformat()}.",
                           result.problems)
        
        staff = regular_staff(rules) + _additional_staff(extra_staff)
        names = [s.name.lower() for s in staff]
        if len(names) != len(set(names)):
            raise ApiError(422, "Two staff members share the same name. Rename one before generating the plan.")
        
        plan = schedule(result.bookings, rules, staff, dive_date)
        checks = validate(plan, result.bookings)
        logistics = compute_logistics(plan)
        markdown = render(plan, result.bookings, logistics, checks, result.problems)
        markdown = f"{markdown}\n\n> Source: **manual entry**, not a CSV upload.\n"
        return _to_model(plan, result, rules, checks, logistics, "manual", MANUAL_SOURCE_NAME), markdown
    finally:
        os.unlink(csv_path)

