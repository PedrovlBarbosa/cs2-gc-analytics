import json
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd


SAMPLE_LEETIFY_PROFILE = {
    "privacy_mode": "public",
    "winrate": 0.542,
    "total_matches": 512,
    "first_match_date": "2023-02-05T20:11:46.424Z",
    "bans": [{"platform": "faceit", "platform_nickname": "old", "banned_since": "2024-01-01"}],
    "recent_teammates": [{"steam64_id": "76561198135651044", "recent_matches_count": 14}],
    "recent_matches": [
        {
            "id": "pm-2",
            "finished_at": "2026-12-27T20:00:00Z",
            "data_source": "matchmaking",
            "outcome": "win",
            "rank": 16250,
            "rank_type": "premier",
            "map_name": "de_mirage",
            "leetify_rating": 0.032,
            "score": [13, 8],
        },
        {
            "id": "pm-1",
            "finished_at": "2026-12-20T20:00:00Z",
            "data_source": "matchmaking",
            "outcome": "loss",
            "rank": 15900,
            "rank_type": "premier",
            "map_name": "de_inferno",
            "leetify_rating": -0.015,
            "score": [9, 13],
        },
    ],
    "ranks": {
        "leetify": 0.85,
        "premier": 16250,
        "faceit": 8,
        "faceit_elo": 1680,
        "wingman": 4,
        "renown": 0,
        "competitive": [
            {"map_name": "de_nuke", "rank": 13},
            {"map_name": "de_mirage", "rank": 12},
            {"map_name": "de_cache", "rank": 0},
        ],
    },
    "rating": {
        "aim": 86.2,
        "positioning": 75.4,
        "utility": 60.1,
        "clutch": 0.112,
        "opening": 0.041,
        "ct_leetify": 0.018,
        "t_leetify": 0.025,
    },
    "stats": {
        "accuracy_enemy_spotted": 0.38,
        "accuracy_head": 0.21,
        "counter_strafing_good_shots_ratio": 0.86,
        "ct_opening_aggression_success_rate": 0.61,
        "ct_opening_duel_success_percentage": 0.54,
        "t_opening_aggression_success_rate": 0.69,
        "t_opening_duel_success_percentage": 0.51,
        "flashbang_hit_foe_avg_duration": 2.8,
        "flashbang_hit_foe_per_flashbang": 0.72,
        "flashbang_hit_friend_per_flashbang": 0.45,
        "flashbang_leading_to_kill": 5.9,
        "flashbang_thrown": 6.5,
        "he_foes_damage_avg": 9.1,
        "he_friends_damage_avg": 0.4,
        "preaim": 7.9,
        "reaction_time_ms": 530,
        "spray_accuracy": 0.44,
        "trade_kills_success_percentage": 0.45,
        "traded_deaths_success_percentage": 0.62,
        "trade_kill_opportunities_per_round": 0.33,
        "utility_on_death_avg": 320.0,
    },
}

SAMPLE_PLAYER_STAT = {
    "steam64_id": "76561198063961202",
    "total_kills": 22,
    "total_deaths": 14,
    "total_assists": 6,
    "total_damage": 2150,
    "total_hs_kills": 11,
    "dpr": 102.4,
    "rounds_count": 21,
    "rounds_won": 13,
    "rounds_lost": 8,
    "rounds_survived": 7,
    "rounds_survived_percentage": 0.333,
    "reaction_time": 0.52,
    "preaim": 7.5,
    "accuracy": 0.24,
    "accuracy_enemy_spotted": 0.39,
    "accuracy_head": 0.22,
    "spray_accuracy": 0.46,
    "shots_fired": 280,
    "shots_fired_enemy_spotted": 160,
    "shots_hit_foe": 67,
    "shots_hit_foe_head": 15,
    "shots_hit_friend": 4,
    "shots_hit_friend_head": 1,
    "counter_strafing_shots_good": 82,
    "counter_strafing_shots_bad": 14,
    "counter_strafing_shots_good_ratio": 0.854,
    "flashbang_hit_foe": 9,
    "flashbang_hit_friend": 2,
    "flashbang_leading_to_kill": 3,
    "flashbang_hit_foe_avg_duration": 2.9,
    "flashbang_thrown": 10,
    "flash_assist": 2,
    "he_foes_damage_avg": 11.2,
    "he_friends_damage_avg": 2.0,
    "he_thrown": 5,
    "molotov_thrown": 6,
    "smoke_thrown": 8,
    "utility_on_death_avg": 290.0,
    "leetify_rating": 0.045,
    "ct_leetify_rating": 0.032,
    "t_leetify_rating": 0.058,
    "mvps": 4,
    "multi2k": 3,
    "multi3k": 1,
    "multi4k": 1,
    "multi5k": 0,
    "trade_kill_opportunities": 8,
    "trade_kill_attempts": 6,
    "trade_kills_succeed": 4,
    "trade_kill_opportunities_per_round": 0.38,
    "trade_kill_attempts_percentage": 0.75,
    "trade_kills_success_percentage": 0.50,
    "traded_death_opportunities": 7,
    "traded_death_attempts": 5,
    "traded_deaths_succeed": 4,
    "traded_death_attempts_percentage": 0.71,
    "traded_deaths_success_percentage": 0.57,
}


