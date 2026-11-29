import argparse
from datetime import date, timedelta
from pathlib import Path

from planner.bookings import load_bookings
from planner.logistics import compute_logistics
from planner.report import render
from planner.rules import DEFAULT_RULES, load_rules
from planner.scheduler import schedule
from planner.staff import load_additional_staff, regular_staff
from planner.summary import summarise
from planner.validator import mandatory_passed, validate


def main() -> int:
    parser = argparse.ArgumentParser(description="FlyingFish daily dive planner")
    parser.add_argument("command", choices=["summary", "plan"])
    parser.add_argument("bookings", type=Path, help="CSV export of bookings")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today() + timedelta(days=1),
                        help="dive date, YYYY-MM-DD (default: tomorrow)")
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    parser.add_argument("--staff", type=Path, help="CSV of additional staff: name, role, low_air_consumption")
    parser.add_argument("--out", type=Path, help="write the plan as Markdown to this file")
    args = parser.parse_args()

    rules = load_rules(args.rules)
    result = load_bookings(args.bookings, rules, args.date)

    if args.command == "summary":
        _print_summary(result, rules, args.date)
        return 1 if result.problems else 0

    staff = regular_staff(rules) + (load_additional_staff(args.staff) if args.staff else [])
    plan = schedule(result.bookings, rules, staff, args.date)
    checks = validate(plan, result.bookings)
    text = render(plan, result.bookings, compute_logistics(plan), checks, result.problems)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
        print(f"Plan written to {args.out}")
    else:
        print(text)
    return 0 if mandatory_passed(checks) else 1


def _print_summary(result, rules, for_date) -> None:
    s = summarise(result.bookings)
    print(f"Bookings for {for_date:%A %d %B %Y}")
    print(f"Total guests: {s.total_guests}")
    for code, count in sorted(s.guests_by_activity.items()):
        print(f"  {rules.activities[code].label:<30} {count:>3} guests  {s.underwater_minutes_by_activity[code]:>5} guest-minutes underwater")
    print(f"Total guest underwater minutes: {s.total_underwater_minutes}")
    print(f"Multi-dive guests (need the same instructor): {', '.join(s.multi_dive_guests) or 'none'}")
    print(f"Total booking value (before GST): ₹{s.total_booking_value:,.2f}")
    if s.bookings_without_amount:
        print(f"No amount on file for: {', '.join(s.bookings_without_amount)}")
    if result.problems:
        print("\nProblems to fix in the booking file:")
        for p in result.problems:
            print(f"  - {p}")


if __name__ == "__main__":
    raise SystemExit(main())
