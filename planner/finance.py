import csv
import re
import tomllib
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from planner.bookings import Booking

DEFAULT_FINANCE = Path(__file__).resolve().parent.parent / "config" / "finance.toml"
PAISE = Decimal("0.01")
ZERO = Decimal("0")

MATCH_BOOKING_ID = "booking ID"
MATCH_CONTACT = "email/phone"
MATCH_NAME_AMOUNT = "guest name and amount"
MATCH_NAME = "guest name only"
CONFIDENT_MATCHES = (MATCH_BOOKING_ID, MATCH_CONTACT)


@dataclass(frozen=True)
class FinanceConfig:
    gst_rate: Decimal
    amounts_include_gst: bool
    columns_confirmed: bool
    amount_unit: str
    collected_statuses: tuple[str, ...]
    pending_statuses: tuple[str, ...]
    failed_statuses: tuple[str, ...]
    refunded_statuses: tuple[str, ...]
    columns: dict[str, str]

    def unconfirmed(self) -> list[str]:
        if self.columns_confirmed:
            return []
        return ["Razorpay column names and amount unit follow Razorpay's standard payments report and have "
                "not been checked against a real FlyingFish export."]


def load_finance(path: Path = DEFAULT_FINANCE) -> FinanceConfig:
    raw = tomllib.loads(Path(path).read_text())
    rp = raw["razorpay"]
    if rp["amount_unit"] not in ("rupees", "paise"):
        raise ValueError(f"amount_unit must be 'rupees' or 'paise', not '{rp['amount_unit']}'.")
    return FinanceConfig(
        gst_rate=Decimal(raw["gst"]["rate_percent"]) / 100,
        amounts_include_gst=raw["gst"]["amounts_include_gst"],
        columns_confirmed=rp["columns_confirmed"],
        amount_unit=rp["amount_unit"],
        collected_statuses=tuple(rp["collected_statuses"]),
        pending_statuses=tuple(rp["pending_statuses"]),
        failed_statuses=tuple(rp["failed_statuses"]),
        refunded_statuses=tuple(rp["refunded_statuses"]),
        columns=dict(rp["columns"]),
    )


@dataclass
class Payment:
    id: str
    amount: Decimal
    status: str
    amount_refunded: Decimal = ZERO
    email: str = ""
    contact: str = ""
    text: str = ""
    created_at: str = ""
    status_kind: str = ""

    @property
    def net(self) -> Decimal:
        return max(self.amount - self.amount_refunded, ZERO)


@dataclass
class PaymentImport:
    payments: list[Payment] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    duplicate_rows: list[str] = field(default_factory=list)


def load_payments(path: Path, cfg: FinanceConfig) -> PaymentImport:
    result = PaymentImport()
    col = cfg.columns
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = {col["id"], col["amount"], col["status"]} - set(reader.fieldnames or [])
        if missing:
            result.problems.append(f"The Razorpay file is missing the columns: {', '.join(sorted(missing))}.")
            return result
        seen: set[str] = set()
        for line_no, row in enumerate(reader, start=2):
            def cell(key: str) -> str:
                return (row.get(col.get(key, ""), "") or "").strip()

            pid = cell("id")
            if not pid:
                result.problems.append(f"Razorpay line {line_no}: the payment ID is empty.")
                continue
            if pid in seen:
                result.duplicate_rows.append(pid)
                continue
            try:
                amount = _money(cell("amount"), cfg)
                refunded = _money(cell("amount_refunded"), cfg) if cell("amount_refunded") else ZERO
            except InvalidOperation:
                result.problems.append(f"Razorpay line {line_no}: payment {pid} has an amount that is not a number.")
                continue
            seen.add(pid)
            result.payments.append(Payment(
                id=pid,
                amount=amount,
                status=cell("status").lower(),
                amount_refunded=refunded,
                email=cell("email").lower(),
                contact=_digits(cell("contact")),
                text=" ".join(cell(k) for k in ("notes", "description", "order_receipt")),
                created_at=cell("created_at"),
            ))
    return result


