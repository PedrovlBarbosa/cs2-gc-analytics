import json
import os
import sqlite3
import tempfile
import unittest


class TestGcLevelsAnalytics(unittest.TestCase):
    def test_thresholds_cover_levels_1_to_21_strictly_increasing(self):
        from analytics.gc_levels import GC_LEVEL_THRESHOLDS

        self.assertEqual(sorted(GC_LEVEL_THRESHOLDS.keys()), list(range(1, 22)))
        prev_low = -1
        for lv in range(1, 22):
            low, high = GC_LEVEL_THRESHOLDS[lv]
            self.assertGreater(low, prev_low)
            prev_low = low
            if lv < 21:
                self.assertIsNotNone(high)
                self.assertGreater(high, low)
                self.assertEqual(GC_LEVEL_THRESHOLDS[lv + 1][0], high)
            else:
                self.assertIsNone(high)

    def test_infer_level_from_points_edges(self):
        from analytics.gc_levels import infer_level_from_points

        self.assertEqual(infer_level_from_points(0), 0)
        self.assertEqual(infer_level_from_points(-10), 0)
        self.assertEqual(infer_level_from_points(1829), 11)
        self.assertEqual(infer_level_from_points(1830), 12)
        self.assertEqual(infer_level_from_points(2157), 14)
        self.assertEqual(infer_level_from_points(2158), 15)
        self.assertEqual(infer_level_from_points(2279), 15)
        self.assertEqual(infer_level_from_points(2280), 16)
        self.assertEqual(infer_level_from_points(2413), 17)
        self.assertEqual(infer_level_from_points(3100), 21)

    def test_resolve_current_gc_level_uses_scoreboard_and_adjusts_boundaries(self):
        from analytics.gc_levels import resolve_current_gc_level

        # Still inside Lv 16 range [2280, 2410)
        self.assertEqual(
            resolve_current_gc_level(2392, 16, 16, None),
            (16, "scoreboard"),
        )
        # Positive diff pushed above Lv 16 ceiling (2410) -> Lv 17
        self.assertEqual(
            resolve_current_gc_level(2414, 16, 30, None),
            (17, "scoreboard_adjusted"),
        )
        # Negative diff pushed below Lv 16 floor (2280) -> Lv 15
        self.assertEqual(
            resolve_current_gc_level(2273, 16, -27, None),
            (15, "scoreboard_adjusted"),
        )
        # Fallback to stored player level when scoreboard missing
        self.assertEqual(
            resolve_current_gc_level(1061, None, -10, 6),
            (6, "player"),
        )
        # Fallback to inferred level when both scoreboard and stored level missing
        self.assertEqual(
            resolve_current_gc_level(2158, None, 0, None),
            (15, "estimated"),
        )

    def test_compute_level_progress_normal_max_and_unaligned(self):
        from analytics.gc_levels import compute_level_progress

        normal = compute_level_progress(16, 2345)
        self.assertEqual(normal["min_points"], 2280)
        self.assertEqual(normal["max_points"], 2410)
        self.assertEqual(normal["next_level"], 17)
        self.assertEqual(normal["points_above_floor"], 65)
        self.assertEqual(normal["points_to_next"], 65)
        self.assertAlmostEqual(normal["progress_pct"], 50.0, places=1)
        self.assertFalse(normal["is_max_level"])
        self.assertTrue(normal["range_aligned"])

        max_lv = compute_level_progress(21, 3200)
        self.assertTrue(max_lv["is_max_level"])
        self.assertIsNone(max_lv["next_level"])
        self.assertEqual(max_lv["progress_pct"], 100.0)
        self.assertEqual(max_lv["points_to_next"], 0)
        self.assertTrue(max_lv["range_aligned"])

        # Inactive player: stored level 6 [1305, 1380) but last recorded points 1061
        unaligned = compute_level_progress(6, 1061)
        self.assertFalse(unaligned["range_aligned"])
        self.assertGreaterEqual(unaligned["progress_pct"], 0.0)
        self.assertLessEqual(unaligned["progress_pct"], 100.0)

    def test_get_gc_level_tier_maps_all_five_tiers(self):
        from analytics.gc_levels import get_gc_level_tier

        self.assertEqual(get_gc_level_tier(1)["tier"], "beginner")
        self.assertEqual(get_gc_level_tier(5)["tier"], "beginner")
        self.assertEqual(get_gc_level_tier(6)["tier"], "intermediate")
        self.assertEqual(get_gc_level_tier(10)["tier"], "intermediate")
        self.assertEqual(get_gc_level_tier(11)["tier"], "advanced")
        self.assertEqual(get_gc_level_tier(15)["tier"], "advanced")
        self.assertEqual(get_gc_level_tier(16)["tier"], "elite")
        self.assertEqual(get_gc_level_tier(19)["tier"], "elite")
        self.assertEqual(get_gc_level_tier(20)["tier"], "pro")
        self.assertEqual(get_gc_level_tier(21)["tier"], "pro")


