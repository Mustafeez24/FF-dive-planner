from collections import defaultdict
from dataclasses import dataclass

from planner.bookings import Booking
from planner.rules import Activity, Rules


@dataclass
class Unit:
    """Guests who dive together under one leader for every dive of the day (SOP 1 continuity)."""

    id: str
    activity: Activity
    guests: list[Booking]
    dives: int
    minutes_per_dive: int
    needs_tail: bool

    @property
    def underwater_minutes(self) -> int:
        return self.dives * self.minutes_per_dive


def build_units(bookings: list[Booking], rules: Rules) -> list[Unit]:
    buckets: dict[tuple, list[Booking]] = defaultdict(list)
    for b in bookings:
        course_day = b.course_day if b.activity == "OW" and rules.ow_group_by_course_day else None
        buckets[(b.activity, b.dives, b.minutes_per_dive, course_day or 0)].append(b)

    units: list[Unit] = []
    counters: dict[str, int] = defaultdict(int)
    for key in sorted(buckets):
        code, dives, minutes, _ = key
        activity = rules.activities[code]
        for guests in _pack(buckets[key], activity.max_divers_per_leader):
            counters[code] += 1
            units.append(Unit(
                id=f"{code}-{counters[code]}",
                activity=activity,
                guests=guests,
                dives=dives,
                minutes_per_dive=minutes,
                needs_tail=_needs_tail(guests, activity, rules),
            ))
    return units


def _pack(guests: list[Booking], capacity: int) -> list[list[Booking]]:
    by_booking: dict[str, list[Booking]] = defaultdict(list)
    for g in guests:
        by_booking[g.booking_id].append(g)
    parties = sorted(by_booking.values(), key=lambda p: (-len(p), p[0].booking_id))

    groups: list[list[Booking]] = []
    for party in parties:
        while len(party) > capacity:
            groups.append(party[:capacity])
            party = party[capacity:]
        target = next((g for g in groups if len(g) + len(party) <= capacity), None)
        if target is None:
            groups.append(list(party))
        else:
            target.extend(party)
    return groups


def _needs_tail(guests: list[Booking], activity: Activity, rules: Rules) -> bool:
    if not activity.dm_tail_applies or len(guests) < rules.dm_tail_fun_group_size:
        return False
    if rules.dm_tail_mode == "always":
        return True
    experience = {g.experience for g in guests}
    return "" in experience or len(experience) > 1 or any(g.rental_gear for g in guests)