AMOUNT_NOT_PROVIDED = "Amount not provided – confirm at arrival"


@dataclass
class BookingAccount:
    booking_id: str
    guests: list[str]
    base: Decimal | None
    gst: Decimal | None
    payable: Decimal | None
    payments: list[tuple[Payment, str]] = field(default_factory=list)

    @property
    def confirmed_received(self) -> Decimal:
        return sum((p.net for p, how in self.payments if how in CONFIDENT_MATCHES and p.status_kind == "collected"),
                   ZERO)

    @property
    def counted(self) -> Decimal:
        if self.payable is None:
            return ZERO
        return min(self.confirmed_received, self.payable)

    @property
    def outstanding(self) -> Decimal | None:
        return None if self.payable is None else self.payable - self.counted

    @property
    def overpaid(self) -> Decimal:
        return ZERO if self.payable is None else max(self.confirmed_received - self.payable, ZERO)

    @property
    def received_without_amount(self) -> Decimal:
        return self.confirmed_received if self.payable is None else ZERO

    @property
    def unconfirmed_matches(self) -> list[tuple[Payment, str]]:
        return [(p, how) for p, how in self.payments if how not in CONFIDENT_MATCHES and p.status_kind == "collected"]

    @property
    def unconfirmed_amount(self) -> Decimal:
        return sum((p.net for p, _ in self.unconfirmed_matches), ZERO)

    @property
    def under_review(self) -> Decimal:
        return self.overpaid + self.unconfirmed_amount + self.received_without_amount

    @property
    def status(self) -> str:
        if self.payable is None:
            status = AMOUNT_NOT_PROVIDED
        elif self.overpaid > 0:
            status = "OVERPAID"
        elif self.outstanding == 0:
            status = "PAID"
        else:
            status = "PARTIAL" if self.counted > 0 else "UNPAID"
        if self.unconfirmed_matches:
            status += ", payment to confirm"
        return status


@dataclass
class Reconciliation:
    """Confirmed collections and outstanding amounts add up to total payable; discrepancies sit outside both."""

    accounts: list[BookingAccount]
    unlinked: list[Payment]
    duplicate_rows: list[str]
    problems: list[str]
    unconfirmed: list[str]

    def _sum(self, attr: str) -> Decimal:
        return sum((getattr(a, attr) for a in self.accounts if getattr(a, attr) is not None), ZERO)

    @property
    def total_base(self) -> Decimal:
        return self._sum("base")

    @property
    def total_gst(self) -> Decimal:
        return self._sum("gst")

    @property
    def total_payable(self) -> Decimal:
        return self._sum("payable")

    @property
    def collected(self) -> Decimal:
        return self._sum("counted")

    @property
    def outstanding(self) -> Decimal:
        return self._sum("outstanding")

    @property
    def overpaid(self) -> Decimal:
        return self._sum("overpaid")

    @property
    def unconfirmed_matches(self) -> Decimal:
        return self._sum("unconfirmed_amount")

    @property
    def received_without_amount(self) -> Decimal:
        return self._sum("received_without_amount")

    @property
    def discrepancy(self) -> Decimal:
        return self.overpaid + self.unconfirmed_matches + self.received_without_amount

    @property
    def unlinked_received(self) -> Decimal:
        return sum((p.net for p in self.unlinked if p.status_kind == "collected"), ZERO)

    def unpriced(self) -> list[BookingAccount]:
        return [a for a in self.accounts if a.payable is None]

    def payments_by_kind(self, kind: str) -> list[tuple[str, Payment]]:
        return [(a.booking_id, p) for a in self.accounts for p, _ in a.payments if p.status_kind == kind]


