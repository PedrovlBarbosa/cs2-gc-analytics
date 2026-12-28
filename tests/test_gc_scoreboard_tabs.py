import json
import os
import sqlite3
import tempfile
import unittest

import pandas as pd


SAMPLE_GC_STATS = {
    "status": "pronto",
    "subscriber": True,
    "archetype": {
        "key": "solid_win",
        "params": {"scoreA": 13, "scoreB": 8, "winner": "A"},
    },
    "insights": [
        {
            "slot": 0,
            "key": "biggest_rivalry",
            "params": {"k1": 5, "k2": 2, "p1": "108698", "p2": "999999"},
        }
    ],
    "rounds": [
        {
            "round": 1,
            "winnerTeam": "A",
            "endReason": "elimination",
            "teamASide": "T",
            "scoreA": 1,
            "scoreB": 0,
            "economy": {"A": {"type": "pistol", "value": 3950}, "B": {"type": "pistol", "value": 4050}},
            "events": [
                {"type": "start", "winProbABefore": 0.5184, "winProbAAfter": 0.5184},
                {"type": "kill", "winProbABefore": 0.5184, "winProbAAfter": 0.0412},
            ],
        },
        {
            "round": 2,
            "winnerTeam": "B",
            "endReason": "bomb_defused",
            "teamASide": "T",
            "scoreA": 1,
            "scoreB": 1,
            "economy": {"A": {"type": "buy", "value": 16000}, "B": {"type": "eco", "value": 2500}},
            "events": [
                {"type": "start", "winProbABefore": 0.65, "winProbAAfter": 0.65},
                {"type": "defuse", "winProbABefore": 0.25, "winProbAAfter": 0.0},
            ],
        },
    ],
    "scoreboard": {
        "108698": {
            "kills": 24,
            "assists": 5,
            "deaths": 12,
            "adr": 102.1,
            "kdr": 2.0,
            "kast": 81,
            "survived": 9,
            "flashAssists": 2,
            "multiKills": 7,
            "firstKills": 4,
            "roundsWithKills": [8, 6, 0, 1, 0],
            "headshots": 6,
            "headshotRate": 25,
            "defuses": 1,
            "plants": 0,
            "roundsPlayed": 21,
        },
        "108940": {
            "kills": 22,
            "assists": 5,
            "deaths": 12,
            "adr": 94.43,
            "kdr": 1.83,
            "kast": 86,
            "survived": 9,
            "flashAssists": 1,
            "multiKills": 5,
            "firstKills": 2,
            "roundsWithKills": [9, 3, 2, 0, 0],
            "headshots": 10,
            "headshotRate": 45,
            "defuses": 0,
            "plants": 1,
            "roundsPlayed": 21,
        },
        "999999": {
            "kills": 10,
            "assists": 2,
            "deaths": 18,
            "adr": 55.0,
            "kdr": 0.56,
            "kast": 52,
            "survived": 3,
            "flashAssists": 0,
            "multiKills": 1,
            "firstKills": 0,
            "roundsWithKills": [8, 1, 0, 0, 0],
            "headshots": 4,
            "headshotRate": 40,
            "defuses": 0,
            "plants": 0,
            "roundsPlayed": 21,
        },
    },
    "players": {
        "108698": {
            "team": "A",
            "row": {
                "general": {"rating": 1.47, "roundSwing": 0.056},
                "entries": {"duels": 5, "won": 4, "lost": 1, "successRate": 80.0, "perRound": 0.24},
                "trades": {"made": 6, "tradedDeaths": 3, "tradedRate": 25.0, "avgTime": 2.1},
                "clutch": {
                    "situations": 3,
                    "won": 2,
                    "rate": 66.7,
                    "oneVsOneWon": 1,
                    "oneVsOneTotal": 1,
                    "oneVsManyWon": 1,
                    "oneVsManyTotal": 2,
                    "biggestComeback": 2,
                },
                "solo": {"isolatedT": 45.2, "isolatedCt": 21.0, "kills": 3, "killsPerRound": 0.143},
                "utility": {
                    "damage": 120,
                    "flashAssists": 2,
                    "enemiesFlashed": 8,
                    "alliesFlashed": 1,
                    "grenades": 28,
                    "damagePerGrenade": 4.3,
                },
                "aim": {
                    "accuracy": 26.5,
                    "headshotRate": 25.0,
                    "headAccuracy": 16.0,
                    "killsPerRound": 1.14,
                    "mainWeapon": "AK-47",
                },
            },
            "details": {
                "entries": {"wonCt": 2, "totalCt": 2, "wonT": 2, "totalT": 3, "roundsWonAfterOpening": 3, "openingDeaths": 1},
                "trades": {"untradedDeaths": 9, "tradesCt": 3, "tradesT": 3},
                "clutch": [{"vs": 1, "won": True, "round": 8}, {"vs": 2, "won": True, "round": 15}, {"vs": 3, "won": False, "round": 19}],
                "utility": {"flashes": 10, "smokes": 9},
                "aim": {"shots": 300, "hits": {"head": 12, "chest": 30, "stomach": 18, "arms": 8, "legs": 10}},
            },
            "archetype": {"key": "mvp", "tier": "elite", "value": 1.47},
            "profile": {
                "opening": 1.35,
                "trading": 1.15,
                "closing": 1.42,
                "sniping": 0.45,
                "utility": 0.92,
                "fragging": 1.48,
                "solo": 1.05,
            },
        },
        "108940": {
            "team": "A",
            "row": {
                "general": {"rating": 1.45, "roundSwing": 0.094},
                "entries": {"duels": 4, "won": 2, "lost": 2, "successRate": 50.0, "perRound": 0.19},
                "trades": {"made": 5, "tradedDeaths": 2, "tradedRate": 16.7, "avgTime": 2.4},
                "clutch": {
                    "situations": 2,
                    "won": 1,
                    "rate": 50.0,
                    "oneVsOneWon": 1,
                    "oneVsOneTotal": 1,
                    "oneVsManyWon": 0,
                    "oneVsManyTotal": 1,
                    "biggestComeback": 1,
                },
                "solo": {"isolatedT": 30.0, "isolatedCt": 15.5, "kills": 2, "killsPerRound": 0.095},
                "utility": {
                    "damage": 85,
                    "flashAssists": 1,
                    "enemiesFlashed": 6,
                    "alliesFlashed": 2,
                    "grenades": 22,
                    "damagePerGrenade": 3.9,
                },
                "aim": {
                    "accuracy": 23.0,
                    "headshotRate": 45.0,
                    "headAccuracy": 18.2,
                    "killsPerRound": 1.05,
                    "mainWeapon": "M4A1-S",
                },
            },
            "details": {
                "entries": {"wonCt": 1, "totalCt": 2, "wonT": 1, "totalT": 2, "roundsWonAfterOpening": 2, "openingDeaths": 2},
                "trades": {"untradedDeaths": 10, "tradesCt": 2, "tradesT": 3},
                "clutch": [{"vs": 1, "won": True, "round": 11}],
                "utility": {"flashes": 8, "smokes": 7},
                "aim": {"shots": 250, "hits": {"head": 14, "chest": 25, "stomach": 12, "arms": 5, "legs": 6}},
            },
            "archetype": {"key": "clutch_king", "tier": "solid", "value": 1},
            "profile": {
                "opening": 1.02,
                "trading": 1.08,
                "closing": 1.25,
                "sniping": 0.80,
                "utility": 0.78,
                "fragging": 1.38,
                "solo": 0.88,
            },
        },
        "999999": {
            "team": "B",
            "row": {
                "general": {"rating": 0.66, "roundSwing": -0.112},
                "entries": {"duels": 2, "won": 0, "lost": 2, "successRate": 0.0, "perRound": 0.1},
                "trades": {"made": 1, "tradedDeaths": 1, "tradedRate": 5.6, "avgTime": 3.2},
                "clutch": {"situations": 1, "won": 0, "rate": 0.0, "oneVsOneWon": 0, "oneVsOneTotal": 0, "oneVsManyWon": 0, "oneVsManyTotal": 1, "biggestComeback": None},
                "solo": {"isolatedT": 10.0, "isolatedCt": 10.0, "kills": 0, "killsPerRound": 0.0},
                "utility": {"damage": 12, "flashAssists": 0, "enemiesFlashed": 1, "alliesFlashed": 4, "grenades": 10, "damagePerGrenade": 1.2},
                "aim": {"accuracy": 14.0, "headshotRate": 40.0, "headAccuracy": 8.0, "killsPerRound": 0.48, "mainWeapon": "AWP"},
            },
            "details": {
                "entries": {"wonCt": 0, "totalCt": 1, "wonT": 0, "totalT": 1, "roundsWonAfterOpening": 0, "openingDeaths": 2},
                "trades": {"untradedDeaths": 17, "tradesCt": 0, "tradesT": 1},
                "clutch": [],
                "utility": {"flashes": 4, "smokes": 3},
                "aim": {"shots": 180, "hits": {"head": 5, "chest": 10, "stomach": 8, "arms": 2, "legs": 3}},
            },
            "archetype": {"key": "lurker", "tier": "weak", "value": 0},
            "profile": {
                "opening": 0.4,
                "trading": 0.4,
                "closing": 0.4,
                "sniping": 1.1,
                "utility": 0.4,
                "fragging": 0.55,
                "solo": 0.4,
            },
        },
    },
}

