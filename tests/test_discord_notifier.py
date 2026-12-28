import unittest
from unittest.mock import MagicMock, patch


def _sample_squad_data():
    return {
        "generatedAt": "2026-12-27T23:40:00+00:00",
        "monthsByPlatform": {"TODOS": ["2026-12", "2026-11"], "GC": ["2026-12"], "STEAM": ["2026-12"]},
        "slices": {
            "TODOS::ALL": {
                "totals": {"unique_matches": 1360, "unique_wins": 662, "unique_loss": 698, "unique_win_rate": 48.7, "adr": 78.7, "kdr": 0.99},
                "recentForm": {
                    "results": ["W", "W", "W", "L", "W", "W", "L", "W", "L", "W"],
                    "wins": 7,
                    "losses": 3,
                    "win_rate": 70.0,
                    "streak_type": "W",
                    "streak_count": 3,
                    "streak_label": "🔥 3V",
                },
            },
            "TODOS::2026-12": {
                "totals": {"unique_matches": 103, "unique_wins": 55, "unique_loss": 48, "unique_win_rate": 53.4, "adr": 79.5, "kdr": 1.02},
                "players": [
                    {"nick": "Kinha", "matches": 44, "win_rate": 59.1, "adr": 91.2, "kdr": 1.18},
                    {"nick": "KrannDy", "matches": 51, "win_rate": 54.9, "adr": 83.8, "kdr": 1.09},
                    {"nick": "mch", "matches": 74, "win_rate": 51.4, "adr": 82.4, "kdr": 1.04},
                    {"nick": "Sub", "matches": 1, "win_rate": 100.0, "adr": 120.0, "kdr": 2.00},
                ],
            },
            "GC::2026-12": {
                "totals": {"unique_matches": 56, "unique_wins": 30, "unique_loss": 26, "unique_win_rate": 53.6, "adr": 76.9, "kdr": 0.98},
            },
            "STEAM::2026-12": {
                "totals": {"unique_matches": 47, "unique_wins": 25, "unique_loss": 22, "unique_win_rate": 53.2, "adr": 83.1, "kdr": 1.08},
            },
        },
    }


def _sample_matches_data():
    return {
        "matchesByPlatform": {
            "TODOS": [
                {
                    "match_id": "28561375",
                    "month": "2026-12",
                    "map": "de_cache",
                    "platform": "GC",
                    "score_a": 8,
                    "score_b": 13,
                    "win": 1,
                    "played_at": "2026-12-27T21:22:14Z",
                    "squad": [
                        {"nick": "Kinha", "kills": 24, "deaths": 13, "adr": 108.4},
                        {"nick": "KrannDy", "kills": 19, "deaths": 15, "adr": 88.2},
                        {"nick": "Art", "kills": 14, "deaths": 14, "adr": 70.0},
                    ],
                },
                {
                    "match_id": "28560861",
                    "month": "2026-12",
                    "map": "de_dust2",
                    "platform": "GC",
                    "score_a": 13,
                    "score_b": 10,
                    "win": 1,
                    "played_at": "2026-12-27T20:28:21Z",
                    "squad": [{"nick": "KrannDy", "kills": 22, "deaths": 15, "adr": 94.1}],
                },
                {
                    "match_id": "28555777",
                    "month": "2026-12",
                    "map": "de_dust2",
                    "platform": "GC",
                    "score_a": 13,
                    "score_b": 10,
                    "win": 0,
                    "played_at": "2026-12-27T18:00:00Z",
                    "squad": [{"nick": "mch", "kills": 18, "deaths": 17, "adr": 79.0}],
                },
            ]
        }
    }


def _sample_maps_data():
    return {
        "slices": {
            "TODOS::2026-12": [
                {"map": "de_mirage", "matches": 20, "wins": 10, "losses": 10, "win_rate": 50.0, "tier": "B"},
                {"map": "de_nuke", "matches": 10, "wins": 7, "losses": 3, "win_rate": 70.0, "tier": "S"},
                {"map": "de_anubis", "matches": 1, "wins": 1, "losses": 0, "win_rate": 100.0, "tier": "N/A"},
            ]
        }
    }


