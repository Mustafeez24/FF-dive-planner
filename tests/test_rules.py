import unittest

from planner.rules import load_rules


class RulesTest(unittest.TestCase):
    def test_should_hold_the_sop_hard_thresholds(self):
        r = load_rules()
        # Check core activities from TOML
        core_ratios = {code: a.max_divers_per_leader for code, a in r.activities.items() if code in {"OW", "FUN", "DSD_1x40", "DSD_2x20"}}

        self.assertEqual(core_ratios, {"OW": 3, "FUN": 3, "DSD_1x40": 1, "DSD_2x20": 1})
        self.assertEqual((r.max_batches, r.double_dive_min_gap_batches, r.ow_preferred_batches), (4, 1, (1, 3)))
        self.assertEqual((r.target_minutes, r.emergency_spares, r.max_depth_m, r.surface_reserve_bar), (120, 3, 10, 50))
        self.assertEqual((r.dsd_2x20_reuse_min_bar, r.instructor_reuse_min_bar, r.certified_guest_reuse_min_bar),
                         (110, 120, 130))
        # Check that only FUN can be led by non-INSTRUCTOR (DM or FUN_DIVE_STAFF)
        self.assertEqual({c for c, a in r.activities.items() if c in {"OW", "FUN", "DSD_1x40", "DSD_2x20"} and ("INSTRUCTOR" not in a.leader_roles or len(a.leader_roles) > 1)},
                         {"FUN"})

    def test_should_use_the_confirmed_40_minute_ow_and_fun_dives(self):
        r = load_rules()

        core_activities = {c: (a.minutes_per_dive, a.duration_confirmed) for c, a in r.activities.items() if c in {"OW", "FUN", "DSD_1x40", "DSD_2x20"}}
        self.assertEqual(core_activities, {"OW": (40, True), "FUN": (40, True), "DSD_1x40": (40, True), "DSD_2x20": (20, True)})
    def test_should_have_parv_and_jake_as_all_day_regular_instructors(self):
        staff = [(s.name, s.role, s.role_confirmed) for s in load_rules().staff]

        self.assertEqual(staff, [("Parv", "INSTRUCTOR", True), ("Jake", "INSTRUCTOR", True)])


if __name__ == "__main__":
    unittest.main()
