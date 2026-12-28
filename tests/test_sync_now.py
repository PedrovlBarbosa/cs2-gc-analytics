import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class TestSyncNow(unittest.TestCase):
    def test_parse_args_supports_no_push_and_write_summary(self):
        from sync_now import parse_args

        args = parse_args(["--no-push", "--write-summary", "out.txt"])
        self.assertTrue(args.no_push)
        self.assertEqual(args.write_summary, "out.txt")

    def test_write_sync_summary_writes_expected_key_values(self):
        from sync_now import write_sync_summary

        with tempfile.TemporaryDirectory() as tmpdir:
            summary_path = Path(tmpdir) / "summary.txt"
            write_sync_summary(str(summary_path), new_matches=3, new_rows=12)
            text = summary_path.read_text(encoding="utf-8")

        self.assertIn("NEW_MATCHES=3", text)
        self.assertIn("NEW_ROWS=12", text)

    def test_sync_recent_calls_init_and_checkpoint_and_skips_push_when_disabled(self):
        import sync_now

        fake_collector = MagicMock()
        fake_collector.fetch_new_matches.side_effect = [
            [{"match_id": 1001, "player_id": 1, "month": "2026-12"}],
            [{"match_id": 1001, "player_id": 2, "month": "2026-12"}],
        ]
        fake_collector.fetch_player_month_stats.return_value = None

        with patch.object(sync_now, "TARGET_PLAYERS", {"KrannDy": 1, "Art": 2}), \
             patch.object(sync_now, "get_target_months", return_value=["2026-12"]), \
             patch.object(sync_now, "load_config", return_value={}), \
             patch.object(sync_now, "GamersClubCollector", return_value=fake_collector), \
             patch.object(sync_now, "get_known_match_ids", return_value=set()), \
             patch.object(sync_now, "save_matches"), \
             patch.object(sync_now, "save_monthly_stats"), \
             patch.object(sync_now, "init_db") as mock_init, \
             patch.object(sync_now, "checkpoint_db") as mock_ckpt, \
             patch.object(sync_now, "push_to_github") as mock_push:
            months_cnt, total_new, pushed = sync_now.sync_recent(auto_push=False, sync_steam=False)

        mock_init.assert_called_once()
        mock_ckpt.assert_called_once()
        mock_push.assert_not_called()
        self.assertEqual(months_cnt, 1)
        self.assertEqual(total_new, 2)
        self.assertFalse(pushed)


if __name__ == "__main__":
    unittest.main()
