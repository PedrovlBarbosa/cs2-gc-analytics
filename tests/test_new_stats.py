import json
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import pandas as pd


SAMPLE_GC_STATS_PAYLOAD = {
    "status": "pronto",
    "subscriber": True,
    "archetype": {
        "key": "solid_win",
        "params": {"scoreA": 8, "scoreB": 13, "winner": "B"},
    },
    "insights": [
        {
            "slot": 0,
            "key": "biggest_rivalry",
            "params": {"k1": 6, "k2": 4, "p1": "108698", "p2": "2082974"},
        },
        {
            "slot": 1,
            "key": "against_all_odds",
            "params": {"chance": 0.0259, "round": 1, "winner": "A"},
        },
        {
            "slot": 2,
            "key": "match_points_saved",
            "params": {"round": 20, "saved": 2, "team": "A"},
        },
    ],
    "rounds": [
        {
            "round": 1,
            "winnerTeam": "A",
            "economy": {"A": {"type": "pistol", "value": 3950}, "B": {"type": "pistol", "value": 4050}},
        },
        {
            "round": 2,
            "winnerTeam": "B",
            "economy": {"A": {"type": "eco", "value": 2000}, "B": {"type": "buy", "value": 15000}},
        },
        {
            "round": 13,
            "winnerTeam": "B",
            "economy": {"A": {"type": "pistol", "value": 4000}, "B": {"type": "pistol", "value": 4000}},
        },
    ],
    "scoreboard": {
        "108698": {
            "kills": 20,
            "assists": 5,
            "deaths": 14,
            "adr": 92.5,
            "kdr": 1.43,
            "kast": 76,
            "survived": 7,
            "flashAssists": 2,
            "multiKills": 5,
            "firstKills": 3,
            "roundsWithKills": [6, 3, 1, 1, 0],
            "headshots": 9,
            "headshotRate": 45,
            "defuses": 1,
            "plants": 2,
            "roundsPlayed": 21,
        }
    },
    "players": {
        "108698": {
            "team": "A",
            "row": {
                "general": {"rating": 1.28, "roundSwing": 0.052},
                "entries": {"duels": 5, "won": 3, "lost": 2, "successRate": 60.0, "perRound": 0.24},
                "trades": {"made": 6, "tradedDeaths": 2, "tradedRate": 14.3, "avgTime": 2.4},
                "clutch": {
                    "situations": 4,
                    "won": 1,
                    "rate": 25.0,
                    "oneVsOneWon": 1,
                    "oneVsOneTotal": 2,
                    "oneVsManyWon": 0,
                    "oneVsManyTotal": 2,
                    "biggestComeback": 1,
                },
                "solo": {
                    "isolatedT": 53.1,
                    "isolatedCt": 29.2,
                    "kills": 3,
                    "killsPerRound": 0.14,
                },
                "utility": {
                    "damage": 145,
                    "flashAssists": 2,
                    "enemiesFlashed": 9,
                    "alliesFlashed": 3,
                    "grenades": 32,
                    "damagePerGrenade": 4.5,
                },
                "aim": {
                    "accuracy": 24.1,
                    "headshotRate": 45.0,
                    "headAccuracy": 15.2,
                    "killsPerRound": 0.95,
                    "mainWeapon": "AK-47",
                },
            },
            "details": {
                "entries": {
                    "wonCt": 2,
                    "totalCt": 3,
                    "wonT": 1,
                    "totalT": 2,
                    "roundsWonAfterOpening": 2,
                    "openingDeaths": 2,
                },
                "trades": {"untradedDeaths": 12, "tradesCt": 4, "tradesT": 2},
                "utility": {"flashes": 13, "smokes": 11},
                "aim": {
                    "shots": 262,
                    "hits": {"head": 9, "chest": 22, "stomach": 16, "arms": 6, "legs": 10},
                },
            },
            "archetype": {"key": "fearless", "tier": "solid", "value": 7},
            "profile": {
                "opening": 1.12,
                "trading": 1.08,
                "closing": 1.20,
                "sniping": 0.40,
                "utility": 0.85,
                "fragging": 1.32,
                "solo": 1.01,
            },
        }
    },
}


