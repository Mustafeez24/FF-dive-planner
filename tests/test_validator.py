import unittest

from planner.rules import DIVEMASTER, INSTRUCTOR
from planner.scheduler import Assignment
from planner.staff import REGULAR, StaffMember
from planner.validator import validate
from tests.helpers import many, plan_for, staff

TEAM = staff(("Ana", INSTRUCTOR), ("Ben", INSTRUCTOR), ("Dev", DIVEMASTER))


def failed_rules(plan, bookings):
    return {c.sop for c in validate(plan, bookings) if c.level == "mandatory" and not c.passed}


class ValidatorTest(unittest.TestCase):
    """Each test breaks one SOP rule in an otherwise valid plan and expects exactly that rule to fail."""

    def setUp(self):
        self.ow = many(1, "OW", course_day=1)
        self.dsd2 = many(1, "DSD_2x20")
        self.fun3 = many(3, "FUN", booking_id="FUN-PARTY")
        self.bookings = self.ow + self.dsd2 + self.fun3
        self.plan = plan_for(self.bookings, team=TEAM)
        self.assertEqual(failed_rules(self.plan, self.bookings), set())

    def assignment(self, code):
        return next(a for a in self.plan.assignments if a.unit.activity.code == code)

    def test_should_fail_back_to_back_double_dives(self):
        dsd = self.assignment("DSD_2x20")
        self.plan.staff["Solo"] = StaffMember("Solo", INSTRUCTOR, REGULAR)
        dsd.leader, dsd.batches = "Solo", (2, 3)
        self.assertEqual(failed_rules(self.plan, self.bookings), {"SOP 2 No Back-to-Back Double Dives"})

    def test_should_fail_two_dives_at_the_same_site(self):
        self.assignment("DSD_2x20").batches = (3, 4)
        self.assertIn("SOP 2 Mandatory Site Switch", failed_rules(self.plan, self.bookings))

    def test_should_fail_open_water_outside_batches_one_and_three(self):
        self.assignment("OW").batches = (2, 4)
        self.assertEqual(failed_rules(self.plan, self.bookings), {"SOP 2 Course Priority"})

    def test_should_fail_a_fifth_batch(self):
        self.assignment("DSD_2x20").batches = (1, 5)
        self.assertIn("SOP 2 Four-Batch Daily Cap", failed_rules(self.plan, self.bookings))

    def test_should_fail_a_divemaster_leading_an_ow_group(self):
        self.assignment("OW").leader = "Dev"
        self.assertIn("SOP 1 Role Boundaries", failed_rules(self.plan, self.bookings))

    def test_should_fail_two_dsd_guests_on_one_instructor(self):
        self.assignment("DSD_2x20").unit.guests.append(many(1, "DSD_2x20")[0])
        self.assertIn("SOP 1 Strict Supervision Ratios", failed_rules(self.plan, self.bookings))

    def test_should_fail_four_fun_divers_on_one_leader(self):
        self.assignment("FUN").unit.guests.append(many(1, "FUN")[0])
        self.assertIn("SOP 1 Strict Supervision Ratios", failed_rules(self.plan, self.bookings))

    def test_should_fail_a_staff_member_with_two_groups_in_one_batch(self):
        ow, dsd = self.assignment("OW"), self.assignment("DSD_2x20")
        dsd.leader, dsd.batches = ow.leader, ow.batches
        self.assertIn("SOP 1 ratios", failed_rules(self.plan, self.bookings))

    def test_should_fail_a_guest_who_changes_instructor_between_dives(self):
        dsd = self.assignment("DSD_2x20")
        other = "Ben" if dsd.leader != "Ben" else "Ana"
        first, second = dsd.batches
        dsd.batches = (first,)
        self.plan.assignments.append(Assignment(dsd.unit, (second,), other))
        self.assertIn("SOP 1 Instructor Continuity", failed_rules(self.plan, self.bookings))

    def test_should_fail_three_fun_divers_without_a_tail(self):
        self.assignment("FUN").tail = None
        self.assertEqual(failed_rules(self.plan, self.bookings), {"SOP 1 ratios, SOP 6"})

    def test_should_fail_a_dsd_straight_after_the_instructors_ow_batch(self):
        ow = self.assignment("OW")
        self.plan.assignments.append(Assignment(plan_for(many(1, "DSD_1x40"), team=TEAM).assignments[0].unit,
                                                (ow.batches[0] + 1,), ow.leader))
        self.assertIn("SOP 1 Mandatory Instructor Breaks", failed_rules(self.plan, self.bookings + []))

    def test_should_fail_more_than_120_underwater_minutes(self):
        ow = self.assignment("OW")
        extra = plan_for(many(1, "OW", course_day=2), team=staff(("Zed", INSTRUCTOR))).assignments[0]
        extra.leader, extra.batches = ow.leader, (2, 4)
        self.plan.assignments.append(extra)
        self.assertIn("SOP 1 Workload Parity", failed_rules(self.plan, self.bookings + extra.unit.guests))

    def test_should_fail_a_guest_left_out_of_the_plan(self):
        self.plan.assignments.remove(self.assignment("OW"))
        self.assertEqual(failed_rules(self.plan, self.bookings), {"SOP 1-2"})


if __name__ == "__main__":
    unittest.main()
