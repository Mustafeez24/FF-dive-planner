import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from planner.bookings import load_bookings
from planner.rules import load_rules
from planner.summary import summarise

ROOT = Path(__file__).resolve().parent.parent
DAY = date(2026, 11, 30)


class BookingImportTest(unittest.TestCase):
    def setUp(self):
        self.rules = load_rules()

    def load_csv(self, body: str):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write("booking_id,guest_name,date,activity,dives,minutes_per_dive,course_day,amount,notes\n" + body)
        return load_bookings(Path(f.name), self.rules, DAY)

    def test_should_summarise_only_the_requested_day_from_sample(self):
        result = load_bookings(ROOT / "data" / "sample_bookings.csv", self.rules, DAY)
        s = summarise(result.bookings)

        self.assertEqual(result.problems, [])
        self.assertEqual(s.total_guests, 10)
        self.assertEqual(s.guests_by_activity, {"OW": 3, "FUN": 3, "DSD_1x40": 2, "DSD_2x20": 2})
        # OW 3x90 + FUN 2x90 + 45 + DSD1x40 2x40 + DSD2x20 2x40
        self.assertEqual(s.total_underwater_minutes, 270 + 225 + 80 + 80)
        self.assertNotIn("Tom Becker", s.multi_dive_guests)
        self.assertIn("Vikram Rao", s.multi_dive_guests)
        self.assertEqual(s.total_booking_value, Decimal("90500"))
        self.assertEqual(s.bookings_without_amount, ["Liam O'Connor"])

    def test_should_report_unknown_activity_and_bad_date(self):
        result = self.load_csv("B1,Ana,2026-11-30,SNORKEL,,,,,\nB2,Ben,30/11/2026,FUN,,,,,\n")

        self.assertEqual(result.bookings, [])
        self.assertEqual(len(result.problems), 2)
        self.assertIn("SNORKEL", result.problems[0])
        self.assertIn("30/11/2026", result.problems[1])

    def test_should_reject_duplicate_guest_in_same_booking(self):
        result = self.load_csv("B1,Ana,2026-11-30,FUN,,,,,\nB1,ana,2026-11-30,FUN,,,,,\n")

        self.assertEqual(len(result.bookings), 1)
        self.assertIn("appears twice", result.problems[0])


if __name__ == "__main__":
    unittest.main()