class TestNewStatsDatabase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test.db")
        import database

        database.init_db(self.db_path)
        database.save_player(
            {"player_id": 108698, "nick": "KrannDy", "level": 17, "is_main_user": 1, "steam_id": "76561198063961202"},
            db_path=self.db_path,
        )
        database.save_matches(
            [
                {
                    "match_id": "28561375",
                    "player_id": 108698,
                    "month": "2026-12",
                    "team_name_a": "Time A",
                    "score_a": 8,
                    "team_name_b": "Time B",
                    "score_b": 13,
                    "win": 0,
                    "map": "de_mirage",
                    "platform": "GC",
                }
            ],
            db_path=self.db_path,
        )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_init_db_creates_new_tables_and_is_idempotent(self):
        import database

        # Second init_db call must succeed cleanly (idempotent migrations)
        database.init_db(self.db_path)

        conn = sqlite3.connect(self.db_path)
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        self.assertIn("gc_match_insights", tables)
        self.assertIn("leetify_profiles", tables)

        sb_cols = {r[1] for r in conn.execute("PRAGMA table_info(gc_match_scoreboard)").fetchall()}
        for col in (
            "solo_isolated_t", "solo_isolated_ct", "solo_kills", "solo_kills_per_round",
            "profile_opening", "profile_trading", "profile_closing", "profile_sniping",
            "profile_utility", "profile_fragging", "profile_solo",
            "archetype_key", "archetype_tier", "archetype_value",
            "entry_won_ct", "entry_total_ct", "entry_won_t", "entry_total_t",
            "rounds_won_after_opening", "opening_deaths",
            "untraded_deaths", "trades_ct", "trades_t",
            "allies_flashed", "flashes_thrown", "smokes_thrown",
            "aim_shots", "hit_head", "hit_chest", "hit_stomach", "hit_arms", "hit_legs",
            "rounds_played", "rounds_survived", "multi_2k", "multi_3k", "multi_4k", "multi_5k",
        ):
            self.assertIn(col, sb_cols, f"Missing {col} in gc_match_scoreboard")

        m_cols = {r[1] for r in conn.execute("PRAGMA table_info(matches)").fetchall()}
        for col in (
            "solo_isolated_t", "profile_opening", "archetype_key", "hit_chest", "multi_2k",
            "accuracy_enemy_spotted", "accuracy_head", "accuracy_general",
            "flash_leading_to_kill", "flash_hit_foe", "flash_hit_friend",
            "flash_thrown_leetify", "flash_assist_leetify",
            "he_friends_damage_avg", "he_thrown_leetify", "molotov_thrown_leetify", "smoke_thrown_leetify",
            "rounds_survived_pct", "trade_kill_opp_per_round", "trade_kill_attempts_pct", "traded_death_attempts_pct",
            "mvps", "leetify_2k", "leetify_3k", "leetify_4k", "leetify_5k",
        ):
            self.assertIn(col, m_cols, f"Missing {col} in matches")
        conn.close()

    def test_save_and_get_gc_match_details_and_insights(self):
        import database

        database.save_gc_match_details("28561375", SAMPLE_GC_STATS_PAYLOAD, lobby_data=None, db_path=self.db_path)

        sb = database.get_gc_match_scoreboard("28561375", db_path=self.db_path)
        self.assertEqual(len(sb), 1)
        row = sb.iloc[0]
        self.assertAlmostEqual(row["solo_isolated_t"], 53.1, places=1)
        self.assertAlmostEqual(row["solo_isolated_ct"], 29.2, places=1)
        self.assertEqual(int(row["solo_kills"]), 3)
        self.assertAlmostEqual(row["profile_opening"], 1.12, places=2)
        self.assertAlmostEqual(row["profile_solo"], 1.01, places=2)
        self.assertEqual(row["archetype_key"], "fearless")
        self.assertEqual(row["archetype_tier"], "solid")
        self.assertEqual(int(row["entry_won_ct"]), 2)
        self.assertEqual(int(row["entry_total_t"]), 2)
        self.assertEqual(int(row["rounds_won_after_opening"]), 2)
        self.assertEqual(int(row["untraded_deaths"]), 12)
        self.assertEqual(int(row["trades_ct"]), 4)
        self.assertEqual(int(row["allies_flashed"]), 3)
        self.assertEqual(int(row["flashes_thrown"]), 13)
        self.assertEqual(int(row["smokes_thrown"]), 11)
        self.assertEqual(int(row["aim_shots"]), 262)
        self.assertEqual(int(row["hit_head"]), 9)
        self.assertEqual(int(row["hit_chest"]), 22)
        self.assertEqual(int(row["hit_stomach"]), 16)
        self.assertEqual(int(row["hit_arms"]), 6)
        self.assertEqual(int(row["hit_legs"]), 10)
        self.assertEqual(int(row["rounds_played"]), 21)
        self.assertEqual(int(row["rounds_survived"]), 7)
        self.assertEqual(int(row["multi_2k"]), 3)
        self.assertEqual(int(row["multi_3k"]), 1)
        self.assertEqual(int(row["multi_4k"]), 1)
        self.assertEqual(int(row["multi_5k"]), 0)

        insights = database.get_gc_match_insights("28561375", db_path=self.db_path)
        self.assertIsNotNone(insights)
        self.assertEqual(insights["match_archetype_key"], "solid_win")
        self.assertEqual(insights["match_archetype_params"]["winner"], "B")
        self.assertEqual(len(insights["insights"]), 3)
        self.assertEqual(insights["rounds_count"], 3)
        self.assertEqual(insights["pistol_wins_a"], 1)
        self.assertEqual(insights["pistol_wins_b"], 1)

        bulk = database.get_all_gc_match_insights(db_path=self.db_path)
        self.assertIn("28561375", bulk)

    def test_get_gc_advanced_squad_stats_includes_new_aggregates_and_top_archetype(self):
        import database

        database.save_gc_match_details("28561375", SAMPLE_GC_STATS_PAYLOAD, lobby_data=None, db_path=self.db_path)
        df = database.get_gc_advanced_squad_stats(month="2026-12", db_path=self.db_path)
        self.assertEqual(len(df), 1)
        r = df.iloc[0]
        self.assertAlmostEqual(r["avg_solo_isolated_t"], 53.1, places=1)
        self.assertAlmostEqual(r["avg_solo_isolated_ct"], 29.2, places=1)
        self.assertEqual(int(r["total_solo_kills"]), 3)
        self.assertAlmostEqual(r["avg_solo_kpr"], 0.14, places=2)
        self.assertAlmostEqual(r["avg_profile_opening"], 1.12, places=2)
        self.assertAlmostEqual(r["avg_profile_trading"], 1.08, places=2)
        self.assertAlmostEqual(r["avg_profile_closing"], 1.20, places=2)
        self.assertAlmostEqual(r["avg_profile_sniping"], 0.40, places=2)
        self.assertAlmostEqual(r["avg_profile_utility"], 0.85, places=2)
        self.assertAlmostEqual(r["avg_profile_fragging"], 1.32, places=2)
        self.assertAlmostEqual(r["avg_profile_solo"], 1.01, places=2)
        self.assertAlmostEqual(r["entry_ct_rate"], 66.7, places=1)
        self.assertAlmostEqual(r["entry_t_rate"], 50.0, places=1)
        self.assertAlmostEqual(r["opening_conversion_rate"], 66.7, places=1)
        self.assertEqual(int(r["total_untraded_deaths"]), 12)
        self.assertEqual(int(r["total_trades_ct"]), 4)
        self.assertEqual(int(r["total_trades_t"]), 2)
        self.assertEqual(int(r["total_allies_flashed"]), 3)
        self.assertAlmostEqual(r["avg_allies_flashed_per_match"], 3.0, places=1)
        self.assertEqual(int(r["total_flashes_thrown"]), 13)
        self.assertEqual(int(r["total_smokes_thrown"]), 11)
        self.assertEqual(int(r["total_aim_shots"]), 262)
        self.assertEqual(int(r["total_hit_head"]), 9)
        self.assertEqual(int(r["total_hit_chest"]), 22)
        self.assertEqual(int(r["total_hit_stomach"]), 16)
        self.assertEqual(int(r["total_hit_arms"]), 6)
        self.assertEqual(int(r["total_hit_legs"]), 10)
        self.assertEqual(int(r["total_2k"]), 3)
        self.assertEqual(int(r["total_3k"]), 1)
        self.assertEqual(int(r["total_4k"]), 1)
        self.assertEqual(int(r["total_5k"]), 0)
        self.assertAlmostEqual(r["avg_survival_rate"], 33.3, places=1)
        self.assertEqual(r["top_archetype_key"], "fearless")

    def test_save_and_get_leetify_profile_and_telemetry_join(self):
        import database

        profile = {
            "privacy_mode": "public",
            "winrate": 54.2,
            "total_matches": 782,
            "first_match_date": "2023-01-15T12:00:00Z",
            "rank_leetify": 4.5,
            "rank_premier": 18500,
            "rank_faceit": 10,
            "rank_faceit_elo": 2150,
            "rank_wingman": 12,
            "rank_renown": 0,
            "competitive_ranks": [{"map_name": "de_mirage", "rank": 15}],
            "rating_aim": 88.4,
            "rating_positioning": 74.2,
            "rating_utility": 65.1,
            "rating_clutch": 0.0412,
            "rating_opening": 0.0831,
            "rating_ct_leetify": 2.15,
            "rating_t_leetify": 1.85,
            "stat_accuracy_enemy_spotted": 31.4,
            "stat_accuracy_head": 18.2,
            "stat_counter_strafe": 82.5,
            "stat_ct_opening_aggression": 19.0,
            "stat_ct_opening_duel": 58.3,
            "stat_t_opening_aggression": 24.5,
            "stat_t_opening_duel": 51.1,
            "stat_flash_foe_avg_duration": 1.42,
            "stat_flash_foe_per_flash": 0.65,
            "stat_flash_friend_per_flash": 0.12,
            "stat_flash_leading_to_kill": 0.35,
            "stat_flash_thrown": 11.4,
            "stat_he_foes_damage_avg": 14.5,
            "stat_he_friends_damage_avg": 1.2,
            "stat_preaim": 8.4,
            "stat_reaction_time_ms": 448.0,
            "stat_spray_accuracy": 34.8,
            "stat_trade_kills_pct": 22.5,
            "stat_traded_deaths_pct": 19.3,
            "stat_trade_opp_per_round": 0.31,
            "stat_utility_on_death_avg": 165.0,
        }
        database.save_leetify_profile(108698, "76561198063961202", profile, db_path=self.db_path)

        profiles_df = database.get_leetify_profiles(db_path=self.db_path)
        self.assertEqual(len(profiles_df), 1)
        p = profiles_df.iloc[0]
        self.assertEqual(p["nick"], "KrannDy")
        self.assertEqual(int(p["rank_premier"]), 18500)
        self.assertEqual(int(p["rank_faceit"]), 10)
        self.assertAlmostEqual(p["rating_aim"], 88.4, places=1)
        self.assertAlmostEqual(p["stat_ct_opening_duel"], 58.3, places=1)

        # Save match telemetry with new fields
        database.save_matches(
            [
                {
                    "match_id": "steam_abc",
                    "player_id": 108698,
                    "month": "2026-12",
                    "map": "de_inferno",
                    "platform": "STEAM",
                    "win": 1,
                    "score_a": 13,
                    "score_b": 7,
                    "reaction_time": 430.0,
                    "leetify_rating": 3.2,
                    "accuracy_enemy_spotted": 33.0,
                    "accuracy_head": 19.0,
                    "accuracy_general": 24.5,
                    "flash_leading_to_kill": 2,
                    "flash_hit_foe": 7,
                    "flash_hit_friend": 1,
                    "flash_thrown_leetify": 12,
                    "flash_assist_leetify": 1,
                    "he_friends_damage_avg": 2.5,
                    "he_thrown_leetify": 5,
                    "molotov_thrown_leetify": 4,
                    "smoke_thrown_leetify": 8,
                    "rounds_survived_pct": 45.0,
                    "trade_kill_opp_per_round": 0.25,
                    "trade_kill_attempts_pct": 66.7,
                    "traded_death_attempts_pct": 50.0,
                    "mvps": 4,
                    "leetify_2k": 3,
                    "leetify_3k": 1,
                    "leetify_4k": 0,
                    "leetify_5k": 0,
                }
            ],
            db_path=self.db_path,
        )

        tel_df = database.get_telemetry_stats(month="2026-12", platform="STEAM", db_path=self.db_path)
        self.assertEqual(len(tel_df), 1)
        t = tel_df.iloc[0]
        self.assertAlmostEqual(t["avg_accuracy_spotted"], 33.0, places=1)
        self.assertAlmostEqual(t["avg_accuracy_head"], 19.0, places=1)
        self.assertAlmostEqual(t["avg_survival_pct"], 45.0, places=1)
        self.assertAlmostEqual(t["avg_flash_leading_to_kill"], 2.0, places=1)
        self.assertAlmostEqual(t["avg_flash_hit_friend"], 1.0, places=1)
        self.assertAlmostEqual(t["avg_he_friends_damage"], 2.5, places=1)
        self.assertEqual(int(t["total_leetify_2k"]), 3)
        self.assertEqual(int(t["total_leetify_3k"]), 1)
        self.assertEqual(int(t["total_mvps"]), 4)
        self.assertAlmostEqual(t["avg_aim"], 88.4, places=1)
        self.assertAlmostEqual(t["rating_aim"], 88.4, places=1)
        self.assertAlmostEqual(t["rating_positioning"], 74.2, places=1)
        self.assertAlmostEqual(t["rating_utility"], 65.1, places=1)
        self.assertEqual(int(t["rank_premier"]), 18500)
        self.assertEqual(int(t["rank_faceit"]), 10)
        self.assertEqual(int(t["rank_faceit_elo"]), 2150)
        self.assertAlmostEqual(t["stat_ct_opening_duel"], 58.3, places=1)
        self.assertAlmostEqual(t["stat_t_opening_duel"], 51.1, places=1)