SAMPLE_LOBBY_DATA = {
    "time_a": "Time KrannDy",
    "time_b": "Time _drk",
    "prob_win_a": 50.0,
    "prob_win_b": 50.0,
    "jogos": {
        "demo": "https://demos.gamersclub.com.br/28561375.dem",
        "updated_at": "2026-12-27 18:22:14",
        "players": {
            "team_a": [
                {
                    "idplayer": "108698",
                    "player_room": "a",
                    "level": "16",
                    "rating_points": "16",
                    "hasWinStreak": True,
                    "plAvatar": "https://steamcdn-a.akamaihd.net/steamcommunity/public/images/avatars/47/hash123",
                    "player": {"nick": "KrannDy", "level": 16},
                },
                {
                    "idplayer": "108940",
                    "player_room": "a",
                    "level": "16",
                    "rating_points": "17",
                    "hasWinStreak": False,
                    "plAvatar": "avatars/relative_path_kinha",
                    "player": {"nick": "Kinha", "level": 16},
                },
            ],
            "team_b": [
                {
                    "idplayer": "999999",
                    "player_room": "b",
                    "level": "14",
                    "rating_points": "-28",
                    "hasWinStreak": False,
                    "plAvatar": "https://steamcdn-a.akamaihd.net/steamcommunity/public/images/avatars/99/enemy.jpg",
                    "player": {"nick": "RandomEnemy", "level": 14},
                },
            ],
        },
    },
}