class TestLeetifyExpanded(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_leet_exp.db")
        import database

        database.init_db(self.db_path)
        database.save_player(
            {"player_id": 108698, "nick": "KrannDy", "level": 16, "is_main_user": 1, "steam_id": "76561198063961202"},
            db_path=self.db_path,
        )
        database.save_player(
            {"player_id": 108940, "nick": "Kinha", "level": 16, "is_main_user": 0, "steam_id": "76561198135651044"},
            db_path=self.db_path,
        )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_init_db_adds_extended_leetify_columns_idempotently(self):
        import database

        database.init_db(self.db_path)
        conn = sqlite3.connect(self.db_path)
        m_cols = {r[1] for r in conn.execute("PRAGMA table_info(matches)").fetchall()}
        lp_cols = {r[1] for r in conn.execute("PRAGMA table_info(leetify_profiles)").fetchall()}
        conn.close()

        for col in (
            "has_banned_player",
            "leetify_assists",
            "leetify_damage",
            "leetify_rounds_count",
            "leetify_rounds_won",
            "leetify_rounds_lost",
            "leetify_rounds_survived",
            "shots_fired_leetify",
            "shots_fired_enemy_spotted",
            "shots_hit_foe",
            "shots_hit_foe_head",
            "shots_hit_friend",
            "shots_hit_friend_head",
            "cs_shots_good",
            "cs_shots_bad",
            "trade_kill_opps",
            "trade_kill_attempts_cnt",
            "trade_kills_succeed",
            "traded_death_opps",
            "traded_death_attempts_cnt",
            "traded_deaths_succeed",
        ):
            self.assertIn(col, m_cols, f"Missing {col} in matches")

        for col in ("bans_json", "recent_teammates_json", "recent_matches_json"):
            self.assertIn(col, lp_cols, f"Missing {col} in leetify_profiles")

    def test_parse_leetify_profile_and_player_stat_extract_all_new_fields(self):
        from leetify_collector import parse_leetify_player_stat, parse_leetify_profile

        prof = parse_leetify_profile(SAMPLE_LEETIFY_PROFILE)
        self.assertEqual(len(prof["bans"]), 1)
        self.assertEqual(prof["recent_teammates"][0]["steam64_id"], "76561198135651044")
        self.assertEqual(len(prof["recent_matches"]), 2)
        self.assertEqual(prof["recent_matches"][0]["rank"], 16250)
        self.assertEqual(prof["recent_matches"][0]["rank_type"], "premier")
        self.assertAlmostEqual(prof["stat_ct_opening_aggression"], 61.0, places=1)
        self.assertAlmostEqual(prof["stat_t_opening_aggression"], 69.0, places=1)

        ps = parse_leetify_player_stat(SAMPLE_PLAYER_STAT)
        self.assertEqual(ps["leetify_assists"], 6)
        self.assertEqual(ps["leetify_damage"], 2150)
        self.assertEqual(ps["leetify_rounds_count"], 21)
        self.assertEqual(ps["leetify_rounds_won"], 13)
        self.assertEqual(ps["leetify_rounds_lost"], 8)
        self.assertEqual(ps["leetify_rounds_survived"], 7)
        self.assertEqual(ps["shots_fired_leetify"], 280)
        self.assertEqual(ps["shots_fired_enemy_spotted"], 160)
        self.assertEqual(ps["shots_hit_foe"], 67)
        self.assertEqual(ps["shots_hit_foe_head"], 15)
        self.assertEqual(ps["shots_hit_friend"], 4)
        self.assertEqual(ps["shots_hit_friend_head"], 1)
        self.assertEqual(ps["cs_shots_good"], 82)
        self.assertEqual(ps["cs_shots_bad"], 14)
        self.assertEqual(ps["trade_kill_opps"], 8)
        self.assertEqual(ps["trade_kill_attempts_cnt"], 6)
        self.assertEqual(ps["trade_kills_succeed"], 4)
        self.assertEqual(ps["traded_death_opps"], 7)
        self.assertEqual(ps["traded_death_attempts_cnt"], 5)
        self.assertEqual(ps["traded_deaths_succeed"], 4)

    def test_sync_steam_matches_propagates_has_banned_player_and_backfills_known(self):
        import leetify_collector as lc

        fake_matches = [
            {
                "id": "known_steam_ban",
                "data_source": "matchmaking",
                "finished_at": "2026-12-27T20:00:00Z",
                "map_name": "de_mirage",
                "has_banned_player": True,
                "stats": [{**SAMPLE_PLAYER_STAT}],
            },
            {
                "id": "new_steam_ban",
                "data_source": "matchmaking",
                "finished_at": "2026-12-27T21:00:00Z",
                "map_name": "de_nuke",
                "has_banned_player": True,
                "stats": [{**SAMPLE_PLAYER_STAT}],
            },
        ]

        with patch.object(lc, "SQUAD_PLAYERS", {"KrannDy": {"player_id": 108698, "steam_id": "76561198063961202"}}), \
             patch.object(lc, "get_known_match_ids", return_value={"steam_known_steam_ban"}), \
             patch.object(lc, "fetch_player_steam_matches", return_value=fake_matches), \
             patch.object(lc, "backfill_match_played_at", return_value=True), \
             patch.object(lc, "enrich_gc_match_telemetry", return_value=True) as mock_enrich, \
             patch.object(lc, "save_matches") as mock_save, \
             patch.object(lc, "recalculate_steam_monthly_stats"), \
             patch.object(lc, "sync_leetify_profiles", return_value=0):
            lc.sync_steam_matches(db_path=self.db_path, enrich_gc=True, force_all=False)

        mock_enrich.assert_called_once()
        self.assertEqual(mock_enrich.call_args.args[2]["has_banned_player"], 1)
        self.assertEqual(mock_enrich.call_args.args[2]["shots_hit_friend"], 4)

        saved = mock_save.call_args.args[0]
        self.assertEqual(saved[0]["has_banned_player"], 1)
        self.assertEqual(saved[0]["shots_hit_friend_head"], 1)

    def test_db_aggregations_and_exports_include_map_ranks_friendly_fire_banned_and_premier_history(self):
        import database
        from leetify_collector import parse_leetify_player_stat, parse_leetify_profile
        from export_site_data import build_matches_list, export_leetify_data

        parsed_prof = parse_leetify_profile(SAMPLE_LEETIFY_PROFILE)
        database.save_leetify_profile(108698, "76561198063961202", parsed_prof, db_path=self.db_path)

        ps = parse_leetify_player_stat(SAMPLE_PLAYER_STAT)
        database.save_matches(
            [
                {
                    "match_id": "steam_101",
                    "player_id": 108698,
                    "month": "2026-12",
                    "team_name_a": "Seu Time",
                    "score_a": 13,
                    "team_name_b": "Adversário",
                    "score_b": 8,
                    "win": 1,
                    "map": "de_mirage",
                    "match_type": "premier",
                    "platform": "STEAM",
                    "has_banned_player": 1,
                    **ps,
                }
            ],
            db_path=self.db_path,
        )

        tel = database.get_telemetry_stats(db_path=self.db_path)
        self.assertFalse(tel.empty)
        row = tel.iloc[0]
        self.assertEqual(int(row["banned_matches_count"]), 1)
        self.assertEqual(int(row["total_shots_hit_friend"]), 4)
        self.assertEqual(int(row["total_shots_hit_friend_head"]), 1)
        self.assertEqual(int(row["total_he_thrown"]), 5)
        self.assertEqual(int(row["total_molotov_thrown"]), 6)
        self.assertEqual(int(row["total_smoke_thrown"]), 8)
        self.assertEqual(int(row["total_flash_thrown"]), 10)
        self.assertEqual(int(row["total_cs_shots_good"]), 82)
        self.assertEqual(int(row["total_cs_shots_bad"]), 14)

        matches_df = database.get_matches_by_month(None, None, platform="STEAM", db_path=self.db_path)
        mlist = build_matches_list(matches_df, limit=10)
        self.assertEqual(mlist[0]["has_banned_player"], 1)
        self.assertEqual(mlist[0]["squad"][0]["assists"], 6)
        self.assertEqual(mlist[0]["squad"][0]["mvps"], 4)

        with patch("export_site_data.get_all_months", return_value=["2026-12"]), \
             patch("export_site_data.get_telemetry_stats", return_value=tel), \
             patch("export_site_data.get_leetify_profiles", return_value=database.get_leetify_profiles(db_path=self.db_path)), \
             patch("export_site_data.get_all_players", return_value=database.get_all_players(db_path=self.db_path)):
            out_path = os.path.join(self.tmpdir.name, "leetify.json")
            payload = export_leetify_data(output_path=out_path)

        prof = payload["profiles"][0]
        self.assertEqual([r["map_name"] for r in prof["competitive_ranks"]], ["de_nuke", "de_mirage"])
        self.assertEqual(len(prof["premier_history"]), 2)
        # Chronological order: 2026-12-20 before 2026-12-27
        self.assertEqual(prof["premier_history"][0]["rank"], 15900)
        self.assertEqual(prof["premier_history"][1]["rank"], 16250)
        self.assertEqual(prof["recent_teammates"][0]["nick"], "Kinha")
        self.assertEqual(len(prof["bans"]), 1)
        self.assertAlmostEqual(prof["stat_ct_opening_aggression"], 61.0, places=1)


if __name__ == "__main__":
    unittest.main()
