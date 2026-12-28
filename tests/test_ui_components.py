import unittest


class TestUiComponents(unittest.TestCase):
    def test_render_hero_header_renders_fields_and_escapes_html(self):
        from ui_components import render_hero_header

        html_out = render_hero_header(
            title="CS2 <script>alert(1)</script>",
            subtitle="Painel <img src=x>",
            period_label="2026-12",
            platform_tag="Gamers Club",
            player_count=11,
        )
        self.assertIn("hero-shell", html_out)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)
        self.assertIn("2026-12", html_out)
        self.assertIn("Gamers Club", html_out)
        self.assertIn("11", html_out)

    def test_render_metric_card_renders_accent_badge_and_escapes_html(self):
        from ui_components import render_metric_card

        html_out = render_metric_card(
            label="Win Rate <b>Test</b>",
            value="58.4%",
            subtext="Taxa <script>bad()</script>",
            accent="emerald",
            badge="GC + Steam",
        )
        self.assertIn("metric-card", html_out)
        self.assertIn("metric-card--emerald", html_out)
        self.assertIn("58.4%", html_out)
        self.assertIn("GC + Steam", html_out)
        self.assertIn("&lt;script&gt;bad()&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

        for accent in ("orange", "emerald", "sky", "violet"):
            card = render_metric_card("KPI", "10", "sub", accent=accent)
            self.assertIn(f"metric-card--{accent}", card)

    def test_render_leader_card_renders_and_escapes_html(self):
        from ui_components import render_leader_card

        html_out = render_leader_card(
            category="Maior ADR",
            nick="<script>KrannDy</script>",
            stat_text="94.2 ADR",
            subtext="Dano médio por round",
            accent="sky",
        )
        self.assertIn("highlight-card", html_out)
        self.assertIn("Maior ADR", html_out)
        self.assertIn("94.2 ADR", html_out)
        self.assertIn("Dano médio por round", html_out)
        self.assertIn("&lt;script&gt;KrannDy&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_render_section_header_renders_and_escapes_html(self):
        from ui_components import render_section_header

        html_out = render_section_header(
            title="Totais <script>x</script>",
            subtitle="Resumo do squad",
            badge="LIVE",
        )
        self.assertIn("section-header", html_out)
        self.assertIn("Resumo do squad", html_out)
        self.assertIn("LIVE", html_out)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_render_squad_pills_renders_all_and_escapes_html(self):
        from ui_components import render_squad_pills

        players = ["KrannDy", "Art", "<script>Hacker</script>"]
        html_out = render_squad_pills(players)
        self.assertIn("squad-pills", html_out)
        self.assertEqual(html_out.count("squad-badge"), 3)
        self.assertIn("KrannDy", html_out)
        self.assertIn("Art", html_out)
        self.assertIn("&lt;script&gt;Hacker&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_render_player_rating_card_and_escapes_html(self):
        from ui_components import render_player_rating_card

        html_out = render_player_rating_card(
            nick="<script>KrannDy</script>",
            overall_score=86.4,
            overall_grade="S",
            archetype="Entry Fragger",
            stats_summary={"K/D": "1.32", "ADR": "91.4", "Win Rate": "62.0%", "Jogos": "24"},
        )
        self.assertIn("rating-card", html_out)
        self.assertIn("86.4", html_out)
        self.assertIn("Entry Fragger", html_out)
        self.assertIn("1.32", html_out)
        self.assertIn("&lt;script&gt;KrannDy&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_render_leetify_bars_card_and_escapes_html(self):
        from ui_components import render_leetify_bars_card

        pillars = [
            {"key": "Aim", "label": "Mira & Precisão", "score": 82.0, "grade": "A", "detail": "HS 51%"},
            {"key": "Impact", "label": "Impacto", "score": 76.5, "grade": "A", "detail": "ADR 89"},
        ]
        html_out = render_leetify_bars_card(pillars, title="Pilares <script>x</script>")
        self.assertIn("pillar-card", html_out)
        self.assertIn("Mira &amp; Precisão", html_out)
        self.assertIn("82", html_out)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_render_form_strip_and_escapes_html(self):
        from ui_components import render_form_strip

        form = {
            "results": ["W", "W", "L", "W"],
            "wins": 3,
            "losses": 1,
            "win_rate": 75.0,
            "streak_type": "W",
            "streak_count": 2,
            "streak_label": "🔥 2V",
        }
        html_out = render_form_strip(form, title="Forma <script>y</script>")
        self.assertIn("form-strip", html_out)
        self.assertIn("form-pill--W", html_out)
        self.assertIn("form-pill--L", html_out)
        self.assertIn("75.0%", html_out)
        self.assertIn("&lt;script&gt;y&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_render_match_history_cards_and_escapes_html(self):
        from ui_components import render_match_history_cards

        records = [
            {
                "win": 1,
                "map": "de_mirage",
                "score": "13 x 8",
                "platform": "🏅 GC",
                "detail": "<script>KrannDy</script> • 24/14",
            },
            {
                "win": 0,
                "map": "de_inferno",
                "score": "9 x 13",
                "platform": "🎯 Premier",
                "detail": "Art • 16/19",
            },
        ]
        html_out = render_match_history_cards(records, limit=10)
        self.assertIn("match-feed", html_out)
        self.assertIn("match-row--win", html_out)
        self.assertIn("match-row--loss", html_out)
        self.assertIn("de_mirage", html_out)
        self.assertIn("13 x 8", html_out)
        self.assertIn("&lt;script&gt;KrannDy&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_render_hitbox_body_card_escapes_title(self):
        from ui_components import render_hitbox_body_card

        html_out = render_hitbox_body_card(20.0, 40.0, 20.0, 10.0, 10.0, total_hits=100, is_real=True, title="Hitbox <script>z</script>")
        self.assertIn("20.0%", html_out)
        self.assertIn("&lt;script&gt;z&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_render_sidebar_brand_and_escapes_html(self):
        from ui_components import render_sidebar_brand

        html_out = render_sidebar_brand(
            title="Squad <script>x</script>",
            subtitle="GC + Leetify",
            squad_count=11,
        )
        self.assertIn("sidebar-brand", html_out)
        self.assertIn("11", html_out)
        self.assertIn("GC + Leetify", html_out)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", html_out)
        self.assertNotIn("<script>", html_out)

    def test_no_component_contains_blank_lines_for_markdown_safety(self):
        from ui_components import (
            render_form_strip,
            render_hero_header,
            render_leader_card,
            render_leetify_bars_card,
            render_match_history_cards,
            render_metric_card,
            render_player_rating_card,
            render_section_header,
            render_sidebar_brand,
            render_squad_pills,
        )

        outputs = [
            render_metric_card("Partidas do Time", "18", "9V - 9D", badge=None),
            render_metric_card("ADR", "78.9", "", badge=None),
            render_section_header("Titulo", "", badge=None),
            render_leader_card("Cat", "Nick", "1.2", ""),
            render_hero_header("Title", "Sub", "2026-12", "GC", 8),
            render_sidebar_brand("Squad", "GC + Leetify", 8),
            render_player_rating_card("KrannDy", 75.0, "A", "Entry", {"K/D": "1.2"}),
            render_leetify_bars_card([{"key": "Aim", "label": "Mira", "score": 74.0, "grade": "B", "detail": ""}]),
            render_form_strip({"results": ["W", "L"], "wins": 1, "losses": 1, "win_rate": 50.0, "streak_label": "1V"}),
            render_match_history_cards([{"win": 1, "map": "de_mirage", "score": "13 x 8", "platform": "GC", "detail": "KrannDy"}]),
            render_squad_pills(["KrannDy", "Art"]),
        ]
        for out in outputs:
            lines = out.splitlines()
            self.assertTrue(all(line.strip() for line in lines), f"Blank line found in HTML:\n{out}")


if __name__ == "__main__":
    unittest.main()