def reconcile(bookings: list[Booking], payments: PaymentImport, cfg: FinanceConfig) -> Reconciliation:
    by_booking: dict[str, list[Booking]] = defaultdict(list)
    for b in bookings:
        by_booking[b.booking_id].append(b)

    accounts = {bid: _account(bid, rows, cfg) for bid, rows in by_booking.items()}
    problems = list(payments.problems)
    unlinked: list[Payment] = []
    for p in payments.payments:
        p.status_kind = _kind(p, cfg)
        if p.status_kind == "unknown":
            problems.append(f"Payment {p.id} has an unknown status '{p.status}' and is not counted.")
        match = _match(p, by_booking, accounts)
        if match is None:
            unlinked.append(p)
        else:
            accounts[match[0]].payments.append((p, match[1]))
    return Reconciliation(
        accounts=[accounts[k] for k in sorted(accounts)],
        unlinked=unlinked,
        duplicate_rows=payments.duplicate_rows,
        problems=problems,
        unconfirmed=cfg.unconfirmed(),
    )


def _account(booking_id: str, rows: list[Booking], cfg: FinanceConfig) -> BookingAccount:
    guests = [r.guest_name for r in rows]
    if any(r.amount is None for r in rows):
        return BookingAccount(booking_id, guests, None, None, None)
    amount = sum((r.amount for r in rows), ZERO)
    if cfg.amounts_include_gst:
        payable = amount.quantize(PAISE, ROUND_HALF_UP)
        base = (amount / (1 + cfg.gst_rate)).quantize(PAISE, ROUND_HALF_UP)
        gst = payable - base
    else:
        base = amount.quantize(PAISE, ROUND_HALF_UP)
        gst = (amount * cfg.gst_rate).quantize(PAISE, ROUND_HALF_UP)
        payable = base + gst
    return BookingAccount(booking_id, guests, base, gst, payable)


def _kind(p: Payment, cfg: FinanceConfig) -> str:
    if p.status in cfg.collected_statuses or p.status in cfg.refunded_statuses:
        return "collected" if p.net > 0 else "refunded"
    if p.status in cfg.pending_statuses:
        return "pending"
    if p.status in cfg.failed_statuses:
        return "failed"
    return "unknown"


def _match(p: Payment, by_booking: dict[str, list[Booking]], accounts: dict[str, BookingAccount]):
    for bid in sorted(by_booking, key=len, reverse=True):
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(bid)}(?![A-Za-z0-9])", p.text, re.IGNORECASE):
            return bid, MATCH_BOOKING_ID
    for bid, rows in by_booking.items():
        for r in rows:
            same_email = p.email and r.email and p.email == r.email
            same_phone = len(r.phone) >= 10 and p.contact.endswith(r.phone[-10:])
            if same_email or same_phone:
                return bid, MATCH_CONTACT
    haystack = f"{p.text} {p.email}".lower()
    named = [bid for bid, rows in by_booking.items()
             if any(r.guest_name.lower() in haystack for r in rows)]
    if len(named) == 1:
        payable = accounts[named[0]].payable
        return named[0], MATCH_NAME_AMOUNT if payable is not None and p.amount == payable else MATCH_NAME
    return None


def _money(value: str, cfg: FinanceConfig) -> Decimal:
    amount = Decimal(value.replace(",", ""))
    if cfg.amount_unit == "paise":
        amount = amount / 100
    return amount.quantize(PAISE, ROUND_HALF_UP)


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def rupees(value: Decimal | None) -> str:
    return "-" if value is None else f"₹{value:,.2f}"


