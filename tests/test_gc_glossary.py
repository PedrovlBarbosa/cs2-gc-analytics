import json
import os
import tempfile
import unittest

import pandas as pd


REAL_PLAYER_ARCHETYPES = [
    "mvp", "entry_king", "wallbanger", "quad_kill", "grenade_master",
    "weapon_denier", "ice_cold", "avenger", "croucher", "tourist",
    "eco_king", "steamroller", "protected", "pistol_king", "flash_banger",
    "chicken_slayer", "x_ray", "stealth_walker", "headshot_machine", "fearless",
    "defuse_specialist", "awp_specialist", "scope_lover", "investor", "first_to_spot",
    "daredevil", "bomb_planter", "weapon_loyalist", "survivor", "smoke_king",
    "pyromaniac", "nervous_defuser", "laser_aim", "indecisive", "chatterbox",
    "butcher", "ace",
]

LEGACY_PLAYER_ARCHETYPES = [
    "support", "sniper", "lurker", "trader", "wall", "carry", "fragger",
    "clutch_king", "flash_master",
]

REAL_MATCH_ARCHETYPES = [
    "solid_win", "stomp", "seesaw", "late_scare", "close_game", "overtime",
    "comeback", "clutch_fest", "carried", "double_pistol", "streak",
]

REAL_INSIGHTS = [
    "biggest_rivalry", "star_duel", "match_points_saved", "opening_battle",
    "cheapest_round", "last_second_defuse", "play_of_the_match", "turning_point",
    "quick_multikill", "decisive_round", "quick_draw", "match_clutch",
    "against_all_odds", "impossible_round", "collateral",
]


class TestGcGlossary(unittest.TestCase):
    def test_glossary_covers_all_real_player_match_archetypes_and_insights(self):
        from analytics.gc_glossary import (
            ARCHETYPE_TIERS,
            MATCH_ARCHETYPES,
            MATCH_INSIGHTS,
            PLAYER_ARCHETYPES,
            format_player_archetype,
            get_glossary_payload,
        )

        self.assertEqual(set(ARCHETYPE_TIERS.keys()), {"mvp", "prestige", "solid", "fun"})

        for key in REAL_PLAYER_ARCHETYPES + LEGACY_PLAYER_ARCHETYPES:
            self.assertIn(key, PLAYER_ARCHETYPES, f"Missing player archetype: {key}")
            entry = PLAYER_ARCHETYPES[key]
            self.assertTrue(entry.get("label"))
            self.assertIn(entry.get("tier"), ARCHETYPE_TIERS)
            self.assertTrue(entry.get("desc"))

        for key in REAL_MATCH_ARCHETYPES:
            self.assertIn(key, MATCH_ARCHETYPES, f"Missing match archetype: {key}")
            self.assertTrue(MATCH_ARCHETYPES[key].get("label"))
            self.assertTrue(MATCH_ARCHETYPES[key].get("desc"))

        for key in REAL_INSIGHTS:
            self.assertIn(key, MATCH_INSIGHTS, f"Missing match insight: {key}")
            self.assertTrue(MATCH_INSIGHTS[key].get("label"))
            self.assertTrue(MATCH_INSIGHTS[key].get("desc"))

        formatted = format_player_archetype("wallbanger", tier="prestige", value=2)
        self.assertEqual(formatted["tier"], "prestige")
        self.assertIn("parede", formatted["desc"].lower())
        self.assertIn("Prestígio", formatted["tooltip"])

        payload = get_glossary_payload()
        self.assertIn("playerArchetypes", payload)
        self.assertIn("matchArchetypes", payload)
        self.assertIn("insights", payload)
        self.assertIn("metrics", payload)
        self.assertIn("tiers", payload)
        # Ensure JSON serializable
        json.dumps(payload, ensure_ascii=False)

    def test_exports_include_glossary_and_archetype_value(self):
        from export_site_data import (
            _serialize_gc_squad_player,
            export_gc_advanced_data,
            export_matches_data,
        )

        merged = _serialize_gc_squad_player(
            {"nick": "KrannDy", "kills": 20, "deaths": 10},
            {"nick": "KrannDy", "kills": 20, "deaths": 10, "archetype_key": "wallbanger", "archetype_tier": "prestige", "archetype_value": 2.0},
        )
        self.assertEqual(merged["archetype_value"], 2.0)

        with tempfile.TemporaryDirectory() as tmpdir:
            m_path = os.path.join(tmpdir, "matches.json")
            g_path = os.path.join(tmpdir, "gc-advanced.json")
            m_payload = export_matches_data(output_path=m_path, limit=5)
            g_payload = export_gc_advanced_data(output_path=g_path)
            self.assertIn("glossary", m_payload)
            self.assertIn("glossary", g_payload)
            self.assertIn("wallbanger", m_payload["glossary"]["playerArchetypes"])
            self.assertIn("last_second_defuse", m_payload["glossary"]["insights"])

    def test_format_gc_insight_supports_all_new_insight_keys(self):
        from dashboard.tab_matches import format_gc_insight

        nicks = {"108698": "KrannDy", "89302": "mch"}

        t, d = format_gc_insight({"key": "last_second_defuse", "params": {"left": 0.4, "player": "108698", "round": 21}}, nicks)
        self.assertIn("Defuse", t)
        self.assertIn("KrannDy", d)
        self.assertIn("21", d)

        t, d = format_gc_insight({"key": "play_of_the_match", "params": {"play": "1v4", "player": "89302", "round": 4}}, nicks)
        self.assertIn("Jogada", t)
        self.assertIn("1v4", d)

        t, d = format_gc_insight({"key": "turning_point", "params": {"before": 0.42, "after": 0.82, "player": "108698", "round": 6}}, nicks)
        self.assertIn("Virada", t)
        self.assertIn("42%", d)
        self.assertIn("82%", d)

        t, d = format_gc_insight({"key": "quick_multikill", "params": {"kills": 3, "player": "108698", "round": 2, "seconds": 1.8}}, nicks)
        self.assertIn("3K", d)
        self.assertIn("1.8s", d)

        t, d = format_gc_insight({"key": "collateral", "params": {"kills": 2, "player": "89302", "round": 22, "weapon": "AWP"}}, nicks)
        self.assertIn("AWP", d)
        self.assertIn("Colateral", t)

        t, d = format_gc_insight({"key": "impossible_round", "params": {"alive": 2, "aliveOpponent": 5, "round": 17, "winner": "A"}}, nicks)
        self.assertIn("2v5", d)

        t, d = format_gc_insight({"key": "opening_battle", "params": {"conversion": 0.79, "openings": 14, "team": "A", "total": 17}}, nicks)
        self.assertIn("14/17", d)

        t, d = format_gc_insight({"key": "decisive_round", "params": {"player": "108698", "round": 9, "swing": 1.26}}, nicks)
        self.assertIn("KrannDy", d)

        t, d = format_gc_insight({"key": "quick_draw", "params": {"player": "89302", "round": 28, "seconds": 4.4}}, nicks)
        self.assertIn("4.4s", d)


if __name__ == "__main__":
    unittest.main()
