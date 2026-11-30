import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from planner.bookings import load_bookings
from planner.finance import PaymentImport, Payment, load_finance, load_payments, reconcile
from planner.rules import load_rules
from tests.helpers import DAY, guest

ROOT = Path(__file__).resolve().parent.parent
CFG = load_finance()


def pay(pid, amount, status="captured", refunded="0", **kw):
    return Payment(id=pid, amount=Decimal(amount), status=status, amount_refunded=Decimal(refunded), **kw)


def account(bookings, payments, cfg=CFG):
    rec = reconcile(bookings, PaymentImport(payments=payments), cfg)
    return rec, rec.accounts[0]


class FinanceTest(unittest.TestCase):
    def test_should_reconcile_the_sample_day(self):
        bookings = load_bookings(ROOT / "data" / "sample_bookings.csv", load_rules(), DAY).bookings
        rec = reconcile(bookings, load_payments(ROOT / "data" / "sample_razorpay.csv", CFG), CFG)

        self.assertEqual((rec.total_base, rec.total_gst, rec.total_payable),
                         (Decimal("90500.00"), Decimal("16290.00"), Decimal("106790.00")))
        self.assertEqual((rec.collected, rec.outstanding), (Decimal("94240.00"), Decimal("12550.00")))
        self.assertEqual((rec.overpaid, rec.unconfirmed_matches, rec.discrepancy),
                         (Decimal("16520.00"), Decimal("6490.00"), Decimal("23010.00")))
        self.assertEqual(rec.unlinked_received, Decimal("8260.00"))
        self.assertEqual(rec.collected + rec.outstanding, rec.total_payable)
        self.assertEqual(rec.duplicate_rows, ["pay_S004"])
        self.assertEqual([p.id for p in rec.unlinked], ["pay_S010"])

    def test_should_add_18_percent_gst_on_top_of_booking_amounts(self):
        _, a = account([guest("FUN", booking_id="X", amount=Decimal("7000"))], [])

        self.assertEqual((a.base, a.gst, a.payable), (Decimal("7000.00"), Decimal("1260.00"), Decimal("8260.00")))

    def test_should_back_gst_out_when_amounts_include_it(self):
        cfg = replace(CFG, amounts_include_gst=True)
        _, a = account([guest("FUN", booking_id="X", amount=Decimal("8260"))], [], cfg)

        self.assertEqual((a.base, a.gst, a.payable), (Decimal("7000.00"), Decimal("1260.00"), Decimal("8260.00")))

    def test_should_not_count_failed_pending_or_refunded_payments(self):
        b = [guest("FUN", booking_id="X", amount=Decimal("1000"))]
        payments = [pay("p1", "1180", "failed", text="X"), pay("p2", "1180", "authorized", text="X"),
                    pay("p3", "1180", "refunded", "1180", text="X")]
        _, a = account(b, payments)

        self.assertEqual((a.counted, a.outstanding, a.status), (Decimal("0"), Decimal("1180.00"), "UNPAID"))

    def test_should_count_only_the_unrefunded_part_of_a_partial_refund(self):
        _, a = account([guest("FUN", booking_id="X", amount=Decimal("1000"))],
                       [pay("p1", "1180", refunded="180", text="X")])

        self.assertEqual((a.counted, a.outstanding, a.status), (Decimal("1000.00"), Decimal("180.00"), "PARTIAL"))

    def test_should_cap_a_double_charge_and_report_the_excess(self):
        rec, a = account([guest("FUN", booking_id="X", amount=Decimal("1000"))],
                         [pay("p1", "1180", text="X"), pay("p2", "1180", text="X")])

        self.assertEqual((a.counted, a.overpaid, a.status), (Decimal("1180.00"), Decimal("1180.00"), "OVERPAID"))
        self.assertEqual(rec.discrepancy, Decimal("1180.00"))

    def test_should_count_a_repeated_export_row_once(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write("id,amount,status,notes\np1,1180,captured,X\np1,1180,captured,X\n")
        imported = load_payments(Path(f.name), CFG)
        rec = reconcile([guest("FUN", booking_id="X", amount=Decimal("1000"))], imported, CFG)

        self.assertEqual((rec.collected, rec.duplicate_rows), (Decimal("1180.00"), ["p1"]))

    def test_should_match_by_email_but_not_count_a_name_only_match(self):
        by_email = guest("FUN", booking_id="X", amount=Decimal("1000"), email="a@example.com")
        by_name = guest("FUN", booking_id="Y", amount=Decimal("1000"))
        rec = reconcile([by_email, by_name], PaymentImport(payments=[
            pay("p1", "1180", email="a@example.com"),
            pay("p2", "1180", text=f"{by_name.guest_name} dive"),
        ]), CFG)
        x, y = rec.accounts

        self.assertEqual((x.status, y.status), ("PAID", "UNPAID, payment to confirm"))
        self.assertEqual((y.counted, y.outstanding, y.under_review), (Decimal("0"), Decimal("1180.00"), Decimal("1180.00")))
        self.assertEqual((rec.collected, rec.discrepancy), (Decimal("1180.00"), Decimal("1180.00")))

    def test_should_not_match_a_booking_id_inside_a_longer_id(self):
        rec = reconcile([guest("FUN", booking_id="B10", amount=Decimal("1000"))],
                        PaymentImport(payments=[pay("p1", "1180", text="B1001"), pay("p2", "1180", text="XB10")]), CFG)

        self.assertEqual([p.id for p in rec.unlinked], ["p1", "p2"])

    def test_should_flag_a_booking_without_an_amount_and_keep_it_out_of_the_totals(self):
        rec, a = account([guest("DSD_1x40", booking_id="X")], [])

        self.assertEqual(a.status, "Amount not provided – confirm at arrival")
        self.assertEqual((a.payable, a.outstanding), (None, None))
        self.assertEqual((rec.total_payable, rec.collected, rec.outstanding, rec.discrepancy), (0, 0, 0, 0))

    def test_should_report_money_received_for_a_booking_without_an_amount_as_a_discrepancy(self):
        rec, a = account([guest("DSD_1x40", booking_id="X")], [pay("p1", "500", text="X")])

        self.assertEqual((rec.collected, rec.received_without_amount, rec.discrepancy),
                         (Decimal("0"), Decimal("500.00"), Decimal("500.00")))

    def test_should_never_count_a_name_match_even_when_the_amount_is_exact(self):
        b = guest("FUN", booking_id="X", amount=Decimal("1000"))
        rec, a = account([b], [pay("p1", "1180.00", text=f"Paid by {b.guest_name}")])

        self.assertEqual(a.payments[0][1], "guest name and amount")
        self.assertEqual((rec.collected, rec.outstanding, rec.unconfirmed_matches),
                         (Decimal("0"), Decimal("1180.00"), Decimal("1180.00")))

    def test_should_keep_unlinked_payments_out_of_collected_outstanding_and_discrepancies(self):
        rec, a = account([guest("FUN", booking_id="X", amount=Decimal("1000"))], [pay("p1", "1180", text="Z999")])

        self.assertEqual((rec.collected, rec.outstanding, rec.discrepancy, rec.unlinked_received),
                         (Decimal("0"), Decimal("1180.00"), Decimal("0"), Decimal("1180.00")))

    def test_should_read_paise_amounts_when_configured(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write("id,amount,status\np1,118000,captured\n")
        imported = load_payments(Path(f.name), replace(CFG, amount_unit="paise"))

        self.assertEqual(imported.payments[0].amount, Decimal("1180.00"))


if __name__ == "__main__":
    unittest.main()