class TestDiscordNotifier(unittest.TestCase):
    def test_format_map_name(self):
        from discord_notifier import format_map_name

        self.assertEqual(format_map_name("de_dust2"), "Dust2")
        self.assertEqual(format_map_name("de_cache_old"), "Cache Old")
        self.assertEqual(format_map_name(""), "Desconhecido")

    def test_format_squad_score_puts_squad_first_based_on_win_flag(self):
        from discord_notifier import format_squad_score

        self.assertEqual(format_squad_score(8, 13, win=1), "13–8")
        self.assertEqual(format_squad_score(13, 10, win=0), "10–13")
        self.assertEqual(format_squad_score(13, 10, win=1), "13–10")
        self.assertEqual(format_squad_score(12, 12, win=0), "12–12")

    def test_format_played_at_brt_converts_utc_to_brt(self):
        from discord_notifier import format_played_at_brt

        self.assertEqual(format_played_at_brt("2026-12-27T21:22:14Z"), "27/12 18:22")
        self.assertEqual(format_played_at_brt("", fallback_month="2026-12"), "2026-12")

    def test_format_form_strip(self):
        from discord_notifier import format_form_strip

        self.assertEqual(format_form_strip(["W", "W", "L"]), "🟢🟢🔴")
        self.assertEqual(format_form_strip([]), "-")

    def test_pick_embed_color_reflects_form_and_streak(self):
        from discord_notifier import pick_embed_color

        self.assertEqual(pick_embed_color({"streak_type": "W", "streak_count": 3, "win_rate": 50.0}), 0x10B981)
        self.assertEqual(pick_embed_color({"streak_type": "W", "streak_count": 1, "win_rate": 65.0}), 0x10B981)
        self.assertEqual(pick_embed_color({"streak_type": "L", "streak_count": 3, "win_rate": 50.0}), 0xEF4444)
        self.assertEqual(pick_embed_color({"streak_type": "L", "streak_count": 1, "win_rate": 30.0}), 0xEF4444)
        self.assertEqual(pick_embed_color({"streak_type": "W", "streak_count": 1, "win_rate": 50.0}), 0xF97316)

    def test_build_discord_payload_rich_embed_structure_and_limits(self):
        from discord_notifier import build_discord_payload

        payload = build_discord_payload(
            _sample_squad_data(),
            _sample_matches_data(),
            maps_data=_sample_maps_data(),
            new_matches=4,
            trigger_source="local_bat",
        )

        self.assertIn("embeds", payload)
        self.assertEqual(len(payload["embeds"]), 1)
        embed = payload["embeds"][0]

        self.assertIn("title", embed)
        self.assertEqual(embed["url"], "https://cs2-discordial.pages.dev")
        self.assertEqual(embed["color"], 0x10B981)
        self.assertIn("+4 novas partidas", embed["description"])
        self.assertIn("partidas", embed["description"].lower())
        self.assertIn("footer", embed)
        self.assertIn("timestamp", embed)

        fields_by_name = {f["name"]: f["value"] for f in embed["fields"]}
        joined_all = " ".join(f"{f['name']} {f['value']}" for f in embed["fields"])

        self.assertIn("2026-12", joined_all)
        self.assertIn("GC", joined_all)
        self.assertIn("Steam", joined_all)
        self.assertIn("🟢🟢🔴", joined_all)
        self.assertIn("Cache", joined_all)
        self.assertIn("13–8", joined_all)
        self.assertIn("10–13", joined_all)
        self.assertIn("27/12 18:22", joined_all)
        # Sub with only 1 match should be excluded from Top 3 monthly highlights
        highlights_text = next(v for k, v in fields_by_name.items() if "Destaques" in k)
        self.assertIn("Kinha", highlights_text)
        self.assertNotIn("Sub", highlights_text)
        # Best map should be Nuke (70%, 10 games), not Anubis (1 game)
        best_map_text = next(v for k, v in fields_by_name.items() if "Mapa" in k)
        self.assertIn("Nuke", best_map_text)

        # Discord API limits
        self.assertLessEqual(len(embed["fields"]), 25)
        for field in embed["fields"]:
            self.assertLessEqual(len(field["value"]), 1024)
        total_chars = (
            len(embed.get("title", ""))
            + len(embed.get("description", ""))
            + len(embed.get("footer", {}).get("text", ""))
            + sum(len(f["name"]) + len(f["value"]) for f in embed["fields"])
        )
        self.assertLessEqual(total_chars, 5800)

    def test_build_discord_payload_handles_missing_optional_data(self):
        from discord_notifier import build_discord_payload

        minimal_squad = {
            "generatedAt": "2026-12-27T23:40:00Z",
            "monthsByPlatform": {"TODOS": []},
            "slices": {
                "TODOS::ALL": {
                    "totals": {"unique_matches": 0, "unique_wins": 0, "unique_loss": 0, "unique_win_rate": 0.0, "adr": 0.0, "kdr": 0.0},
                    "recentForm": {"results": [], "wins": 0, "losses": 0, "win_rate": 0.0, "streak_type": None, "streak_count": 0, "streak_label": "-"},
                }
            },
        }
        payload = build_discord_payload(minimal_squad, {}, maps_data=None, new_matches=0)
        self.assertEqual(len(payload["embeds"]), 1)
        self.assertLessEqual(len(payload["embeds"][0]["fields"]), 25)

    def test_send_discord_notification_posts_json_and_raises_on_error(self):
        import requests
        from discord_notifier import send_discord_notification

        ok_resp = MagicMock(status_code=204)
        ok_resp.raise_for_status = MagicMock()
        with patch("discord_notifier.requests.post", return_value=ok_resp) as mock_post:
            status = send_discord_notification("https://discord.com/api/webhooks/1/x", {"embeds": []})
        self.assertEqual(status, 204)
        mock_post.assert_called_once()

        err_resp = MagicMock(status_code=500)
        err_resp.raise_for_status.side_effect = requests.HTTPError("boom")
        with patch("discord_notifier.requests.post", return_value=err_resp):
            with self.assertRaises(requests.HTTPError):
                send_discord_notification("https://discord.com/api/webhooks/1/x", {"embeds": []})

    def test_build_discord_payload_ranks_highlights_by_gc_rating_when_available(self):
        from discord_notifier import build_discord_payload

        gc_advanced_data = {
            "slices": {
                "2026-12": [
                    {"nick": "Kinha", "avg_gc_rating": 1.10, "analyzed_matches": 20},
                    {"nick": "KrannDy", "avg_gc_rating": 1.22, "analyzed_matches": 15},
                    {"nick": "mch", "avg_gc_rating": 1.03, "analyzed_matches": 25},
                    {"nick": "Sub", "avg_gc_rating": 1.90, "analyzed_matches": 1},
                ]
            }
        }
        payload = build_discord_payload(
            _sample_squad_data(),
            _sample_matches_data(),
            maps_data=_sample_maps_data(),
            gc_advanced_data=gc_advanced_data,
            new_matches=2,
        )
        fields_by_name = {f["name"]: f["value"] for f in payload["embeds"][0]["fields"]}
        highlights_text = next(v for k, v in fields_by_name.items() if "Destaques" in k)
        lines = highlights_text.splitlines()
        self.assertIn("KrannDy", lines[0])
        self.assertIn("1.22", lines[0])
        self.assertIn("GC Rating", lines[0])
        self.assertIn("83.8", lines[0])
        self.assertIn("Kinha", lines[1])
        self.assertNotIn("Sub", highlights_text)

    def test_load_site_data_loads_gc_advanced_json(self):
        import json
        import os
        import tempfile
        from discord_notifier import load_site_data

        with tempfile.TemporaryDirectory() as tmpdir:
            for name, obj in (
                ("squad-poc.json", {"slices": {}}),
                ("matches.json", {"matchesByPlatform": {}}),
                ("maps.json", {"slices": {}}),
                ("gc-advanced.json", {"slices": {"ALL": []}}),
            ):
                with open(os.path.join(tmpdir, name), "w", encoding="utf-8") as fh:
                    json.dump(obj, fh)
            squad, matches, maps, gc_adv = load_site_data(tmpdir)
            self.assertEqual(squad, {"slices": {}})
            self.assertEqual(matches, {"matchesByPlatform": {}})
            self.assertEqual(maps, {"slices": {}})
            self.assertEqual(gc_adv, {"slices": {"ALL": []}})

            os.remove(os.path.join(tmpdir, "gc-advanced.json"))
            _, _, _, gc_adv_missing = load_site_data(tmpdir)
            self.assertIsNone(gc_adv_missing)


if __name__ == "__main__":
    unittest.main()