class TestNewLeetifyCollector(unittest.TestCase):
    def test_parse_leetify_player_stat_extracts_all_new_fields(self):
        from leetify_collector import parse_leetify_player_stat

        raw_stat = {
            "total_kills": 20,
            "total_deaths": 12,
            "total_hs_kills": 10,
            "dpr": 91.2,
            "reaction_time": 0.445,
            "preaim": 7.8,
            "accuracy": 0.245,
            "accuracy_enemy_spotted": 0.342,
            "accuracy_head": 0.184,
            "spray_accuracy": 0.38,
            "counter_strafing_shots_good_ratio": 0.86,
            "flashbang_leading_to_kill": 3,
            "flashbang_hit_foe": 8,
            "flashbang_hit_friend": 2,
            "flashbang_thrown": 14,
            "flash_assist": 2,
            "he_friends_damage_avg": 1.8,
            "he_thrown": 6,
            "molotov_thrown": 5,
            "smoke_thrown": 9,
            "rounds_survived_percentage": 0.42,
            "trade_kill_opportunities_per_round": 0.28,
            "trade_kill_attempts_percentage": 0.75,
            "traded_death_attempts_percentage": 60.0,
            "mvps": 5,
            "multi2k": 4,
            "multi3k": 1,
            "multi4k": 1,
            "multi5k": 0,
        }
        parsed = parse_leetify_player_stat(raw_stat)
        self.assertAlmostEqual(parsed["accuracy_general"], 24.5, places=1)
        self.assertAlmostEqual(parsed["accuracy_enemy_spotted"], 34.2, places=1)
        self.assertAlmostEqual(parsed["accuracy_head"], 18.4, places=1)
        self.assertEqual(parsed["flash_leading_to_kill"], 3)
        self.assertEqual(parsed["flash_hit_foe"], 8)
        self.assertEqual(parsed["flash_hit_friend"], 2)
        self.assertEqual(parsed["flash_thrown_leetify"], 14)
        self.assertEqual(parsed["flash_assist_leetify"], 2)
        self.assertAlmostEqual(parsed["he_friends_damage_avg"], 1.8, places=1)
        self.assertEqual(parsed["he_thrown_leetify"], 6)
        self.assertEqual(parsed["molotov_thrown_leetify"], 5)
        self.assertEqual(parsed["smoke_thrown_leetify"], 9)
        self.assertAlmostEqual(parsed["rounds_survived_pct"], 42.0, places=1)
        self.assertAlmostEqual(parsed["trade_kill_opp_per_round"], 0.28, places=2)
        self.assertAlmostEqual(parsed["trade_kill_attempts_pct"], 75.0, places=1)
        self.assertAlmostEqual(parsed["traded_death_attempts_pct"], 60.0, places=1)
        self.assertEqual(parsed["mvps"], 5)
        self.assertEqual(parsed["leetify_2k"], 4)
        self.assertEqual(parsed["leetify_3k"], 1)
        self.assertEqual(parsed["leetify_4k"], 1)
        self.assertEqual(parsed["leetify_5k"], 0)

    def test_parse_leetify_profile_handles_ratios_and_missing_fields(self):
        from leetify_collector import parse_leetify_profile

        raw = {
            "privacy_mode": "public",
            "winrate": 0.562,
            "total_matches": 320,
            "first_match_date": "2024-05-01T00:00:00Z",
            "ranks": {
                "leetify": 2.34,
                "premier": 16400,
                "faceit": None,
                "faceit_elo": None,
                "wingman": 10,
                "renown": None,
                "competitive": [{"map_name": "de_dust2", "rank": 12}],
            },
            "rating": {
                "aim": 81.5,
                "positioning": 70.0,
                "utility": 62.3,
                "clutch": 0.03,
                "opening": 0.05,
                "ct_leetify": 0.025,
                "t_leetify": -0.012,
            },
            "stats": {
                "accuracy_enemy_spotted": 0.312,
                "accuracy_head": 17.5,
                "counter_strafing_good_shots_ratio": 0.84,
                "ct_opening_aggression_success_rate": 0.22,
                "ct_opening_duel_success_percentage": 59.4,
                "t_opening_aggression_success_rate": 0.19,
                "t_opening_duel_success_percentage": 0.48,
                "flashbang_hit_foe_avg_duration": 1.35,
                "flashbang_hit_foe_per_flashbang": 0.55,
                "flashbang_hit_friend_per_flashbang": 0.09,
                "flashbang_leading_to_kill": 0.33,
                "flashbang_thrown": 9.2,
                "he_foes_damage_avg": 12.4,
                "he_friends_damage_avg": 0.8,
                "preaim": 9.1,
                "reaction_time_ms": 472.5,
                "spray_accuracy": 0.36,
                "trade_kills_success_percentage": 0.24,
                "traded_deaths_success_percentage": 21.0,
                "trade_kill_opportunities_per_round": 0.27,
                "utility_on_death_avg": 190.0,
            },
        }
        p = parse_leetify_profile(raw)
        self.assertEqual(p["privacy_mode"], "public")
        self.assertAlmostEqual(p["winrate"], 56.2, places=1)
        self.assertEqual(p["rank_premier"], 16400)
        self.assertEqual(p["rank_faceit"], 0)
        self.assertEqual(p["rank_faceit_elo"], 0)
        self.assertAlmostEqual(p["rating_aim"], 81.5, places=1)
        self.assertAlmostEqual(p["rating_ct_leetify"], 2.5, places=2)
        self.assertAlmostEqual(p["rating_t_leetify"], -1.2, places=2)
        self.assertAlmostEqual(p["stat_accuracy_enemy_spotted"], 31.2, places=1)
        self.assertAlmostEqual(p["stat_accuracy_head"], 17.5, places=1)
        self.assertAlmostEqual(p["stat_ct_opening_duel"], 59.4, places=1)
        self.assertAlmostEqual(p["stat_t_opening_duel"], 48.0, places=1)
        self.assertAlmostEqual(p["stat_trade_kills_pct"], 24.0, places=1)
        self.assertAlmostEqual(p["stat_traded_deaths_pct"], 21.0, places=1)

    def test_sync_leetify_profiles_saves_and_handles_none(self):
        import leetify_collector as lc

        tmpdir = tempfile.TemporaryDirectory()
        db_path = os.path.join(tmpdir.name, "lp.db")
        import database

        database.init_db(db_path)
        database.save_player({"player_id": 108698, "nick": "KrannDy"}, db_path=db_path)
        database.save_player({"player_id": 87484, "nick": "Aquarista"}, db_path=db_path)

        fake_profile = {"privacy_mode": "public", "winrate": 0.5, "ranks": {"premier": 15000}, "rating": {"aim": 77.0}, "stats": {}}
        with patch.object(lc, "SQUAD_PLAYERS", {
            "KrannDy": {"player_id": 108698, "steam_id": "111"},
            "Aquarista": {"player_id": 87484, "steam_id": "222"},
        }), patch.object(lc, "fetch_player_leetify_profile", side_effect=[fake_profile, None]):
            count = lc.sync_leetify_profiles(db_path=db_path)

        self.assertEqual(count, 1)
        df = database.get_leetify_profiles(db_path=db_path)
        self.assertEqual(len(df), 1)
        self.assertEqual(int(df.iloc[0]["rank_premier"]), 15000)
        tmpdir.cleanup()


