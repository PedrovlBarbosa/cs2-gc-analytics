import json
import math
import os
import tempfile
import unittest

import pandas as pd


class TestExportSiteData(unittest.TestCase):
    def test_sanitize_for_json_handles_nan_inf_and_numpy_scalars(self):
        import numpy as np
        from export_site_data import sanitize_for_json

        original = {
            "nan_val": float("nan"),
            "inf_val": float("inf"),
            "neg_inf": float("-inf"),
            "np_int": np.int64(42),
            "np_float": np.float64(85.25),
            "nested": [np.int32(7), float("nan"), {"ok": "KrannDy"}],
        }
        snapshot_nested = list(original["nested"])

        cleaned = sanitize_for_json(original)

        self.assertEqual(cleaned["nan_val"], 0.0)
        self.assertEqual(cleaned["inf_val"], 0.0)
        self.assertEqual(cleaned["neg_inf"], 0.0)
        self.assertIs(type(cleaned["np_int"]), int)
        self.assertEqual(cleaned["np_int"], 42)
        self.assertIs(type(cleaned["np_float"]), float)
        self.assertEqual(cleaned["np_float"], 85.25)
        self.assertEqual(cleaned["nested"], [7, 0.0, {"ok": "KrannDy"}])
        # Verify original input was not mutated
        self.assertTrue(math.isnan(original["nan_val"]))
        self.assertEqual(original["nested"][2], snapshot_nested[2])

    def test_build_squad_slice_returns_expected_structure_and_sorted_players(self):
        from export_site_data import build_squad_slice

        squad_totals = {
            "unique_matches": 10,
            "unique_wins": 6,
            "unique_loss": 4,
            "unique_win_rate": 60.0,
            "total_participations": 40,
            "total_kills": 800,
            "kdr": 1.18,
            "adr": 84.5,
            "first_kills": 90,
            "multi_kills": 55,
            "bomb_plants": 22,
            "bomb_defuses": 8,
            "hitbox_head": 0,
            "hitbox_chest": 0,
            "hitbox_stomach": 0,
            "hitbox_arms": 0,
            "hitbox_legs": 0,
        }
        squad_df = pd.DataFrame([
            {
                "nick": "Art",
                "player_id": 108939,
                "level": 18,
                "matches": 10,
                "wins": 6,
                "loss": 4,
                "win_rate": 60.0,
                "kills": 180,
                "deaths": 160,
                "kdr": 1.12,
                "adr": 79.4,
                "hs_percent": 44.0,
                "kast_percent": 71.0,
                "first_kills": 18,
                "multi_kills": 10,
                "bomb_plants": 5,
                "bomb_defuses": 2,
            },
            {
                "nick": "KrannDy",
                "player_id": 108698,
                "level": 20,
                "matches": 10,
                "wins": 6,
                "loss": 4,
                "win_rate": 60.0,
                "kills": 215,
                "deaths": 165,
                "kdr": 1.30,
                "adr": 92.1,
                "hs_percent": 52.0,
                "kast_percent": 76.0,
                "first_kills": 25,
                "multi_kills": 16,
                "bomb_plants": 6,
                "bomb_defuses": 3,
            },
        ])
        recent_matches_df = pd.DataFrame([
            {"match_id": "m3", "win": 1},
            {"match_id": "m3", "win": 1},
            {"match_id": "m2", "win": 0},
            {"match_id": "m1", "win": 1},
        ])
        gc_adv_df = pd.DataFrame([{"nick": "KrannDy", "avg_head_acc": 18.0}])
        telemetry_df = pd.DataFrame([{"avg_aim": 74.0, "avg_counter_strafe": 86.0}])

        result = build_squad_slice(squad_totals, squad_df, recent_matches_df, gc_adv_df, telemetry_df)

        self.assertIn("totals", result)
        self.assertEqual(result["totals"]["unique_matches"], 10)
        self.assertEqual(result["totals"]["avg_kpm"], 80.0)
        self.assertEqual(result["totals"]["avg_fk"], 9.0)
        self.assertEqual(result["totals"]["avg_mk"], 5.5)
        self.assertEqual(result["totals"]["avg_plants"], 2.2)
        self.assertEqual(result["totals"]["avg_defuses"], 0.8)

        self.assertEqual(result["recentForm"]["results"], ["W", "L", "W"])
        self.assertEqual(len(result["pillars"]["pillars"]), 6)
        self.assertEqual(
            set(result["hitbox"].keys()),
            {"head", "chest", "stomach", "arms", "legs", "totalHits", "isReal"},
        )
        self.assertAlmostEqual(
            result["hitbox"]["head"]
            + result["hitbox"]["chest"]
            + result["hitbox"]["stomach"]
            + result["hitbox"]["arms"]
            + result["hitbox"]["legs"],
            100.0,
            places=1,
        )
        # Players sorted by ADR descending
        self.assertEqual([p["nick"] for p in result["players"]], ["KrannDy", "Art"])

    def test_export_poc_data_writes_valid_json_with_expected_keys(self):
        from export_site_data import export_poc_data

        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = os.path.join(tmpdir, "squad-poc.json")
            payload = export_poc_data(output_path=out_file)

            self.assertTrue(os.path.exists(out_file))
            with open(out_file, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)

            self.assertIn("generatedAt", loaded)
            self.assertIn("corePlayers", loaded)
            self.assertIn("platforms", loaded)
            self.assertIn("monthsByPlatform", loaded)
            self.assertIn("slices", loaded)
            self.assertIn("TODOS::ALL", loaded["slices"])
            self.assertEqual(loaded["platforms"], ["TODOS", "GC", "STEAM"])
            self.assertEqual(loaded["slices"]["TODOS::ALL"]["totals"]["unique_matches"], payload["slices"]["TODOS::ALL"]["totals"]["unique_matches"])

    def test_build_maps_slice_classifies_tiers_and_sorts_by_matches(self):
        from export_site_data import build_maps_slice

        maps_df = pd.DataFrame([
            {
                "map": "de_inferno",
                "matches": 4,
                "wins": 1,
                "losses": 3,
                "win_rate": 25.0,
                "kills": 200,
                "deaths": 240,
                "kdr": 0.83,
                "adr": 68.5,
            },
            {
                "map": "de_mirage",
                "matches": 12,
                "wins": 8,
                "losses": 4,
                "win_rate": 66.7,
                "kills": 780,
                "deaths": 690,
                "kdr": 1.13,
                "adr": 84.2,
            },
            {
                "map": "de_anubis",
                "matches": 1,
                "wins": 1,
                "losses": 0,
                "win_rate": 100.0,
                "kills": 75,
                "deaths": 55,
                "kdr": 1.36,
                "adr": 91.0,
            },
        ])

        result = build_maps_slice(maps_df)
        self.assertEqual([m["map"] for m in result], ["de_mirage", "de_inferno", "de_anubis"])
        self.assertEqual(result[0]["tier"], "S")
        self.assertEqual(result[1]["tier"], "D")
        self.assertEqual(result[2]["tier"], "N/A")

    def test_export_all_site_data_writes_squad_maps_and_profiles_json(self):
        from export_site_data import export_all_site_data

        with tempfile.TemporaryDirectory() as tmpdir:
            summary = export_all_site_data(data_dir=tmpdir)
            for fname in ("squad-poc.json", "maps.json", "profiles.json"):
                fpath = os.path.join(tmpdir, fname)
                self.assertTrue(os.path.exists(fpath), f"Missing {fname}")
                with open(fpath, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                self.assertIn("generatedAt", data)
                self.assertIn("platforms", data)

            with open(os.path.join(tmpdir, "maps.json"), "r", encoding="utf-8") as fh:
                maps_data = json.load(fh)
            self.assertIn("monthsByPlatform", maps_data)
            self.assertIn("slices", maps_data)
            self.assertIn("TODOS::ALL", maps_data["slices"])

            with open(os.path.join(tmpdir, "profiles.json"), "r", encoding="utf-8") as fh:
                profiles_data = json.load(fh)
            self.assertIn("players", profiles_data)
            self.assertGreater(len(profiles_data["players"]), 0)
            self.assertIn("squad", summary)
            self.assertIn("maps", summary)
            self.assertIn("profiles", summary)

    def test_build_matches_list_groups_by_match_id_and_limits_count(self):
        from export_site_data import build_matches_list

        matches_df = pd.DataFrame([
            {
                "match_id": "m3",
                "month": "2026-12",
                "map": "de_mirage",
                "platform": "GC",
                "score_a": 13,
                "score_b": 8,
                "win": 1,
                "rating_diff": 0.4,
                "updated_at": "2026-12-08",
                "player_nick": "KrannDy",
                "kills": 24,
                "deaths": 14,
                "adr": 102.5,
                "hs_percent": 54.0,
                "gc_rating": 1.35,
            },
            {
                "match_id": "m3",
                "month": "2026-12",
                "map": "de_mirage",
                "platform": "GC",
                "score_a": 13,
                "score_b": 8,
                "win": 1,
                "rating_diff": 0.3,
                "updated_at": "2026-12-08",
                "player_nick": "Art",
                "kills": 18,
                "deaths": 15,
                "adr": 82.0,
                "hs_percent": 44.0,
                "gc_rating": 1.08,
            },
            {
                "match_id": "m2",
                "month": "2026-12",
                "map": "de_inferno",
                "platform": "STEAM",
                "score_a": 10,
                "score_b": 13,
                "win": 0,
                "rating_diff": -0.2,
                "updated_at": "2026-12-07",
                "player_nick": "KrannDy",
                "kills": 19,
                "deaths": 18,
                "adr": 85.1,
                "hs_percent": 48.0,
                "gc_rating": 0.0,
            },
            {
                "match_id": "m1",
                "month": "2026-11",
                "map": "de_dust2",
                "platform": "GC",
                "score_a": 13,
                "score_b": 11,
                "win": 1,
                "rating_diff": 0.2,
                "updated_at": "2026-11-29",
                "player_nick": "Cherki",
                "kills": 20,
                "deaths": 17,
                "adr": 88.0,
                "hs_percent": 50.0,
                "gc_rating": 1.12,
            },
        ])

        result = build_matches_list(matches_df, limit=2)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["match_id"], "m3")
        self.assertEqual(result[0]["played_at"], "")
        self.assertEqual(len(result[0]["squad"]), 2)
        self.assertEqual([p["nick"] for p in result[0]["squad"]], ["KrannDy", "Art"])
        self.assertEqual(result[1]["match_id"], "m2")

    def test_build_matches_list_preserves_played_at(self):
        from export_site_data import build_matches_list

        matches_df = pd.DataFrame([
            {
                "match_id": "28561375",
                "month": "2026-12",
                "map": "de_cache",
                "platform": "GC",
                "score_a": 8,
                "score_b": 13,
                "win": 1,
                "played_at": "2026-12-27T21:22:14Z",
                "player_nick": "KrannDy",
                "kills": 20,
                "deaths": 12,
                "adr": 95.0,
                "hs_percent": 50.0,
                "gc_rating": 1.25,
            }
        ])

        result = build_matches_list(matches_df, limit=10)
        self.assertEqual(result[0]["played_at"], "2026-12-27T21:22:14Z")

    def test_export_all_site_data_includes_etapa2_files(self):
        from export_site_data import export_all_site_data

        with tempfile.TemporaryDirectory() as tmpdir:
            summary = export_all_site_data(data_dir=tmpdir)
            for fname in ("gc-advanced.json", "leetify.json", "matches.json"):
                fpath = os.path.join(tmpdir, fname)
                self.assertTrue(os.path.exists(fpath), f"Missing {fname}")
                with open(fpath, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                self.assertIn("generatedAt", data)

            with open(os.path.join(tmpdir, "gc-advanced.json"), "r", encoding="utf-8") as fh:
                gc_data = json.load(fh)
            self.assertIn("slices", gc_data)
            self.assertIn("ALL", gc_data["slices"])

            with open(os.path.join(tmpdir, "leetify.json"), "r", encoding="utf-8") as fh:
                leet_data = json.load(fh)
            self.assertIn("slices", leet_data)
            self.assertIn("TODOS::ALL", leet_data["slices"])

            with open(os.path.join(tmpdir, "matches.json"), "r", encoding="utf-8") as fh:
                m_data = json.load(fh)
            self.assertIn("matchesByPlatform", m_data)
            self.assertIn("TODOS", m_data["matchesByPlatform"])
            self.assertIn("gcAdvanced", summary)
            self.assertIn("leetify", summary)
            self.assertIn("matches", summary)


if __name__ == "__main__":
    unittest.main()
