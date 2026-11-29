import unittest

from planner.logistics import compute_logistics
from planner.rules import INSTRUCTOR, load_rules
from tests.helpers import many, plan_for, staff


class LogisticsTest(unittest.TestCase):
    def test_should_issue_one_cylinder_across_both_2x20_dsd_dives(self):
        plan = plan_for(many(1, "DSD_2x20"), team=staff(("Ana", INSTRUCTOR)))
        log = compute_logistics(plan)

        self.assertEqual(sum(b.guest_cylinders for b in log.batches), 1)
        self.assertEqual(log.contingency_cylinders, 1)

    def test_should_keep_three_emergency_spares_outside_routine_batches(self):
        plan = plan_for(many(2, "DSD_1x40"), team=staff(("Ana", INSTRUCTOR)))
        log = compute_logistics(plan)

        self.assertEqual(log.routine_cylinders, 4)
        self.assertEqual(log.emergency_spares, load_rules().emergency_spares)
        self.assertEqual(log.full_cylinders_needed, 7)

    def test_should_give_multi_dive_guests_named_sets_and_self_geared_guests_a_spare_belt(self):
        bookings = many(2, "FUN", booking_id="P") + many(1, "FUN", booking_id="Q", self_geared=True)
        log = compute_logistics(plan_for(bookings))

        self.assertEqual(len(log.dedicated_gear_sets), 2)
        self.assertEqual(log.spare_weight_belts, 1)


if __name__ == "__main__":
    unittest.main()
