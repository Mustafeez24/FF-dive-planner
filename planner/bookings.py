import csv
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from planner.rules import Rules

REQUIRED_COLUMNS = {"booking_id", "guest_name", "date", "activity"}
TRUE_VALUES = {"yes", "y", "true", "1"}


@dataclass
class Booking:
    booking_id: str
    guest_name: str
    dive_date: date
    activity: str
    dives: int
    minutes_per_dive: int
    course_day: int | None = None
    amount: Decimal | None = None
    notes: str = ""
    experience: str = ""
    rental_gear: bool = False
    self_geared: bool = False
    email: str = ""
    phone: str = ""

    @property
    def underwater_minutes(self) -> int:
        return self.dives * self.minutes_per_dive

    @property
    def is_multi_dive(self) -> bool:
        return self.dives > 1


@dataclass
class ImportResult:
    bookings: list[Booking] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    line_problems: dict[int, list[str]] = field(default_factory=dict)


def load_bookings(path: Path, rules: Rules, for_date: date) -> ImportResult:
    result = ImportResult()
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            result.problems.append(f"The booking file is missing the columns: {', '.join(sorted(missing))}.")
            return result
        seen_ids: set[str] = set()
        for line_no, row in enumerate(reader, start=2):
            before = len(result.problems)
            booking = _parse_row(row, line_no, rules, result.problems)
            if booking is not None and booking.dive_date == for_date:
                key = f"{booking.booking_id}|{booking.guest_name.lower()}"
                if key in seen_ids:
                    result.problems.append(f"Line {line_no}: guest '{booking.guest_name}' appears twice in booking {booking.booking_id}.")
                else:
                    seen_ids.add(key)
                    result.bookings.append(booking)
            if len(result.problems) > before:
                result.line_problems[line_no] = result.problems[before:]
    return result


def _parse_row(row: dict, line_no: int, rules: Rules, problems: list[str]) -> Booking | None:
    def cell(name: str) -> str:
        return (row.get(name) or "").strip()

    name = cell("guest_name")
    if not name:
        problems.append(f"Line {line_no}: the guest name is empty.")
        return None
    by_upper = {c.upper(): c for c in rules.activities}
    code = by_upper.get(cell("activity").upper())
    activity = rules.activities.get(code) if code else None
    if activity is None:
        problems.append(f"Line {line_no}: '{cell('activity')}' for {name} is not a known activity ({', '.join(rules.activities)}).")
        return None
    try:
        dive_date = date.fromisoformat(cell("date"))
    except ValueError:
        problems.append(f"Line {line_no}: the date '{cell('date')}' for {name} is not in YYYY-MM-DD format.")
        return None
    try:
        dives = int(cell("dives")) if cell("dives") else activity.dives
        minutes = int(cell("minutes_per_dive")) if cell("minutes_per_dive") else activity.minutes_per_dive
        course_day = int(cell("course_day")) if cell("course_day") else None
    except ValueError:
        problems.append(f"Line {line_no}: dives, minutes_per_dive and course_day for {name} must be whole numbers.")
        return None
    if dives not in activity.allowed_dives:
        allowed = " or ".join(str(d) for d in activity.allowed_dives)
        problems.append(f"Line {line_no}: {name} is booked for {dives} dives, but {activity.label} allows {allowed}.")
        return None
    amount = None
    if cell("amount"):
        try:
            amount = Decimal(cell("amount"))
        except InvalidOperation:
            problems.append(f"Line {line_no}: the amount '{cell('amount')}' for {name} is not a number.")
    return Booking(
        booking_id=cell("booking_id"),
        guest_name=name,
        dive_date=dive_date,
        activity=code,
        dives=dives,
        minutes_per_dive=minutes,
        course_day=course_day,
        amount=amount,
        notes=cell("notes"),
        experience=cell("experience").lower(),
        rental_gear=cell("rental_gear").lower() in TRUE_VALUES,
        self_geared=cell("self_geared").lower() in TRUE_VALUES,
        email=cell("email").lower(),
        phone="".join(ch for ch in cell("phone") if ch.isdigit()),
    )
