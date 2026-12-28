import os
import unittest
from unittest.mock import patch


class TestLeetifyCollector(unittest.TestCase):
    def test_get_leetify_headers_reads_env_var(self):
        from leetify_collector import get_leetify_headers

        with patch.dict(os.environ, {"LEETIFY_API_KEY": "test_env_key_123"}):
            headers = get_leetify_headers()

        self.assertEqual(headers.get("Authorization"), "Bearer test_env_key_123")
        self.assertEqual(headers.get("_leetify_key"), "test_env_key_123")

    def test_sync_steam_matches_continues_after_known_steam_match_to_enrich_gc(self):
        import leetify_collector as lc

        fake_matches = [
            {
                "id": "known_steam_1",
                "data_source": "matchmaking",
                "finished_at": "2026-12-08T20:00:00Z",
                "map_name": "de_mirage",
                "stats": [{"steam64_id": "76561198063961202", "rounds_won": 13, "rounds_lost": 8}],
            },
            {
                "id": "gc_after_steam",
                "data_source": "gamers_club",
                "finished_at": "2026-12-07T20:00:00Z",
                "map_name": "de_inferno",
                "stats": [{"steam64_id": "76561198063961202", "rounds_won": 13, "rounds_lost": 10}],
            },
        ]

        with patch.object(lc, "SQUAD_PLAYERS", {"KrannDy": {"player_id": 108698, "steam_id": "76561198063961202"}}), \
             patch.object(lc, "get_known_match_ids", return_value={"steam_known_steam_1"}), \
             patch.object(lc, "fetch_player_steam_matches", return_value=fake_matches), \
             patch.object(lc, "find_matching_gc_match", return_value="gc_999") as mock_find, \
             patch.object(lc, "enrich_gc_match_telemetry", return_value=True) as mock_enrich, \
             patch.object(lc, "backfill_match_played_at", return_value=True) as mock_backfill:
            lc.sync_steam_matches(enrich_gc=True, force_all=False)

        mock_backfill.assert_called_once_with("steam_known_steam_1", "2026-12-08T20:00:00Z", db_path=lc.DB_PATH)
        mock_find.assert_called_once()
        mock_enrich.assert_called_once()
        passed_telemetry = mock_enrich.call_args.args[2]
        self.assertEqual(passed_telemetry.get("played_at"), "2026-12-07T20:00:00Z")

    def test_sync_steam_matches_stores_played_at_on_new_steam_matches(self):
        import leetify_collector as lc

        fake_matches = [
            {
                "id": "new_steam_1",
                "data_source": "matchmaking",
                "finished_at": "2026-12-27T19:30:00Z",
                "map_name": "de_nuke",
                "stats": [{"steam64_id": "76561198063961202", "rounds_won": 13, "rounds_lost": 9}],
            }
        ]

        with patch.object(lc, "SQUAD_PLAYERS", {"KrannDy": {"player_id": 108698, "steam_id": "76561198063961202"}}), \
             patch.object(lc, "get_known_match_ids", return_value=set()), \
             patch.object(lc, "fetch_player_steam_matches", return_value=fake_matches), \
             patch.object(lc, "save_matches") as mock_save, \
             patch.object(lc, "recalculate_steam_monthly_stats"):
            lc.sync_steam_matches(enrich_gc=True, force_all=False)

        saved_list = mock_save.call_args.args[0]
        self.assertEqual(len(saved_list), 1)
        self.assertEqual(saved_list[0]["played_at"], "2026-12-27T19:30:00Z")

    def test_sync_steam_matches_backfills_new_telemetry_on_known_steam_match(self):
        import leetify_collector as lc

        fake_matches = [
            {
                "id": "known_1",
                "data_source": "matchmaking",
                "finished_at": "2026-12-27T18:00:00Z",
                "map_name": "de_mirage",
                "stats": [
                    {
                        "steam64_id": "76561198063961202",
                        "rounds_won": 13,
                        "rounds_lost": 8,
                        "accuracy_enemy_spotted": 0.34,
                        "rounds_survived_percentage": 0.45,
                        "flashbang_leading_to_kill": 2,
                    }
                ],
            }
        ]

        with patch.object(lc, "SQUAD_PLAYERS", {"KrannDy": {"player_id": 108698, "steam_id": "76561198063961202"}}), \
             patch.object(lc, "get_known_match_ids", return_value={"steam_known_1"}), \
             patch.object(lc, "fetch_player_steam_matches", return_value=fake_matches), \
             patch.object(lc, "backfill_match_played_at", return_value=True), \
             patch.object(lc, "enrich_gc_match_telemetry", return_value=True) as mock_enrich:
            lc.sync_steam_matches(enrich_gc=True, force_all=False)

        mock_enrich.assert_called_once()
        args = mock_enrich.call_args.args
        self.assertEqual(args[0], "steam_known_1")
        self.assertEqual(args[1], 108698)
        self.assertAlmostEqual(args[2]["accuracy_enemy_spotted"], 34.0, places=1)
        self.assertEqual(args[2]["played_at"], "2026-12-27T18:00:00Z")
        self.assertEqual(mock_enrich.call_args.kwargs.get("db_path"), lc.DB_PATH)


if __name__ == "__main__":
    unittest.main()