class TestGcLevelsDatabaseAndExport(unittest.TestCase):
    def _seed_temp_db(self, db_path: str) -> None:
        from database import init_db, save_player

        init_db(db_path)
        save_player(
            {
                "player_id": 108698,
                "nick": "KrannDy",
                "level": None,
                "is_main_user": 1,
                "avatar_url": "https://example.com/k.jpg",
            },
            db_path=db_path,
        )
        save_player(
            {
                "player_id": 87484,
                "nick": "Aquarista",
                "level": None,
                "is_main_user": 0,
                "avatar_url": "",
            },
            db_path=db_path,
        )
        save_player(
            {
                "player_id": 2492447,
                "nick": "Coquinha",
                "level": 6,
                "is_main_user": 0,
                "avatar_url": "https://example.com/c.jpg",
            },
            db_path=db_path,
        )

        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        # KrannDy: 6 GC matches in 2026-12, latest is 2006 (2392 pts, +16)
        kr_matches = [
            ("2001", 108698, "2026-11", "de_mirage", 1, 2320, 12, "2026-11-28T20:00:00Z", 12),
            ("2002", 108698, "2026-12", "de_inferno", 0, 2308, -12, "2026-12-10T20:00:00Z", -12),
            ("2003", 108698, "2026-12", "de_cache", 1, 2330, 22, "2026-12-15T20:00:00Z", 22),
            ("2004", 108698, "2026-12", "de_nuke", 1, 2350, 20, "2026-12-20T20:00:00Z", 20),
            ("2005", 108698, "2026-12", "de_mirage", 1, 2376, 26, "2026-12-25T20:00:00Z", 26),
            ("2006", 108698, "2026-12", "de_dust2", 1, 2392, 16, "2026-12-27T21:00:00Z", 16),
        ]
        for mid, pid, mo, mp, win, rp, rd, played, rpts in kr_matches:
            cur.execute(
                """
                INSERT INTO matches (
                    match_id, player_id, month, map, platform, win,
                    rating_player, rating_diff, played_at, rating_points
                ) VALUES (?, ?, ?, ?, 'GC', ?, ?, ?, ?, ?)
                """,
                (mid, pid, mo, mp, win, rp, rd, played, rpts),
            )
        # KrannDy scoreboard only on latest match with streak
        cur.execute(
            """
            INSERT INTO gc_match_scoreboard (
                match_id, player_id, nick, level, avatar_url, is_core_squad,
                rating_points, has_win_streak
            ) VALUES ('2006', 108698, 'KrannDy', 16, 'https://example.com/k_sb.jpg', 1, 16, 1)
            """
        )

        # Aquarista: older scoreboard (Lv 16), latest match has no scoreboard and dropped to 2270
        cur.execute(
            """
            INSERT INTO matches (
                match_id, player_id, month, map, platform, win,
                rating_player, rating_diff, played_at, rating_points
            ) VALUES ('2005', 87484, '2026-12', 'de_mirage', 'GC', 1, 2295, 15, '2026-12-25T20:00:00Z', 15)
            """
        )
        cur.execute(
            """
            INSERT INTO matches (
                match_id, player_id, month, map, platform, win,
                rating_player, rating_diff, played_at, rating_points
            ) VALUES ('2007', 87484, '2026-12', 'de_dust2', 'GC', 0, 2270, -25, '2026-12-30T20:00:00Z', 0)
            """
        )
        cur.execute(
            """
            INSERT INTO gc_match_scoreboard (
                match_id, player_id, nick, level, avatar_url, is_core_squad,
                rating_points, has_win_streak
            ) VALUES ('2005', 87484, 'Aquarista', 16, 'https://example.com/a_sb.jpg', 1, 15, 0)
            """
        )

        # Coquinha: inactive (2026-01), no scoreboard, stored level 6, points 1061
        cur.execute(
            """
            INSERT INTO matches (
                match_id, player_id, month, map, platform, win,
                rating_player, rating_diff, played_at, rating_points
            ) VALUES ('1001', 2492447, '2026-01', 'de_mirage', 'GC', 0, 1061, -10, '', 0)
            """
        )
        conn.commit()
        conn.close()

    def test_get_gc_levels_snapshot_returns_expected_fields(self):
        from database import get_gc_levels_snapshot

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_gc.db")
            self._seed_temp_db(db_path)

            rows = get_gc_levels_snapshot(db_path=db_path)
            by_nick = {r["nick"]: r for r in rows}

            self.assertEqual(set(by_nick.keys()), {"KrannDy", "Aquarista", "Coquinha"})

            kr = by_nick["KrannDy"]
            self.assertEqual(kr["current_points"], 2392)
            self.assertEqual(kr["last_match_diff"], 16)
            self.assertEqual(kr["recent_5_delta"], -12 + 22 + 20 + 26 + 16)
            self.assertEqual(len(kr["recent_matches"]), 5)
            self.assertEqual(kr["recent_matches"][0]["match_id"], "2006")
            self.assertEqual(kr["peak_points"], 2392)
            self.assertEqual(kr["min_points"], 2308)
            self.assertEqual(kr["total_gc_matches"], 6)
            self.assertAlmostEqual(kr["gc_win_rate"], 83.3, places=1)
            self.assertEqual(kr["last_sb_level"], 16)
            self.assertTrue(kr["last_sb_is_latest"])
            self.assertEqual(kr["avatar_url"], "https://example.com/k_sb.jpg")
            self.assertEqual(kr["has_win_streak"], 1)
            self.assertTrue(kr["is_active"])
            self.assertEqual(kr["month_delta"], -12 + 22 + 20 + 26 + 16)
            self.assertEqual(kr["month_matches"], 5)

            aq = by_nick["Aquarista"]
            self.assertEqual(aq["current_points"], 2270)
            self.assertEqual(aq["last_match_diff"], -25)
            self.assertEqual(aq["last_sb_level"], 16)
            self.assertFalse(aq["last_sb_is_latest"])
            self.assertTrue(aq["is_active"])

            cq = by_nick["Coquinha"]
            self.assertEqual(cq["current_points"], 1061)
            self.assertEqual(cq["stored_level"], 6)
            self.assertIsNone(cq["last_sb_level"])
            self.assertFalse(cq["is_active"])

    def test_build_gc_levels_payload_sorts_summarizes_and_is_immutable(self):
        from export_site_data import build_gc_levels_payload

        raw_players = [
            {
                "nick": "Art",
                "player_id": 108939,
                "avatar_url": "",
                "stored_level": None,
                "current_points": 1909,
                "last_match_diff": -18,
                "last_match_win": 0,
                "last_played_at": "2026-12-30T20:00:00Z",
                "last_month": "2026-12",
                "last_sb_level": 12,
                "last_sb_is_latest": True,
                "has_win_streak": 0,
                "recent_matches": [],
                "recent_5_delta": -10,
                "month_delta": 5,
                "month_matches": 10,
                "peak_points": 2008,
                "min_points": 1686,
                "total_gc_matches": 702,
                "gc_wins": 360,
                "gc_win_rate": 51.3,
                "is_active": True,
                "latest_month": "2026-12",
            },
            {
                "nick": "KrannDy",
                "player_id": 108698,
                "avatar_url": "",
                "stored_level": None,
                "current_points": 2392,
                "last_match_diff": 16,
                "last_match_win": 1,
                "last_played_at": "2026-12-27T21:22:14Z",
                "last_month": "2026-12",
                "last_sb_level": 16,
                "last_sb_is_latest": True,
                "has_win_streak": 1,
                "recent_matches": [],
                "recent_5_delta": 42,
                "month_delta": 30,
                "month_matches": 8,
                "peak_points": 2424,
                "min_points": 1920,
                "total_gc_matches": 587,
                "gc_wins": 310,
                "gc_win_rate": 52.8,
                "is_active": True,
                "latest_month": "2026-12",
            },
            {
                "nick": "Coquinha",
                "player_id": 2492447,
                "avatar_url": "",
                "stored_level": 6,
                "current_points": 1061,
                "last_match_diff": -10,
                "last_match_win": 0,
                "last_played_at": "",
                "last_month": "2026-01",
                "last_sb_level": None,
                "last_sb_is_latest": False,
                "has_win_streak": 0,
                "recent_matches": [],
                "recent_5_delta": float("nan"),
                "month_delta": 0,
                "month_matches": 0,
                "peak_points": 1500,
                "min_points": 1061,
                "total_gc_matches": 27,
                "gc_wins": 8,
                "gc_win_rate": 29.6,
                "is_active": False,
                "latest_month": "2026-12",
            },
        ]
        snapshot = json.dumps(raw_players, default=str)

        payload = build_gc_levels_payload(raw_players)

        # Ensure input was not mutated
        self.assertEqual(json.dumps(raw_players, default=str), snapshot)

        self.assertEqual([p["nick"] for p in payload["players"]], ["KrannDy", "Art", "Coquinha"])
        self.assertEqual([p["rank"] for p in payload["players"]], [1, 2, 3])
        self.assertEqual(payload["players"][0]["level"], 16)
        self.assertEqual(payload["players"][0]["tier"]["tier"], "elite")
        self.assertEqual(payload["players"][0]["progress"]["points_to_next"], 18)
        self.assertEqual(payload["players"][2]["recent_5_delta"], 0)
        self.assertFalse(payload["players"][2]["progress"]["range_aligned"])

        summary = payload["summary"]
        self.assertEqual(summary["active_count"], 2)
        self.assertEqual(summary["total_count"], 3)
        self.assertEqual(summary["latest_month"], "2026-12")
        self.assertEqual(summary["squad_avg_points"], 2150)
        self.assertAlmostEqual(summary["squad_avg_level"], 14.0, places=1)
        self.assertEqual(summary["highest_player"]["nick"], "KrannDy")
        self.assertEqual(summary["hottest_player"]["nick"], "KrannDy")
        self.assertEqual(summary["closest_to_level_up"]["nick"], "KrannDy")
        self.assertEqual(summary["closest_to_level_up"]["points_to_next"], 18)

    def test_build_gc_levels_payload_infers_when_older_scoreboard_left_range(self):
        from export_site_data import build_gc_levels_payload

        raw_players = [
            {
                "nick": "Aquarista",
                "player_id": 87484,
                "avatar_url": "",
                "stored_level": None,
                "current_points": 2270,
                "last_match_diff": -25,
                "last_match_win": 0,
                "last_played_at": "2026-12-30T20:00:00Z",
                "last_month": "2026-12",
                "last_sb_level": 16,
                "last_sb_is_latest": False,
                "has_win_streak": 0,
                "recent_matches": [],
                "recent_5_delta": -25,
                "month_delta": -10,
                "month_matches": 2,
                "peak_points": 2458,
                "min_points": 1810,
                "total_gc_matches": 570,
                "gc_wins": 290,
                "gc_win_rate": 50.9,
                "is_active": True,
                "latest_month": "2026-12",
            }
        ]
        payload = build_gc_levels_payload(raw_players)
        self.assertEqual(payload["players"][0]["level"], 15)
        self.assertEqual(payload["players"][0]["level_source"], "estimated")

    def test_export_all_site_data_writes_gc_levels_json(self):
        from export_site_data import export_all_site_data

        with tempfile.TemporaryDirectory() as tmpdir:
            summary = export_all_site_data(data_dir=tmpdir)
            fpath = os.path.join(tmpdir, "gc-levels.json")
            self.assertTrue(os.path.exists(fpath))
            with open(fpath, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertIn("generatedAt", data)
            self.assertIn("summary", data)
            self.assertIn("players", data)
            self.assertGreater(len(data["players"]), 0)
            self.assertIn("gcLevels", summary)


if __name__ == "__main__":
    unittest.main()
