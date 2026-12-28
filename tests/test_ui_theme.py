import unittest
import plotly.graph_objects as go


class TestUiTheme(unittest.TestCase):
    def test_theme_tokens_structure_and_concentric_radius(self):
        from ui_theme import THEME_TOKENS

        required_keys = {
            "bg_canvas",
            "bg_surface",
            "border_subtle",
            "accent_primary",
            "radius_outer",
            "radius_inner",
        }
        self.assertTrue(required_keys.issubset(THEME_TOKENS.keys()))
        self.assertEqual(THEME_TOKENS["bg_canvas"], "#09090b")
        self.assertEqual(THEME_TOKENS["bg_surface"], "#111114")
        self.assertGreater(THEME_TOKENS["radius_outer"], THEME_TOKENS["radius_inner"])

    def test_build_global_css_contains_polish_and_avoids_anti_patterns(self):
        from ui_theme import build_global_css

        css = build_global_css()
        self.assertTrue(css.strip().startswith("<style>"))
        self.assertTrue(css.strip().endswith("</style>"))

        for expected in (
            "-webkit-font-smoothing: antialiased",
            "font-variant-numeric: tabular-nums",
            "text-wrap: balance",
            "transition-property:",
            ".hero-shell",
            ".metric-card",
            ".highlight-card",
            ".squad-badge",
            ".section-header",
            ".rating-card",
            ".pillar-card",
            ".form-strip",
            ".match-feed",
            ".tier-badge",
        ):
            self.assertIn(expected, css)

        self.assertNotIn("transition: all", css)
        self.assertNotIn("will-change: all", css)

    def test_style_plotly_figure_applies_obsidian_surface_and_preserves_existing(self):
        from ui_theme import style_plotly_figure

        fig = go.Figure(data=[go.Bar(x=["A", "B"], y=[10, 20])])
        fig.update_layout(title="Original Title", barmode="group")

        styled = style_plotly_figure(fig, height=360)
        self.assertIs(styled, fig)
        self.assertEqual(styled.layout.paper_bgcolor, "#111114")
        self.assertEqual(styled.layout.plot_bgcolor, "rgba(17, 17, 20, 0)")
        self.assertEqual(styled.layout.height, 360)
        self.assertEqual(styled.layout.title.text, "Original Title")
        self.assertEqual(styled.layout.barmode, "group")
        self.assertEqual(len(styled.data), 1)


if __name__ == "__main__":
    unittest.main()
