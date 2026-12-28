import math
import unittest


class TestAnalyticsMetrics(unittest.TestCase):
    def test_compute_grade_thresholds(self):
        from analytics.metrics import compute_grade

        self.assertEqual(compute_grade(95.0), "S+")
        self.assertEqual(compute_grade(92.0), "S+")
        self.assertEqual(compute_grade(88.5), "S")
        self.assertEqual(compute_grade(84.0), "S")
        self.assertEqual(compute_grade(78.0), "A")
        self.assertEqual(compute_grade(74.0), "A")
        self.assertEqual(compute_grade(65.0), "B")
        self.assertEqual(compute_grade(62.0), "B")
        self.assertEqual(compute_grade(54.0), "C")
        self.assertEqual(compute_grade(50.0), "C")
        self.assertEqual(compute_grade(49.9), "D")
        self.assertEqual(compute_grade(0.0), "D")

    def test_compute_performance_pillars_complete_stats(self):
        from analytics.metrics import compute_performance_pillars

        base = {
            "matches": 20,
            "win_rate": 60.0,
            "kdr": 1.28,
            "adr": 88.5,
            "hs_percent": 52.0,
            "kast_percent": 74.0,
            "first_kills": 45,
            "multi_kills": 30,
        }
        gc_adv = {
            "avg_entry_win_rate": 58.0,
            "avg_entries_per_match": 2.4,
            "avg_trade_rate": 32.0,
            "avg_trades_per_match": 2.1,
            "clutch_win_rate": 38.0,
            "avg_clutches_per_match": 0.6,
            "avg_util_damage": 210.0,
            "avg_enemies_flashed_per_match": 4.2,
            "avg_accuracy": 24.0,
            "avg_head_acc": 18.0,
        }
        telemetry = {
            "avg_aim": 72.0,
            "avg_reaction_time": 485.0,
            "avg_counter_strafe": 87.0,
            "avg_utility_waste": 160.0,
            "avg_leetify_rating": 2.5,
        }

        res = compute_performance_pillars(base, gc_adv=gc_adv, telemetry=telemetry)
        self.assertIn("pillars", res)
        self.assertIn("overall_score", res)
        self.assertIn("overall_grade", res)
        self.assertIn("archetype", res)

        self.assertEqual(len(res["pillars"]), 6)
        keys = [p["key"] for p in res["pillars"]]
        self.assertEqual(keys, ["Aim", "Impact", "Opening", "Trading", "Clutch", "Utility"])

        for p in res["pillars"]:
            self.assertGreaterEqual(p["score"], 0.0)
            self.assertLessEqual(p["score"], 100.0)
            self.assertFalse(math.isnan(p["score"]))
            self.assertTrue(p["grade"])
            self.assertTrue(p["detail"])

        self.assertGreaterEqual(res["overall_score"], 0.0)
        self.assertLessEqual(res["overall_score"], 100.0)
        self.assertIn(res["overall_grade"], {"S+", "S", "A", "B", "C", "D"})
        self.assertIsInstance(res["archetype"], str)
        self.assertTrue(len(res["archetype"]) > 0)

    def test_compute_performance_pillars_sparse_zero_safe(self):
        from analytics.metrics import compute_performance_pillars

        res = compute_performance_pillars({"matches": 0, "kdr": None, "adr": float("nan")})
        self.assertEqual(len(res["pillars"]), 6)
        for p in res["pillars"]:
            self.assertGreaterEqual(p["score"], 0.0)
            self.assertLessEqual(p["score"], 100.0)
            self.assertFalse(math.isnan(p["score"]))
        self.assertFalse(math.isnan(res["overall_score"]))

    def test_compute_performance_pillars_uses_real_db_column_names(self):
        from analytics.metrics import compute_performance_pillars

        base = {
            "matches": 10,
            "win_rate": 50.0,
            "kdr": 1.15,
            "adr": 82.0,
            "hs_percent": 48.0,
            "kast_percent": 71.0,
            "first_kills": 20,
            "multi_kills": 12,
        }
        gc_adv_real = {
            "entry_success_rate": 61.5,
            "avg_entry_per_round": 0.28,
            "avg_trade_rate": 29.0,
            "avg_trades_per_match": 1.9,
            "clutch_win_rate": 35.0,
            "avg_clutches_per_match": 0.5,
            "avg_util_damage": 195.0,
            "avg_enemies_flashed_per_match": 3.8,
            "avg_head_acc": 17.5,
        }
        telemetry_real = {
            "avg_counter_strafe": 88.4,
            "avg_preaim": 6.2,
            "avg_spray_accuracy": 34.0,
            "avg_utility_waste": 140.0,
        }

        res = compute_performance_pillars(base, gc_adv=gc_adv_real, telemetry=telemetry_real)
        by_key = {p["key"]: p for p in res["pillars"]}
        self.assertIn("62%", by_key["Opening"]["detail"])
        self.assertIn("CS 88%", by_key["Aim"]["detail"])
        self.assertGreater(by_key["Opening"]["score"], 50.0)
        self.assertGreater(by_key["Aim"]["score"], 60.0)

    def test_compute_recent_form(self):
        from analytics.metrics import compute_recent_form

        form = compute_recent_form([1, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1, 1], limit=10)
        self.assertEqual(len(form["results"]), 10)
        self.assertEqual(form["results"][:4], ["W", "W", "W", "L"])
        self.assertEqual(form["wins"], 6)
        self.assertEqual(form["losses"], 4)
        self.assertEqual(form["win_rate"], 60.0)
        self.assertEqual(form["streak_type"], "W")
        self.assertEqual(form["streak_count"], 3)
        self.assertIn("3", form["streak_label"])

        loss_form = compute_recent_form([0, 0, 1], limit=10)
        self.assertEqual(loss_form["streak_type"], "L")
        self.assertEqual(loss_form["streak_count"], 2)

        empty_form = compute_recent_form([], limit=10)
        self.assertEqual(empty_form["results"], [])
        self.assertEqual(empty_form["wins"], 0)
        self.assertEqual(empty_form["losses"], 0)
        self.assertEqual(empty_form["win_rate"], 0.0)
        self.assertIsNone(empty_form["streak_type"])
        self.assertEqual(empty_form["streak_count"], 0)
        self.assertEqual(empty_form["streak_label"], "-")

    def test_classify_map_tier(self):
        from analytics.metrics import classify_map_tier

        self.assertEqual(classify_map_tier(70.0, 1), "N/A")
        self.assertEqual(classify_map_tier(65.0, 5), "S")
        self.assertEqual(classify_map_tier(55.0, 4), "A")
        self.assertEqual(classify_map_tier(48.0, 4), "B")
        self.assertEqual(classify_map_tier(38.0, 4), "C")
        self.assertEqual(classify_map_tier(25.0, 4), "D")

    def test_calculate_hitbox_distribution_exact_and_calibrated(self):
        from analytics.metrics import calculate_hitbox_distribution

        h, c, s, a, l, tot, is_real = calculate_hitbox_distribution({
            "hitbox_head": 20,
            "hitbox_chest": 40,
            "hitbox_stomach": 20,
            "hitbox_arms": 10,
            "hitbox_legs": 10,
        })
        self.assertTrue(is_real)
        self.assertEqual(tot, 100)
        self.assertEqual((h, c, s, a, l), (20.0, 40.0, 20.0, 10.0, 10.0))

        h2, c2, s2, a2, l2, tot2, is_real2 = calculate_hitbox_distribution({"hs_percent": 45.0})
        self.assertFalse(is_real2)
        self.assertEqual(tot2, 0)
        self.assertAlmostEqual(h2 + c2 + s2 + a2 + l2, 100.0, places=1)

    def test_calculate_hitbox_distribution_ignores_head_only_partial_data(self):
        import pandas as pd
        from analytics.metrics import calculate_hitbox_distribution

        partial = {
            "hitbox_head": 642,
            "hitbox_chest": 0,
            "hitbox_stomach": 0,
            "hitbox_arms": 0,
            "hitbox_legs": 0,
            "hs_percent": 41.0,
        }
        h, c, s, a, l, tot, is_real = calculate_hitbox_distribution(partial)
        self.assertFalse(is_real)
        self.assertEqual(tot, 0)
        self.assertLess(h, 35.0)
        self.assertGreater(c, 0.0)
        self.assertAlmostEqual(h + c + s + a + l, 100.0, places=1)

        gc_adv_df = pd.DataFrame([
            {"nick": "KrannDy", "avg_head_acc": 18.0},
            {"nick": "Art", "avg_head_acc": 14.0},
        ])
        h_sq, c_sq, s_sq, a_sq, l_sq, tot_sq, is_real_sq = calculate_hitbox_distribution(
            partial, pnick=None, gc_advanced_df=gc_adv_df
        )
        self.assertFalse(is_real_sq)
        self.assertEqual(h_sq, 16.0)
        self.assertAlmostEqual(h_sq + c_sq + s_sq + a_sq + l_sq, 100.0, places=1)


if __name__ == "__main__":
    unittest.main()