def render_reconciliation(rec: Reconciliation, gst_rate: Decimal) -> str:
    out: list[str] = []
    w = out.append
    w("## Financial reconciliation")
    w("")
    for text in rec.unconfirmed:
        w(f"- Unconfirmed: {text}")
    for text in rec.problems:
        w(f"- Payment file: {text}")
    if rec.unconfirmed or rec.problems:
        w("")
    w("| Financial details | Amount |")
    w("|---|---|")
    w(f"| Total booking value | {rupees(rec.total_base)} |")
    w(f"| GST ({(gst_rate * 100).normalize():f}%) | {rupees(rec.total_gst)} |")
    w(f"| Total payable | {rupees(rec.total_payable)} |")
    w(f"| Razorpay collected (confirmed) | {rupees(rec.collected)} |")
    w(f"| Remaining to collect (outstanding) | {rupees(rec.outstanding)} |")
    w("")
    w("Total payable = Razorpay collected + Remaining to collect. Discrepancies below are in neither figure.")
    w("")
    unpriced = rec.unpriced()
    if unpriced:
        listed = ", ".join(f"{a.booking_id} ({', '.join(a.guests)})" for a in unpriced)
        w(f"**{AMOUNT_NOT_PROVIDED}:** {listed}. Not included in any total.")
        w("")
    w("### Discrepancies to review")
    w("")
    w("| Discrepancy | Amount |")
    w("|---|---|")
    w(f"| Overpaid, possible double charge | {rupees(rec.overpaid)} |")
    w(f"| Linked by guest name only, not confirmed | {rupees(rec.unconfirmed_matches)} |")
    w(f"| Received for a booking with no amount | {rupees(rec.received_without_amount)} |")
    w(f"| **Total discrepancies** | **{rupees(rec.discrepancy)}** |")
    w("")
    if rec.unlinked:
        w(f"Payments not linked to any booking for this date: {rupees(rec.unlinked_received)} captured across "
          f"{len(rec.unlinked)} payment(s), not counted in any figure above.")
        w("")
    w("### By booking")
    w("")
    w("| Booking | Guests | Payable | Collected | Outstanding | Under review | Status | Payments |")
    w("|---|---|---|---|---|---|---|---|")
    for a in rec.accounts:
        pays = "; ".join(f"{p.id} {rupees(p.net)} {p.status} ({how})" for p, how in a.payments) or "-"
        w(f"| {a.booking_id} | {', '.join(a.guests)} | {rupees(a.payable)} | {rupees(a.counted)} | "
          f"{rupees(a.outstanding)} | {rupees(a.under_review)} | {a.status} | {pays} |")
    w("")

    issues = []
    for a in rec.accounts:
        if a.overpaid > 0:
            issues.append(f"{a.booking_id} has {rupees(a.overpaid)} more than payable captured: possible double "
                          "charge, check for a refund.")
        for p, how in a.unconfirmed_matches:
            issues.append(f"Payment {p.id} ({rupees(p.net)}) is linked to {a.booking_id} only by {how}, so it is "
                          "not counted. Confirm it, then add the booking ID to the payment notes.")
        if a.received_without_amount > 0:
            issues.append(f"{a.booking_id} has {rupees(a.received_without_amount)} received but no booking amount, "
                          "so it cannot be reconciled. Confirm the price at arrival.")
    for bid, p in rec.payments_by_kind("pending"):
        issues.append(f"Payment {p.id} for {bid} ({rupees(p.amount)}) is {p.status}, not captured, so it is not counted.")
    for bid, p in rec.payments_by_kind("failed"):
        issues.append(f"Payment {p.id} for {bid} ({rupees(p.amount)}) failed.")
    for bid, p in rec.payments_by_kind("refunded"):
        issues.append(f"Payment {p.id} for {bid} ({rupees(p.amount)}) was fully refunded.")
    for a in rec.accounts:
        for p, _ in a.payments:
            if p.status_kind == "collected" and p.amount_refunded > 0:
                issues.append(f"Payment {p.id} for {a.booking_id} was partly refunded: {rupees(p.amount_refunded)} "
                              f"of {rupees(p.amount)}.")
    for pid in rec.duplicate_rows:
        issues.append(f"Payment {pid} appears more than once in the Razorpay file and is counted once.")
    for p in rec.unlinked:
        issues.append(f"Payment {p.id} ({rupees(p.amount)}, {p.status}) does not match any booking for this date "
                      "and is not counted.")
    if issues:
        w("### Payment issues")
        w("")
        for i in issues:
            w(f"- {i}")
        w("")
    return "\n".join(out)
