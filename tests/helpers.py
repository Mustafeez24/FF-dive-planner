from dataclasses import replace
from datetime import date

from planner.bookings import Booking
from planner.rules import Rules, load_rules
from planner.scheduler import Plan, schedule
from planner.staff import REGULAR, StaffMember, regular_staff

DAY = date(2026, 11, 30)
_counter = 0


def rules(**overrides) -> Rules:
    return replace(load_rules(), **overrides)


def guest(activity: str, booking_id: str | None = None, dives: int | None = None, **extra) -> Booking:
    global _counter
    _counter += 1
    r = load_rules()
    a = r.activities[activity]
    return Booking(
        booking_id=booking_id or f"B{_counter}",
        guest_name=f"Guest {_counter}",
        dive_date=DAY,
        activity=activity,
        dives=dives if dives is not None else a.dives,
        minutes_per_dive=a.minutes_per_dive,
        **extra,
    )


def many(n: int, activity: str, **kw) -> list[Booking]:
    return [guest(activity, **kw) for _ in range(n)]


def staff(*members: tuple[str, str]) -> list[StaffMember]:
    return [StaffMember(name, role, REGULAR) for name, role in members]


def plan_for(bookings, r: Rules | None = None, team=None) -> Plan:
    r = r or load_rules()
    return schedule(bookings, r, regular_staff(r) if team is None else team, DAY, attempts=10)
