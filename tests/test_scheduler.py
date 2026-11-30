import random
import unittest
from pathlib import Path

from planner.bookings import load_bookings
from planner.rules import DIVEMASTER, INSTRUCTOR, load_rules
from planner.scheduler import dive_patterns
from planner.validator import mandatory_passed, validate
from tests.helpers import DAY, guest, many, plan_for, rules, staff

ROOT = Path(__file__).resolve().parent.parent


def failures(plan, bookings):
    return [f"{c.rule}: {c.problems}" for c in validate(plan, bookings) if c.level == "mandatory" and not c.passed]


class SchedulerTest(unittest.TestCase):
    def test_should_pass_every_mandatory_check_for_sample_bookings(self):
        r = load_rules()
        bookings = load_bookings(ROOT / "data" / "sample_bookings.csv", r, DAY).bookings
        plan = plan_for(bookings, r)

        self.assertEqual(failures(plan, bookings), [])
        self.assertEqual(len(plan.freelancers()), 2)

    def test_should_pass_every_mandatory_check_for_random_days(self):
        codes = ["OW", "FUN", "DSD_1x40", "DSD_2x20"]
        for seed in range(40):
            rng = random.Random(seed)
            bookings = []
            for _ in range(rng.randint(1, 25)):
                code = rng.choice(codes)
                dives = rng.choice([1, 2]) if code == "FUN" else None
                bookings.append(guest(code, booking_id=f"S{seed}-{rng.randint(1, 6)}", dives=dives))
            with self.subTest(seed=seed):
                plan = plan_for(bookings)
                self.assertEqual(failures(plan, bookings), [])

    def test_should_only_offer_site_a_then_site_b_with_a_batch_break_for_double_dives(self):
        self.assertEqual(dive_patterns(2, load_rules()), [(1, 3), (1, 4), (2, 4)])
        self.assertEqual(dive_patterns(2, load_rules(), "OW"), [(1, 3)])
        self.assertEqual(dive_patterns(1, load_rules(), "OW"), [(1,), (3,)])

    def test_should_schedule_open_water_in_batches_one_and_three(self):
        bookings = many(3, "OW", course_day=1)
        plan = plan_for(bookings)

        self.assertEqual([a.batches for a in plan.assignments], [(1, 3)])

    def test_should_split_four_open_water_students_into_two_instructor_groups(self):
        bookings = many(4, "OW", booking_id="FAMILY", course_day=1)
        plan = plan_for(bookings)

        self.assertEqual(sorted(len(a.unit.guests) for a in plan.assignments), [1, 3])
        self.assertEqual(len({a.leader for a in plan.assignments}), 2)

    def test_should_give_every_dsd_guest_their_own_instructor_in_each_batch(self):
        bookings = many(3, "DSD_1x40")
        plan = plan_for(bookings, team=staff(("Ana", INSTRUCTOR)))

        self.assertTrue(all(len(a.unit.guests) == 1 for a in plan.assignments))
        self.assertEqual(len({(a.leader, a.batches) for a in plan.assignments}), 3)
        self.assertEqual(plan.freelancers(), [])

    def test_should_hire_a_freelance_instructor_rather_than_let_a_divemaster_run_a_dsd(self):
        bookings = many(1, "DSD_1x40")
        plan = plan_for(bookings, team=staff(("Dev", DIVEMASTER)))

        leader = plan.staff[plan.assignments[0].leader]
        self.assertEqual((leader.role, leader.kind), (INSTRUCTOR, "freelancer"))

    def test_should_let_a_divemaster_guide_certified_fun_divers(self):
        bookings = many(2, "FUN")
        plan = plan_for(bookings, team=staff(("Dev", DIVEMASTER)))

        self.assertEqual(plan.assignments[0].leader, "Dev")
        self.assertEqual(plan.freelancers(), [])

    def test_should_keep_the_same_leader_for_both_dives_of_a_2x20_dsd(self):
        bookings = many(2, "DSD_2x20")
        plan = plan_for(bookings, team=staff(("Ana", INSTRUCTOR)))

        self.assertEqual(plan.freelancers(), [])
        self.assertEqual(sorted(a.batches for a in plan.assignments), [(1, 3), (2, 4)])

    def test_should_add_a_divemaster_tail_to_a_group_of_three_fun_divers(self):
        bookings = many(3, "FUN", booking_id="G")
        plan = plan_for(bookings, team=staff(("Ana", INSTRUCTOR), ("Dev", DIVEMASTER)))

        a = plan.assignments[0]
        self.assertEqual((a.leader, a.tail), ("Ana", "Dev"))

    def test_should_skip_the_tail_for_same_level_own_gear_groups_in_conditional_mode(self):
        r = rules(dm_tail_mode="conditional")
        same = many(3, "FUN", booking_id="G", experience="advanced")
        mixed = many(2, "FUN", booking_id="H", experience="advanced") + [guest("FUN", booking_id="H", experience="beginner")]

        self.assertIsNone(plan_for(same, r).assignments[0].tail)
        self.assertIsNotNone(plan_for(mixed, r).assignments[0].tail)

    def test_should_not_give_an_ow_instructor_a_dsd_in_the_next_batch(self):
        bookings = many(1, "OW", course_day=1) + many(1, "DSD_1x40")
        plan = plan_for(bookings, rules(target_minutes=240), team=staff(("Ana", INSTRUCTOR)))

        dsd = next(a for a in plan.assignments if a.unit.activity.dsd)
        self.assertEqual(dsd.leader, "Freelance Instructor 1")

    def test_should_hire_a_freelancer_once_the_regular_instructor_reaches_120_minutes(self):
        bookings = many(4, "DSD_1x40")
        plan = plan_for(bookings, team=staff(("Ana", INSTRUCTOR)))

        self.assertEqual(plan.underwater_minutes("Ana"), 120)
        self.assertEqual(len(plan.freelancers()), 1)

    def test_should_report_a_group_that_exceeds_the_workload_cap_on_its_own(self):
        r = rules(target_minutes=60)
        bookings = many(1, "OW", course_day=1)
        plan = plan_for(bookings, r)

        self.assertEqual(plan.assignments, [])
        self.assertIn("exceed", plan.unscheduled[0][1])
        self.assertFalse(mandatory_passed(validate(plan, bookings)))

    def test_should_respect_boat_capacity_when_configured(self):
        r = rules(boat_capacity_per_batch=2)
        bookings = many(6, "DSD_1x40")
        plan = plan_for(bookings, r)
        boat = next(c for c in validate(plan, bookings) if c.sop.startswith("Not in SOP"))

        self.assertTrue(boat.passed)
        self.assertEqual(len(plan.assignments), 4)
        self.assertEqual(len(plan.unscheduled), 2)


if __name__ == "__main__":
    unittest.main()
