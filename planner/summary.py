from collections import Counter
from dataclasses import dataclass
from decimal import Decimal

from planner.bookings import Booking


@dataclass
class DaySummary:
    total_guests: int
    guests_by_activity: dict[str, int]
    underwater_minutes_by_activity: dict[str, int]
    total_underwater_minutes: int
    multi_dive_guests: list[str]
    total_booking_value: Decimal
    bookings_without_amount: list[str]


def summarise(bookings: list[Booking]) -> DaySummary:
    guests = Counter(b.activity for b in bookings)
    minutes: Counter[str] = Counter()
    for b in bookings:
        minutes[b.activity] += b.underwater_minutes
    return DaySummary(
        total_guests=len(bookings),
        guests_by_activity=dict(guests),
        underwater_minutes_by_activity=dict(minutes),
        total_underwater_minutes=sum(minutes.values()),
        multi_dive_guests=[b.guest_name for b in bookings if b.is_multi_dive],
        total_booking_value=sum((b.amount for b in bookings if b.amount is not None), Decimal(0)),
        bookings_without_amount=[b.guest_name for b in bookings if b.amount is None],
    )
