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
             patch.object(lc, "enrich_gc_match_telemetry") as mock_enrich:
            lc.sync_steam_matches(enrich_gc=True, force_all=False)

        mock_find.assert_called_once()
        mock_enrich.assert_called_once()


if __name__ == "__main__":
    unittest.main()
