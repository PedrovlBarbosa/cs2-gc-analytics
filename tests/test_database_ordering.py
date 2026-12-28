import sqlite3
import tempfile
import unittest
from pathlib import Path


class TestDatabaseOrderingAndTimestamps(unittest.TestCase):
    def _create_legacy_db(self, db_path: str) -> None:
        conn = sqlite3.connect(db_path)
        conn.execute(
            """
            CREATE TABLE players (
                player_id INTEGER PRIMARY KEY,
                nick TEXT NOT NULL,
                level INTEGER,
                is_main_user BOOLEAN DEFAULT 0,
                avatar_url TEXT,
                steam_id TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE matches (
                match_id TEXT,
                player_id INTEGER,
                month TEXT,
                team_name_a TEXT,
                score_a INTEGER,
                team_name_b TEXT,
                score_b INTEGER,
                win INTEGER,
                rating_player INTEGER,
                rating_diff INTEGER,
                map TEXT,
                match_type TEXT,
                platform TEXT DEFAULT 'GC',
                kills INTEGER DEFAULT 0,
                deaths INTEGER DEFAULT 0,
                adr REAL DEFAULT 0.0,
                hs_percent REAL DEFAULT 0.0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (match_id, player_id)
            )
            """
        )
        conn.execute("INSERT INTO players (player_id, nick) VALUES (1, 'KrannDy')")
        conn.execute("INSERT INTO players (player_id, nick) VALUES (2, 'Art')")
        conn.commit()
        conn.close()

    def test_init_db_migrates_legacy_matches_table_to_add_played_at(self):
        from database import init_db

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "legacy.db")
            self._create_legacy_db(db_path)

            init_db(db_path)

            conn = sqlite3.connect(db_path)
            cols = {row[1] for row in conn.execute("PRAGMA table_info(matches)").fetchall()}
            indexes = {row[1] for row in conn.execute("PRAGMA index_list(matches)").fetchall()}
            conn.close()

            self.assertIn("played_at", cols)
            self.assertIn("idx_matches_month_played_at", indexes)

    def test_parse_gc_timestamp_to_utc_prefers_jogos_updated_at_and_falls_back_to_data(self):
        from database import parse_gc_timestamp_to_utc

        # BRT (UTC-3): 18:22:14 -> UTC 21:22:14Z
        self.assertEqual(
            parse_gc_timestamp_to_utc({"jogos": {"updated_at": "2026-12-27 18:22:14"}}),
            "2026-12-27T21:22:14Z",
        )
        # Fallback to top-level `data` ("DD/MM/YYYY HH:MM")
        self.assertEqual(
            parse_gc_timestamp_to_utc({"data": "27/12/2026 17:37"}),
            "2026-12-27T20:37:00Z",
        )
        # Empty / invalid
        self.assertEqual(parse_gc_timestamp_to_utc(None), "")
        self.assertEqual(parse_gc_timestamp_to_utc({}), "")
        self.assertEqual(parse_gc_timestamp_to_utc({"data": "not-a-date"}), "")

    def test_normalize_iso_timestamp_to_utc_handles_z_millis_offset_and_invalid(self):
        from database import normalize_iso_timestamp_to_utc

        self.assertEqual(
            normalize_iso_timestamp_to_utc("2026-12-27T21:22:14Z"),
            "2026-12-27T21:22:14Z",
        )
        self.assertEqual(
            normalize_iso_timestamp_to_utc("2026-12-27T21:22:14.123Z"),
            "2026-12-27T21:22:14Z",
        )
        self.assertEqual(
            normalize_iso_timestamp_to_utc("2026-12-27T18:22:14-03:00"),
            "2026-12-27T21:22:14Z",
        )
        self.assertEqual(normalize_iso_timestamp_to_utc(""), "")
        self.assertEqual(normalize_iso_timestamp_to_utc(None), "")
        self.assertEqual(normalize_iso_timestamp_to_utc("invalid"), "")

    def test_save_matches_skips_invalid_ids_and_preserves_existing_played_at(self):
        from database import init_db, save_matches, save_player

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            init_db(db_path)
            save_player({"player_id": 1, "nick": "KrannDy"}, db_path=db_path)

            save_matches(
                [
                    {"match_id": None, "player_id": 1, "month": "2026-12", "map": "de_mirage"},
                    {"match_id": "", "player_id": 1, "month": "2026-12", "map": "de_mirage"},
                    {"match_id": "None", "player_id": 1, "month": "2026-12", "map": "de_mirage"},
                    {
                        "match_id": 28561375,
                        "player_id": 1,
                        "month": "2026-12",
                        "map": "de_cache",
                        "platform": "GC",
                        "played_at": "2026-12-27T21:22:14Z",
                    },
                ],
                db_path=db_path,
            )
            # Re-saving same match without played_at must NOT erase existing played_at
            save_matches(
                [
                    {
                        "match_id": 28561375,
                        "player_id": 1,
                        "month": "2026-12",
                        "map": "de_cache",
                        "platform": "GC",
                        "played_at": "",
                    }
                ],
                db_path=db_path,
            )

            conn = sqlite3.connect(db_path)
            rows = conn.execute("SELECT match_id, played_at FROM matches").fetchall()
            conn.close()

            self.assertEqual(len(rows), 1)
            self.assertEqual(str(rows[0][0]), "28561375")
            self.assertEqual(rows[0][1], "2026-12-27T21:22:14Z")

    def test_get_matches_by_month_orders_chronologically_and_excludes_invalid_ids(self):
        from database import get_matches_by_month, init_db, save_player

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "order.db")
            init_db(db_path)
            save_player({"player_id": 1, "nick": "KrannDy"}, db_path=db_path)

            conn = sqlite3.connect(db_path)
            # Insert in wrong order with mixed types and a legacy 'None' row
            conn.execute(
                """
                INSERT INTO matches (match_id, player_id, month, map, platform, win, played_at, updated_at)
                VALUES
                    ('steam_fb4a853b-9f8e-40db-af1e-58ddfca8ff72', 1, '2026-12', 'de_dust2', 'STEAM', 1, '2026-12-16T01:00:00Z', '2026-12-16 01:53:27'),
                    ('28561375', 1, '2026-12', 'de_cache', 'GC', 1, '2026-12-27T21:22:14Z', '2026-12-27 23:32:01'),
                    ('steam_00000001-0000-0000-0000-000000000000', 1, '2026-12', 'de_nuke', 'STEAM', 0, '2026-12-27T19:00:00Z', '2026-12-27 20:00:00'),
                    ('None', 1, '2026-12', '', 'GC', 0, '', '2026-12-01 00:00:00'),
                    ('28550000', 1, '2026-12', 'de_mirage', 'GC', 0, '', '2026-12-26 12:00:00'),
                    ('28540000', 1, '2026-12', 'de_inferno', 'GC', 1, '', '2026-11-29 12:00:00')
                """
            )
            conn.commit()
            conn.close()

            df = get_matches_by_month(month="2026-12", player_id=None, platform="TODOS", db_path=db_path)
            ids = [str(mid) for mid in df["match_id"].tolist()]

            self.assertNotIn("None", ids)
            self.assertEqual(
                ids,
                [
                    "28561375",                                    # Dec 27 21:22Z (played_at)
                    "steam_00000001-0000-0000-0000-000000000000",  # Dec 27 19:00Z (played_at)
                    "28550000",                                    # Dec 26 12:00Z (same-month updated_at fallback)
                    "steam_fb4a853b-9f8e-40db-af1e-58ddfca8ff72",  # Dec 16 01:00Z (played_at)
                    "28540000",                                    # Dec 01 00:00Z (mismatched updated_at month -> month-01)
                ],
            )

    def test_enrich_gc_match_telemetry_sets_played_at_without_clobbering_updated_at_and_skips_when_already_enriched(self):
        from database import enrich_gc_match_telemetry, init_db, save_player

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "enrich.db")
            init_db(db_path)
            save_player({"player_id": 1, "nick": "KrannDy"}, db_path=db_path)
            save_player({"player_id": 2, "nick": "Art"}, db_path=db_path)

            conn = sqlite3.connect(db_path)
            conn.execute(
                """
                INSERT INTO matches (match_id, player_id, month, map, platform, win, updated_at, played_at)
                VALUES
                    ('28561375', 1, '2026-12', 'de_cache', 'GC', 1, '2026-12-20 10:00:00', ''),
                    ('28561375', 2, '2026-12', 'de_cache', 'GC', 1, '2026-12-20 10:00:00', '')
                """
            )
            conn.commit()
            conn.close()

            telemetry = {
                "kills": 20,
                "deaths": 12,
                "adr": 90.0,
                "reaction_time": 450.0,
                "leetify_rating": 2.5,
                "counter_strafe_pct": 85.0,
                "played_at": "2026-12-27T21:22:14.000Z",
            }
            changed_first = enrich_gc_match_telemetry("28561375", 1, telemetry, db_path=db_path)
            self.assertTrue(changed_first)

            conn = sqlite3.connect(db_path)
            row1 = conn.execute(
                "SELECT played_at, updated_at, reaction_time FROM matches WHERE match_id='28561375' AND player_id=1"
            ).fetchone()
            row2 = conn.execute(
                "SELECT played_at, updated_at FROM matches WHERE match_id='28561375' AND player_id=2"
            ).fetchone()
            conn.close()

            self.assertEqual(row1[0], "2026-12-27T21:22:14Z")
            self.assertEqual(row1[1], "2026-12-20 10:00:00")  # NOT clobbered
            self.assertEqual(row1[2], 450.0)
            # Propagated played_at to teammate row of same match
            self.assertEqual(row2[0], "2026-12-27T21:22:14Z")
            self.assertEqual(row2[1], "2026-12-20 10:00:00")

            # Calling again with already-populated telemetry + played_at should be a no-op
            changed_second = enrich_gc_match_telemetry("28561375", 1, telemetry, db_path=db_path)
            self.assertFalse(changed_second)

    def test_save_gc_match_details_populates_played_at_from_lobby_data(self):
        from database import init_db, save_gc_match_details, save_matches, save_player

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "gc_details.db")
            init_db(db_path)
            save_player({"player_id": 1, "nick": "KrannDy"}, db_path=db_path)
            save_matches(
                [{"match_id": 28561375, "player_id": 1, "month": "2026-12", "map": "de_cache", "platform": "GC"}],
                db_path=db_path,
            )

            stats_data = {"players": {"1": {"team": "A", "row": {"general": {"rating": 1.2}}}}, "scoreboard": {"1": {"kills": 18}}}
            lobby_data = {"time_a": "Time KrannDy", "time_b": "Time Adv", "jogos": {"updated_at": "2026-12-27 18:22:14", "players": {}}}
            save_gc_match_details("28561375", stats_data, lobby_data, db_path=db_path)

            conn = sqlite3.connect(db_path)
            played_at = conn.execute("SELECT played_at FROM matches WHERE match_id='28561375'").fetchone()[0]
            conn.close()

            self.assertEqual(played_at, "2026-12-27T21:22:14Z")

    def test_backfill_match_played_at_updates_only_empty_rows(self):
        from database import backfill_match_played_at, init_db, save_matches, save_player

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "backfill.db")
            init_db(db_path)
            save_player({"player_id": 1, "nick": "KrannDy"}, db_path=db_path)
            save_matches(
                [{"match_id": "steam_abc", "player_id": 1, "month": "2026-12", "map": "de_nuke", "platform": "STEAM"}],
                db_path=db_path,
            )

            self.assertTrue(backfill_match_played_at("steam_abc", "2026-12-27T20:00:00.500Z", db_path=db_path))
            self.assertFalse(backfill_match_played_at("steam_abc", "2026-12-26T10:00:00Z", db_path=db_path))

            conn = sqlite3.connect(db_path)
            played_at = conn.execute("SELECT played_at FROM matches WHERE match_id='steam_abc'").fetchone()[0]
            conn.close()

            self.assertEqual(played_at, "2026-12-27T20:00:00Z")

    def test_checkpoint_db_runs_cleanly_on_wal_database(self):
        from database import checkpoint_db, init_db, save_player

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "wal.db")
            init_db(db_path)
            save_player({"player_id": 1, "nick": "KrannDy"}, db_path=db_path)
            # Should not raise
            checkpoint_db(db_path)


if __name__ == "__main__":
    unittest.main()
