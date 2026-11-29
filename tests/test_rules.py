import unittest

from planner.rules import load_rules


class RulesTest(unittest.TestCase):
    def test_should_hold_the_sop_hard_thresholds(self):
        r = load_rules()
        ratios = {code: a.max_divers_per_leader for code, a in r.activities.items()}

        self.assertEqual(ratios, {"OW": 3, "FUN": 3, "DSD_1x40": 1, "DSD_2x20": 1})
        self.assertEqual((r.max_batches, r.double_dive_min_gap_batches, r.ow_preferred_batches), (4, 1, (1, 3)))
        self.assertEqual((r.target_minutes, r.emergency_spares, r.max_depth_m, r.surface_reserve_bar), (120, 3, 10, 50))
        self.assertEqual((r.dsd_2x20_reuse_min_bar, r.instructor_reuse_min_bar, r.certified_guest_reuse_min_bar),
                         (110, 120, 130))
        self.assertEqual({c for c, a in r.activities.items() if "INSTRUCTOR" not in a.leader_roles or len(a.leader_roles) > 1},
                         {"FUN"})

    def test_should_list_unconfirmed_ow_and_fun_durations(self):
        r = load_rules()

        self.assertFalse(r.activities["OW"].duration_confirmed)
        self.assertFalse(r.activities["FUN"].duration_confirmed)
        self.assertTrue(any("duration" in text for text in r.unconfirmed()))


if __name__ == "__main__":
    unittest.main()