class TestGcScoreboardTabs(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_gc_tabs.db")
        import database

        database.init_db(self.db_path)
        database.save_player({"player_id": 108698, "nick": "KrannDy", "level": 16, "is_main_user": 1}, db_path=self.db_path)
        database.save_player({"player_id": 108940, "nick": "Kinha", "level": 16, "is_main_user": 0}, db_path=self.db_path)
        database.save_matches(
            [
                {
                    "match_id": "28561375",
                    "player_id": 108698,
                    "month": "2026-12",
                    "team_name_a": "Time KrannDy",
                    "score_a": 13,
                    "team_name_b": "Time _drk",
                    "score_b": 8,
                    "win": 1,
                    "rating_diff": 16,
                    "map": "de_cache",
                    "platform": "GC",
                },
                {
                    "match_id": "28561375",
                    "player_id": 108940,
                    "month": "2026-12",
                    "team_name_a": "Time KrannDy",
                    "score_a": 13,
                    "team_name_b": "Time _drk",
                    "score_b": 8,
                    "win": 1,
                    "rating_diff": 17,
                    "map": "de_cache",
                    "platform": "GC",
                },
            ],
            db_path=self.db_path,
        )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_init_db_adds_rp_streak_clutch_and_insight_round_columns(self):
        import database

        database.init_db(self.db_path)
        conn = sqlite3.connect(self.db_path)
        sb_cols = {r[1] for r in conn.execute("PRAGMA table_info(gc_match_scoreboard)").fetchall()}
        m_cols = {r[1] for r in conn.execute("PRAGMA table_info(matches)").fetchall()}
        ins_cols = {r[1] for r in conn.execute("PRAGMA table_info(gc_match_insights)").fetchall()}
        conn.close()

        for col in ("rating_points", "has_win_streak", "clutch_details_json"):
            self.assertIn(col, sb_cols)
            self.assertIn(col, m_cols)

        for col in ("prob_win_a", "prob_win_b", "demo_url", "rounds_json"):
            self.assertIn(col, ins_cols)

    def test_normalize_gc_avatar_url_handles_full_and_relative_urls(self):
        from database import normalize_gc_avatar_url

        self.assertEqual(normalize_gc_avatar_url(""), "")
        self.assertEqual(
            normalize_gc_avatar_url("https://steamcdn-a.akamaihd.net/steamcommunity/public/images/avatars/47/hash123"),
            "https://steamcdn-a.akamaihd.net/steamcommunity/public/images/avatars/47/hash123_medium.jpg",
        )
        self.assertEqual(
            normalize_gc_avatar_url("https://steamcdn-a.akamaihd.net/steamcommunity/public/images/avatars/99/enemy.jpg"),
            "https://steamcdn-a.akamaihd.net/steamcommunity/public/images/avatars/99/enemy.jpg",
        )
        self.assertEqual(
            normalize_gc_avatar_url("avatars/relative_path_kinha"),
            "https://static.gamersclub.com.br/avatars/relative_path_kinha_medium.jpg",
        )

    def test_save_gc_match_details_persists_rp_streak_avatar_rounds_and_filters_squad_map(self):
        import database

        database.save_gc_match_details("28561375", SAMPLE_GC_STATS, lobby_data=SAMPLE_LOBBY_DATA, db_path=self.db_path)

        sb = database.get_gc_match_scoreboard("28561375", db_path=self.db_path)
        self.assertEqual(len(sb), 3)
        kranndy = sb[sb["player_id"] == 108698].iloc[0]
        self.assertEqual(int(kranndy["rating_points"]), 16)
        self.assertEqual(int(kranndy["has_win_streak"]), 1)
        self.assertEqual(
            kranndy["avatar_url"],
            "https://steamcdn-a.akamaihd.net/steamcommunity/public/images/avatars/47/hash123_medium.jpg",
        )
        clutch_list = json.loads(kranndy["clutch_details_json"])
        self.assertEqual(len(clutch_list), 3)
        self.assertEqual(clutch_list[0]["round"], 8)

        enemy = sb[sb["player_id"] == 999999].iloc[0]
        self.assertEqual(int(enemy["rating_points"]), -28)
        self.assertEqual(int(enemy["has_win_streak"]), 0)

        insights = database.get_gc_match_insights("28561375", db_path=self.db_path)
        self.assertEqual(insights["prob_win_a"], 50.0)
        self.assertEqual(insights["prob_win_b"], 50.0)
        self.assertEqual(insights["demo_url"], "https://demos.gamersclub.com.br/28561375.dem")
        self.assertEqual(len(insights["rounds"]), 2)
        self.assertEqual(insights["rounds"][0]["r"], 1)
        self.assertEqual(insights["rounds"][0]["w"], "A")
        self.assertEqual(insights["rounds"][0]["eqA"], "pistol")
        self.assertAlmostEqual(insights["rounds"][0]["wpStart"], 0.518, places=3)
        self.assertAlmostEqual(insights["rounds"][0]["wpEnd"], 0.041, places=3)

        squad_map = database.get_gc_squad_scoreboards_map(db_path=self.db_path)
        self.assertIn("28561375", squad_map)
        nicks = [p["nick"] for p in squad_map["28561375"]]
        # ONLY known squad players — RandomEnemy MUST be excluded
        self.assertEqual(nicks, ["KrannDy", "Kinha"])
        self.assertEqual(squad_map["28561375"][0]["diff"], 12)
        self.assertEqual(squad_map["28561375"][0]["rating_points"], 16)
        self.assertEqual(squad_map["28561375"][0]["has_win_streak"], 1)

    def test_get_gc_advanced_squad_stats_includes_7tab_columns(self):
        import database

        database.save_gc_match_details("28561375", SAMPLE_GC_STATS, lobby_data=SAMPLE_LOBBY_DATA, db_path=self.db_path)
        df = database.get_gc_advanced_squad_stats(db_path=self.db_path)
        self.assertFalse(df.empty)
        for col in (
            "total_kills",
            "total_assists",
            "total_deaths",
            "avg_adr",
            "avg_kdr",
            "avg_kast",
            "avg_rating_points",
            "total_rating_points",
            "total_opening_deaths",
            "top_weapon",
        ):
            self.assertIn(col, df.columns, f"Missing {col} in get_gc_advanced_squad_stats()")
        k = df[df["nick"] == "KrannDy"].iloc[0]
        self.assertEqual(int(k["total_kills"]), 24)
        self.assertEqual(int(k["total_assists"]), 5)
        self.assertEqual(int(k["total_deaths"]), 12)
        self.assertAlmostEqual(float(k["avg_kdr"]), 2.0, places=2)
        self.assertAlmostEqual(float(k["avg_kast"]), 81.0, places=1)
        self.assertEqual(k["top_weapon"], "AK-47")

    def test_build_matches_list_merges_only_squad_gc_details_and_metadata(self):
        import database
        from export_site_data import build_matches_list

        database.save_gc_match_details("28561375", SAMPLE_GC_STATS, lobby_data=SAMPLE_LOBBY_DATA, db_path=self.db_path)
        matches_df = database.get_matches_by_month(None, None, platform="GC", db_path=self.db_path)
        insights_map = database.get_all_gc_match_insights(db_path=self.db_path)
        sb_map = database.get_gc_squad_scoreboards_map(db_path=self.db_path)

        result = build_matches_list(matches_df, limit=10, insights_map=insights_map, gc_scoreboards_map=sb_map)
        self.assertEqual(len(result), 1)
        m = result[0]
        self.assertTrue(m["has_gc_details"])
        self.assertEqual(m["team_name_a"], "Time KrannDy")
        self.assertEqual(m["prob_win_a"], 50.0)
        self.assertEqual(m["demo_url"], "https://demos.gamersclub.com.br/28561375.dem")
        self.assertEqual(len(m["rounds"]), 2)
        self.assertEqual([p["nick"] for p in m["squad"]], ["KrannDy", "Kinha"])

        kp = m["squad"][0]
        self.assertEqual(kp["gc_rating"], 1.47)
        self.assertAlmostEqual(kp["round_swing"], 0.056, places=4)
        self.assertEqual(kp["assists"], 5)
        self.assertEqual(kp["diff"], 12)
        self.assertEqual(kp["kast"], 81.0)
        self.assertEqual(kp["rating_points"], 16)
        self.assertEqual(kp["has_win_streak"], 1)
        self.assertEqual(kp["entry_won"], 4)
        self.assertEqual(kp["trades_made"], 6)
        self.assertEqual(kp["clutch_won"], 2)
        self.assertEqual(kp["solo_kills"], 3)
        self.assertEqual(kp["utility_damage"], 120)
        self.assertEqual(kp["main_weapon"], "AK-47")
        self.assertAlmostEqual(kp["profile_opening"], 1.35, places=2)

    def test_dashboard_helpers_format_swing_pct_and_filter_squad(self):
        from dashboard.tab_matches import filter_squad_scoreboard, format_swing_pct

        self.assertEqual(format_swing_pct(0.056), "+5.6%")
        self.assertEqual(format_swing_pct(-0.025), "-2.5%")
        self.assertEqual(format_swing_pct(0.0), "0.0%")
        self.assertEqual(format_swing_pct(None), "-")
        self.assertEqual(format_swing_pct(float("nan")), "-")

        df = pd.DataFrame([
            {"nick": "KrannDy", "is_core_squad": 1},
            {"nick": "RandomEnemy", "is_core_squad": 0},
            {"nick": "Kinha", "is_core_squad": 0},  # matches CORE_PLAYERS fallback
        ])
        filtered = filter_squad_scoreboard(df)
        self.assertEqual(filtered["nick"].tolist(), ["KrannDy", "Kinha"])


if __name__ == "__main__":
    unittest.main()
