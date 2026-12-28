import unittest


class TestDashboardContracts(unittest.TestCase):
    def test_leetify_table_columns_match_database_schema(self):
        import database
        from dashboard.tab_leetify import TELEMETRY_TABLE_COLUMNS

        tel_df = database.get_telemetry_stats()
        self.assertFalse(tel_df.empty)
        self.assertTrue(len(TELEMETRY_TABLE_COLUMNS) > 0)
        missing = [c for c in TELEMETRY_TABLE_COLUMNS if c not in tel_df.columns]
        self.assertEqual(missing, [], f"Columns missing from get_telemetry_stats(): {missing}")

    def test_tab_matches_formatters_handle_nan_none_and_numbers(self):
        from dashboard.tab_matches import (
            format_optional_int,
            format_optional_pct,
            format_rating_diff,
            format_signed_pct,
        )

        self.assertEqual(format_rating_diff(None), "-")
        self.assertEqual(format_rating_diff(float("nan")), "-")
        self.assertEqual(format_rating_diff(0), "-")
        self.assertEqual(format_rating_diff(12), "+12")
        self.assertEqual(format_rating_diff(-7), "-7")

        self.assertEqual(format_optional_int(None, " ms"), "-")
        self.assertEqual(format_optional_int(float("nan"), " ms"), "-")
        self.assertEqual(format_optional_int(0, " ms"), "-")
        self.assertEqual(format_optional_int(482.7, " ms"), "482 ms")

        self.assertEqual(format_optional_pct(None), "-")
        self.assertEqual(format_optional_pct(float("nan")), "-")
        self.assertEqual(format_optional_pct(0), "-")
        self.assertEqual(format_optional_pct(87.64), "87.6%")

        self.assertEqual(format_signed_pct(None), "-")
        self.assertEqual(format_signed_pct(float("nan")), "-")
        self.assertEqual(format_signed_pct(0), "-")
        self.assertEqual(format_signed_pct(2.345), "+2.35%")
        self.assertEqual(format_signed_pct(-1.5), "-1.50%")


if __name__ == "__main__":
    unittest.main()