class TestNewHitboxAndHelpers(unittest.TestCase):
    def test_calculate_hitbox_distribution_uses_real_gc_hits(self):
        from analytics.metrics import calculate_hitbox_distribution

        gc_df = pd.DataFrame([
            {
                "nick": "KrannDy",
                "total_hit_head": 10,
                "total_hit_chest": 40,
                "total_hit_stomach": 20,
                "total_hit_arms": 10,
                "total_hit_legs": 20,
            },
            {
                "nick": "Art",
                "total_hit_head": 30,
                "total_hit_chest": 30,
                "total_hit_stomach": 20,
                "total_hit_arms": 10,
                "total_hit_legs": 10,
            },
        ])

        h, c, s, a, l, tot, is_real = calculate_hitbox_distribution({}, pnick="KrannDy", gc_advanced_df=gc_df)
        self.assertTrue(is_real)
        self.assertEqual(tot, 100)
        self.assertEqual((h, c, s, a, l), (10.0, 40.0, 20.0, 10.0, 20.0))

        # Squad aggregate across all rows
        hs, cs, ss, as_, ls, tots, is_real_sq = calculate_hitbox_distribution({}, pnick=None, gc_advanced_df=gc_df)
        self.assertTrue(is_real_sq)
        self.assertEqual(tots, 200)
        self.assertEqual((hs, cs, ss, as_, ls), (20.0, 35.0, 20.0, 10.0, 15.0))

    def test_enrich_gc_matches_refresh_incomplete_selects_old_rows(self):
        import database
        import enrich_gc_stats

        tmpdir = tempfile.TemporaryDirectory()
        db_path = os.path.join(tmpdir.name, "enrich.db")
        database.init_db(db_path)
        database.save_matches(
            [
                {"match_id": "100", "player_id": 108698, "month": "2026-12", "platform": "GC", "map": "de_mirage", "win": 1},
            ],
            db_path=db_path,
        )
        # Insert an incomplete legacy scoreboard row (profile_opening=0, hit_chest=0, no gc_match_insights)
        conn = sqlite3.connect(db_path)
        conn.execute(
            "INSERT INTO gc_match_scoreboard (match_id, player_id, nick, team) VALUES ('100', 108698, 'KrannDy', 'A')"
        )
        conn.commit()
        conn.close()

        fake_collector = MagicMock()
        fake_collector.fetch_and_save_gc_match_stats.return_value = True

        with patch.object(enrich_gc_stats, "DB_PATH", db_path), \
             patch.object(enrich_gc_stats, "load_config", return_value={}), \
             patch.object(enrich_gc_stats, "GamersClubCollector", return_value=fake_collector):
            count = enrich_gc_stats.enrich_gc_matches(limit=5, verbose=False, refresh_incomplete=True)

        self.assertEqual(count, 1)
        fake_collector.fetch_and_save_gc_match_stats.assert_called_once_with("100")
        tmpdir.cleanup()

    def test_dashboard_helpers_archetype_and_insights(self):
        from dashboard.tab_gc_advanced import format_gc_archetype
        from dashboard.tab_matches import format_gc_insight

        self.assertIn("MVP", format_gc_archetype("mvp"))
        self.assertTrue(len(format_gc_archetype("custom_role_x")) > 0)

        nick_map = {"108698": "KrannDy", "2082974": "InimigoX"}
        title, desc = format_gc_insight(
            {"key": "biggest_rivalry", "params": {"k1": 6, "k2": 4, "p1": "108698", "p2": "2082974"}},
            nick_map,
        )
        self.assertTrue(title)
        self.assertIn("KrannDy", desc)
        self.assertIn("InimigoX", desc)
        self.assertIn("6", desc)

        t2, d2 = format_gc_insight(
            {"key": "against_all_odds", "params": {"chance": 0.0259, "round": 1, "winner": "A"}},
            nick_map,
        )
        self.assertTrue(t2)
        self.assertIn("1", d2)

    def test_build_matches_list_attaches_gc_insights(self):
        from export_site_data import build_matches_list

        df = pd.DataFrame([
            {
                "match_id": "28561375",
                "month": "2026-12",
                "map": "de_mirage",
                "platform": "GC",
                "score_a": 8,
                "score_b": 13,
                "win": 0,
                "player_nick": "KrannDy",
                "kills": 20,
                "deaths": 14,
                "adr": 92.5,
                "hs_percent": 45.0,
                "gc_rating": 1.28,
            }
        ])
        insights_map = {
            "28561375": {
                "match_archetype_key": "solid_win",
                "match_archetype_params": {"scoreA": 8, "scoreB": 13, "winner": "B"},
                "insights": [{"slot": 0, "key": "biggest_rivalry", "params": {"k1": 6, "k2": 4, "p1": "108698", "p2": "2082974"}}],
                "pistol_wins_a": 1,
                "pistol_wins_b": 1,
            }
        }
        res = build_matches_list(df, limit=10, insights_map=insights_map)
        self.assertEqual(res[0]["match_archetype"], "solid_win")
        self.assertEqual(len(res[0]["insights"]), 1)
        self.assertEqual(res[0]["pistol_wins_a"], 1)
        self.assertEqual(res[0]["pistol_wins_b"], 1)


if __name__ == "__main__":
    unittest.main()
