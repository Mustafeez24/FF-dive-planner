import argparse
from datetime import date, timedelta
from pathlib import Path

from planner.bookings import load_bookings
from planner.finance import AMOUNT_NOT_PROVIDED, DEFAULT_FINANCE, load_finance, load_payments, reconcile, render_reconciliation
from planner.logistics import compute_logistics
from planner.report import render
from planner.rules import DEFAULT_RULES, load_rules
from planner.scheduler import schedule
from planner.staff import load_additional_staff, regular_staff
from planner.summary import summarise
from planner.validator import mandatory_passed, validate


def main() -> int:
    parser = argparse.ArgumentParser(description="FlyingFish daily dive planner")
    parser.add_argument("command", choices=["summary", "plan", "reconcile"])
    parser.add_argument("bookings", type=Path, help="CSV export of bookings")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today() + timedelta(days=1),
                        help="dive date, YYYY-MM-DD (default: tomorrow)")
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    parser.add_argument("--staff", type=Path, help="CSV of additional staff: name, role, low_air_consumption")
    parser.add_argument("--payments", type=Path, help="Razorpay payments CSV export")
    parser.add_argument("--finance", type=Path, default=DEFAULT_FINANCE)
    parser.add_argument("--out", type=Path, help="write the report as Markdown to this file")
    args = parser.parse_args()

    rules = load_rules(args.rules)
    result = load_bookings(args.bookings, rules, args.date)

    if args.command == "summary":
        _print_summary(result, rules, args.date)
        return 1 if result.problems else 0

    finance_text = ""
    if args.payments:
        cfg = load_finance(args.finance)
        rec = reconcile(result.bookings, load_payments(args.payments, cfg), cfg)
        finance_text = render_reconciliation(rec, cfg.gst_rate)
    elif args.command == "reconcile":
        parser.error("reconcile needs --payments with a Razorpay CSV export.")

    if args.command == "reconcile":
        _write(f"# Payment reconciliation: {args.date:%A %d %B %Y}\n\n" + finance_text, args.out)
        return 0

    staff = regular_staff(rules) + (load_additional_staff(args.staff) if args.staff else [])
    plan = schedule(result.bookings, rules, staff, args.date)
    checks = validate(plan, result.bookings)
    text = render(plan, result.bookings, compute_logistics(plan), checks, result.problems)
    if finance_text:
        text = text.replace("## Safety checklist", finance_text + "\n## Safety checklist", 1)
    _write(text, args.out)
    return 0 if mandatory_passed(checks) else 1


def _write(text: str, out: Path | None) -> None:
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        print(f"Report written to {out}")
    else:
        print(text)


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
        print(f"{AMOUNT_NOT_PROVIDED}: {', '.join(s.bookings_without_amount)}")
    if result.problems:
        print("\nProblems to fix in the booking file:")
        for p in result.problems:
            print(f"  - {p}")


if __name__ == "__main__":
    raise SystemExit(main())
