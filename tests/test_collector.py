import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock

from collector import GamersClubCollector


class TestGamersClubCollector(unittest.TestCase):
    def _build_collector(self) -> GamersClubCollector:
        return GamersClubCollector({"player_id": "108698", "player_nick": "KrannDy"})

    def test_fetch_new_matches_logs_warning_on_http_403(self):
        collector = self._build_collector()
        resp = MagicMock(status_code=403)
        collector.session.get = MagicMock(return_value=resp)

        buf = io.StringIO()
        with redirect_stdout(buf):
            result = collector.fetch_new_matches(108698, "2026-12", set())

        self.assertEqual(result, [])
        self.assertIn("Aviso GC HTTP 403", buf.getvalue())

    def test_fetch_new_matches_logs_warning_on_other_http_error(self):
        collector = self._build_collector()
        resp = MagicMock(status_code=503)
        collector.session.get = MagicMock(return_value=resp)

        buf = io.StringIO()
        with redirect_stdout(buf):
            result = collector.fetch_new_matches(108698, "2026-12", set())

        self.assertEqual(result, [])
        self.assertIn("Aviso GC HTTP 503", buf.getvalue())

    def test_fetch_new_matches_returns_unseen_matches_on_200(self):
        collector = self._build_collector()
        page_0 = MagicMock(status_code=200)
        page_0.json.return_value = {
            "monthMatches": [
                {"id": 1001, "map": "de_mirage", "win": 1},
                {"id": 1002, "map": "de_inferno", "win": 0},
            ]
        }
        page_1 = MagicMock(status_code=200)
        page_1.json.return_value = {"monthMatches": []}
        collector.session.get = MagicMock(side_effect=[page_0, page_1])

        result = collector.fetch_new_matches(108698, "2026-12", {"1001"})

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["match_id"], 1002)
        self.assertEqual(result[0]["map"], "de_inferno")


if __name__ == "__main__":
    unittest.main()
