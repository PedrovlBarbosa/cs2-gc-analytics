"""21st.dev-inspired dark obsidian theme tokens, CSS builder, and Plotly styling."""

from types import MappingProxyType
from typing import Any, Optional

THEME_TOKENS = MappingProxyType({
    "bg_canvas": "#09090b",
    "bg_surface": "#111114",
    "bg_elevated": "#18181b",
    "border_subtle": "rgba(255, 255, 255, 0.08)",
    "border_hover": "rgba(255, 255, 255, 0.16)",
    "accent_primary": "#f97316",
    "accent_sky": "#38bdf8",
    "accent_emerald": "#10b981",
    "accent_violet": "#a855f7",
    "text_primary": "#fafafa",
    "text_secondary": "#a1a1aa",
    "text_muted": "#71717a",
    "radius_outer": 16,
    "radius_inner": 10,
})


def build_global_css() -> str:
    """Return the global CSS stylesheet for the 21st.dev dark obsidian theme."""
    t = THEME_TOKENS
    return f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
    color: {t["text_primary"]};
}}

.stApp {{
    background:
        radial-gradient(ellipse 80% 50% at 50% -15%, rgba(249, 115, 22, 0.09), transparent 65%),
        radial-gradient(ellipse 60% 40% at 90% 10%, rgba(56, 189, 248, 0.05), transparent 60%),
        {t["bg_canvas"]};
}}

.block-container {{
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1440px;
}}

h1, h2, h3, h4, .hero-title, .section-title {{
    text-wrap: balance;
    letter-spacing: -0.02em;
}}

p, .hero-subtitle, .section-subtitle, .metric-sub, .highlight-sub {{
    text-wrap: pretty;
}}

img {{
    outline: 1px solid rgba(255, 255, 255, 0.1);
    outline-offset: -1px;
    border-radius: {t["radius_inner"]}px;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #0c0c0f 0%, #09090b 100%);
    border-right: 1px solid {t["border_subtle"]};
}}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{ padding-top: 1rem; }}
.sidebar-brand {{ background: linear-gradient(145deg, #18181b 0%, {t["bg_surface"]} 100%); border: 1px solid {t["border_subtle"]}; border-radius: {t["radius_outer"]}px; padding: 12px 14px; margin-bottom: 12px; }}
.sidebar-brand-top {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
.sidebar-brand-title {{ font-size: 0.96rem; font-weight: 800; color: {t["text_primary"]}; letter-spacing: -0.02em; }}
.sidebar-count-pill {{ font-size: 0.68rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; background: rgba(16, 185, 129, 0.14); border: 1px solid rgba(16, 185, 129, 0.35); color: #34d399; font-variant-numeric: tabular-nums; }}
.sidebar-brand-sub {{ font-size: 0.74rem; color: {t["text_secondary"]}; margin-top: 3px; }}
.sidebar-section-label {{ font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: {t["text_muted"]}; margin: 12px 0 6px 2px; }}

[data-testid="stSidebar"] .stButton > button {{
    min-height: 40px;
    border-radius: {t["radius_inner"]}px;
    border: 1px solid {t["border_subtle"]};
    background: {t["bg_surface"]};
    color: {t["text_primary"]};
    font-weight: 600;
    font-size: 0.84rem;
    transition-property: transform, background-color, border-color, box-shadow;
    transition-duration: 150ms;
    transition-timing-function: ease-out;
}}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
    background: linear-gradient(135deg, #f97316 0%, #ea580c 100%);
    border-color: rgba(251, 146, 60, 0.65);
    color: #09090b;
    font-weight: 700;
}}
[data-testid="stSidebar"] .stButton > button:hover {{
    background: {t["bg_elevated"]};
    border-color: rgba(249, 115, 22, 0.45);
    box-shadow: 0 0 0 1px rgba(249, 115, 22, 0.2), 0 6px 16px rgba(0, 0, 0, 0.45);
}}
[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {{
    background: linear-gradient(135deg, #fb923c 0%, #f97316 100%);
    color: #09090b;
}}
[data-testid="stSidebar"] .stButton > button:active {{ transform: scale(0.98); }}

/* Hero Shell */
.hero-shell {{
    background: linear-gradient(145deg, rgba(24, 24, 27, 0.88) 0%, rgba(17, 17, 20, 0.96) 100%);
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_outer"]}px;
    padding: 20px 24px;
    margin-bottom: 1.25rem;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.05);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
}}

.hero-left {{
    display: flex;
    flex-direction: column;
    gap: 6px;
}}

.hero-eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    width: fit-content;
}}

.status-pill {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.28);
    color: #34d399;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}}

.status-dot {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 8px #10b981;
}}

.hero-title {{
    font-size: clamp(1.65rem, 2.4vw, 2.25rem);
    font-weight: 800;
    line-height: 1.15;
    background: linear-gradient(120deg, #fafafa 0%, #e4e4e7 55%, #f97316 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}}

.hero-subtitle {{
    color: {t["text_secondary"]};
    font-size: 0.94rem;
    font-weight: 400;
}}

.hero-meta-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
}}

.hero-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    border-radius: {t["radius_inner"]}px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid {t["border_subtle"]};
    font-size: 0.8rem;
    color: {t["text_secondary"]};
    font-variant-numeric: tabular-nums;
}}

.hero-chip strong {{
    color: {t["text_primary"]};
    font-weight: 600;
}}

/* Section Header */
.section-header {{
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 12px;
    padding-bottom: 12px;
    margin-bottom: 16px;
    border-bottom: 1px solid {t["border_subtle"]};
}}

.section-title {{
    font-size: 1.15rem;
    font-weight: 700;
    color: {t["text_primary"]};
    margin: 0;
}}

.section-subtitle {{
    font-size: 0.84rem;
    color: {t["text_secondary"]};
    margin-top: 3px;
}}

.section-badge {{
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(249, 115, 22, 0.1);
    border: 1px solid rgba(249, 115, 22, 0.25);
    color: #fb923c;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}}

/* Bento Metric Cards */
.metric-card {{
    position: relative;
    overflow: hidden;
    background: linear-gradient(180deg, rgba(24, 24, 27, 0.72) 0%, {t["bg_surface"]} 100%);
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_outer"]}px;
    padding: 16px 18px;
    text-align: left;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.04);
    transition-property: transform, border-color, box-shadow;
    transition-duration: 180ms;
    transition-timing-function: ease-out;
}}

.metric-card::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 16px;
    right: 16px;
    height: 2px;
    border-radius: 2px;
    background: rgba(255, 255, 255, 0.14);
    opacity: 0.85;
}}

.metric-card--orange::before {{ background: linear-gradient(90deg, transparent, {t["accent_primary"]}, transparent); }}
.metric-card--emerald::before {{ background: linear-gradient(90deg, transparent, {t["accent_emerald"]}, transparent); }}
.metric-card--sky::before {{ background: linear-gradient(90deg, transparent, {t["accent_sky"]}, transparent); }}
.metric-card--violet::before {{ background: linear-gradient(90deg, transparent, {t["accent_violet"]}, transparent); }}

.metric-card:hover {{
    transform: translateY(-2px);
    border-color: {t["border_hover"]};
    box-shadow: 0 14px 30px rgba(0, 0, 0, 0.48), inset 0 1px 0 rgba(255, 255, 255, 0.07);
}}

.metric-head {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}}

.metric-title {{
    font-size: 0.75rem;
    color: {t["text_secondary"]};
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-weight: 600;
}}

.metric-pill {{
    font-size: 0.68rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid {t["border_subtle"]};
    color: {t["text_secondary"]};
}}

.metric-value {{
    font-family: 'Inter', sans-serif;
    font-variant-numeric: tabular-nums;
    font-size: 1.9rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: {t["text_primary"]};
    margin-top: 8px;
    line-height: 1.1;
}}

.metric-card--orange .metric-value {{ color: #fb923c; }}
.metric-card--emerald .metric-value {{ color: #34d399; }}
.metric-card--sky .metric-value {{ color: #38bdf8; }}
.metric-card--violet .metric-value {{ color: #c084fc; }}

.metric-sub {{
    font-variant-numeric: tabular-nums;
    font-size: 0.78rem;
    color: {t["text_secondary"]};
    margin-top: 6px;
}}

/* Highlight / Leader Cards */
.highlight-card {{
    position: relative;
    background: linear-gradient(145deg, #18181b 0%, {t["bg_surface"]} 100%);
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_outer"]}px;
    padding: 16px 18px;
    margin-bottom: 14px;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.04);
    transition-property: transform, border-color, box-shadow;
    transition-duration: 180ms;
    transition-timing-function: ease-out;
}}

.highlight-card:hover {{
    transform: translateY(-2px);
    border-color: {t["border_hover"]};
}}

.highlight-card--orange {{ border-left: 3px solid {t["accent_primary"]}; }}
.highlight-card--sky {{ border-left: 3px solid {t["accent_sky"]}; }}
.highlight-card--emerald {{ border-left: 3px solid {t["accent_emerald"]}; }}
.highlight-card--violet {{ border-left: 3px solid {t["accent_violet"]}; }}

.highlight-category {{
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: {t["text_secondary"]};
    margin-bottom: 6px;
}}

.highlight-main {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
}}

.highlight-nick {{
    font-size: 1.25rem;
    font-weight: 800;
    color: {t["text_primary"]};
}}

.highlight-card--orange .highlight-nick {{ color: #fb923c; }}
.highlight-card--sky .highlight-nick {{ color: #38bdf8; }}
.highlight-card--emerald .highlight-nick {{ color: #34d399; }}
.highlight-card--violet .highlight-nick {{ color: #c084fc; }}

.highlight-stat {{
    font-variant-numeric: tabular-nums;
    font-size: 0.92rem;
    font-weight: 700;
    color: {t["text_primary"]};
}}

.highlight-sub {{
    font-variant-numeric: tabular-nums;
    font-size: 0.78rem;
    color: {t["text_muted"]};
    margin-top: 6px;
}}

/* Squad Pills */
.squad-pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 6px;
}}

.squad-badge {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background: rgba(249, 115, 22, 0.1);
    color: #fdba74;
    border: 1px solid rgba(249, 115, 22, 0.28);
    padding: 5px 10px;
    border-radius: {t["radius_inner"]}px;
    font-size: 0.78rem;
    font-weight: 600;
    transition-property: background-color, border-color, transform;
    transition-duration: 150ms;
    transition-timing-function: ease-out;
}}

.squad-badge:hover {{
    background: rgba(249, 115, 22, 0.18);
    border-color: rgba(249, 115, 22, 0.5);
}}

/* Streamlit Controls: Segmented Control, Tabs, Charts, Tables */
[data-baseweb="button-group"] button,
[data-baseweb="tab-list"] button {{
    min-height: 40px;
    border-radius: {t["radius_inner"]}px;
    transition-property: background-color, color, border-color, transform;
    transition-duration: 150ms;
    transition-timing-function: ease-out;
}}

[data-baseweb="tab-list"] {{
    gap: 6px;
    border-bottom: 1px solid {t["border_subtle"]};
    padding-bottom: 4px;
}}

[data-baseweb="tab-list"] button[aria-selected="true"] {{
    background: rgba(249, 115, 22, 0.14);
    color: #fb923c;
}}

[data-testid="stPlotlyChart"] {{
    background: {t["bg_surface"]};
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_outer"]}px;
    padding: 8px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
}}

[data-testid="stDataFrame"],
[data-testid="stMetric"] {{
    background: {t["bg_surface"]};
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_outer"]}px;
    font-variant-numeric: tabular-nums;
}}

[data-testid="stMetric"] {{
    padding: 12px 14px;
}}

/* GC + Leetify Player Rating Card */
.rating-card {{
    background: linear-gradient(145deg, rgba(24, 24, 27, 0.92) 0%, {t["bg_surface"]} 100%);
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_outer"]}px;
    padding: 20px 24px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.05);
    margin-bottom: 14px;
}}

.rating-identity {{
    display: flex;
    align-items: center;
    gap: 16px;
}}

.rating-ring {{
    width: 68px;
    height: 68px;
    border-radius: 16px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    font-variant-numeric: tabular-nums;
    border: 1px solid {t["border_hover"]};
    background: rgba(255, 255, 255, 0.03);
}}

.rating-grade-text {{ font-size: 1.5rem; font-weight: 800; line-height: 1; }}
.rating-score-sub {{ font-size: 0.72rem; font-weight: 600; color: {t["text_secondary"]}; margin-top: 3px; }}
.rating-grade--S {{ background: rgba(249, 115, 22, 0.14); border-color: rgba(249, 115, 22, 0.45); color: #fb923c; }}
.rating-grade--A {{ background: rgba(16, 185, 129, 0.14); border-color: rgba(16, 185, 129, 0.45); color: #34d399; }}
.rating-grade--B {{ background: rgba(56, 189, 248, 0.14); border-color: rgba(56, 189, 248, 0.45); color: #38bdf8; }}
.rating-grade--C {{ background: rgba(168, 85, 247, 0.14); border-color: rgba(168, 85, 247, 0.45); color: #c084fc; }}
.rating-grade--D {{ background: rgba(239, 68, 68, 0.14); border-color: rgba(239, 68, 68, 0.45); color: #f87171; }}
.rating-nick {{ font-size: 1.45rem; font-weight: 800; color: {t["text_primary"]}; }}

.archetype-pill {{
    display: inline-flex;
    align-items: center;
    margin-top: 5px;
    padding: 3px 10px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.3);
    color: #38bdf8;
    font-size: 0.74rem;
    font-weight: 600;
}}

.stat-mini-grid {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
}}

.stat-mini {{
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_inner"]}px;
    padding: 8px 14px;
    min-width: 92px;
    font-variant-numeric: tabular-nums;
}}

.stat-mini-label {{
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: {t["text_muted"]};
    font-weight: 600;
}}

.stat-mini-val {{
    font-size: 1.05rem;
    font-weight: 700;
    color: {t["text_primary"]};
    margin-top: 2px;
}}

/* Leetify 6-Pillar Card */
.pillar-card {{
    background: linear-gradient(180deg, rgba(24, 24, 27, 0.75) 0%, {t["bg_surface"]} 100%);
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_outer"]}px;
    padding: 18px 20px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.04);
}}

.pillar-card-title {{
    font-size: 0.98rem;
    font-weight: 700;
    color: {t["text_primary"]};
    margin-bottom: 14px;
}}

.pillar-row {{
    margin-bottom: 12px;
}}

.pillar-row:last-child {{
    margin-bottom: 0;
}}

.pillar-meta {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.82rem;
    margin-bottom: 5px;
    font-variant-numeric: tabular-nums;
}}

.pillar-label {{
    font-weight: 600;
    color: {t["text_primary"]};
}}

.pillar-detail {{
    color: {t["text_muted"]};
    font-size: 0.74rem;
    margin-left: 6px;
}}

.pillar-right {{
    display: flex;
    align-items: center;
    gap: 8px;
}}

.pillar-score {{
    font-weight: 700;
    color: {t["text_primary"]};
}}

.pillar-grade {{
    padding: 1px 7px;
    border-radius: 6px;
    font-size: 0.7rem;
    font-weight: 700;
    border: 1px solid {t["border_subtle"]};
}}

.pillar-bar-bg {{
    height: 7px;
    border-radius: 6px;
    background: #18181b;
    border: 1px solid rgba(255, 255, 255, 0.05);
    overflow: hidden;
}}

.pillar-bar-fill {{
    height: 100%;
    border-radius: 6px;
    transition-property: width;
    transition-duration: 500ms;
    transition-timing-function: ease-out;
}}

/* Recent Form Strip */
.form-strip {{
    background: {t["bg_surface"]};
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_outer"]}px;
    padding: 12px 18px;
    margin-bottom: 14px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    font-variant-numeric: tabular-nums;
}}

.form-strip-left {{
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
}}

.form-strip-title {{
    font-size: 0.82rem;
    font-weight: 700;
    color: {t["text_secondary"]};
    text-transform: uppercase;
    letter-spacing: 0.04em;
}}

.form-pills {{
    display: inline-flex;
    gap: 5px;
    align-items: center;
}}

.form-pill--W,
.form-pill--L {{
    width: 24px;
    height: 24px;
    border-radius: 7px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.72rem;
    font-weight: 800;
}}

.form-pill--W {{
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(16, 185, 129, 0.45);
    color: #34d399;
}}

.form-pill--L {{
    background: rgba(239, 68, 68, 0.14);
    border: 1px solid rgba(239, 68, 68, 0.4);
    color: #f87171;
}}

.streak-badge {{
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid {t["border_subtle"]};
    font-size: 0.76rem;
    font-weight: 700;
    color: {t["text_primary"]};
}}

/* Match History Feed */
.match-feed {{
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-bottom: 14px;
}}

.match-row {{
    background: {t["bg_surface"]};
    border: 1px solid {t["border_subtle"]};
    border-radius: {t["radius_inner"]}px;
    padding: 10px 14px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    font-variant-numeric: tabular-nums;
    transition-property: border-color, transform;
    transition-duration: 150ms;
    transition-timing-function: ease-out;
}}

.match-row:hover {{
    border-color: {t["border_hover"]};
}}

.match-row--win {{ border-left: 3px solid {t["accent_emerald"]}; }}
.match-row--loss {{ border-left: 3px solid #ef4444; }}

.match-main {{
    display: flex;
    align-items: center;
    gap: 12px;
}}

.match-map {{
    font-weight: 700;
    font-size: 0.9rem;
    color: {t["text_primary"]};
    min-width: 96px;
}}

.match-score {{
    font-weight: 800;
    font-size: 0.92rem;
    color: {t["text_primary"]};
    padding: 2px 8px;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.04);
}}

.match-meta {{
    font-size: 0.78rem;
    color: {t["text_secondary"]};
}}

/* Map Tier Badges */
.tier-badge {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 0.74rem;
    font-weight: 800;
}}

.tier-badge--S {{ background: rgba(249, 115, 22, 0.16); color: #fb923c; }}
.tier-badge--A {{ background: rgba(16, 185, 129, 0.16); color: #34d399; }}
.tier-badge--B {{ background: rgba(56, 189, 248, 0.16); color: #38bdf8; }}
.tier-badge--C {{ background: rgba(168, 85, 247, 0.16); color: #c084fc; }}
.tier-badge--D {{ background: rgba(239, 68, 68, 0.16); color: #f87171; }}
</style>"""


def style_plotly_figure(fig: Any, height: Optional[int] = None, **extra_layout: Any) -> Any:
    """Apply cohesive 21st.dev dark obsidian styling to a Plotly figure."""
    t = THEME_TOKENS
    layout_kwargs: dict[str, Any] = {
        "template": "plotly_dark",
        "paper_bgcolor": t["bg_surface"],
        "plot_bgcolor": "rgba(17, 17, 20, 0)",
        "font": {"family": "Inter, -apple-system, BlinkMacSystemFont, sans-serif", "color": "#e4e4e7", "size": 12},
        "title_font": {"size": 15, "color": t["text_primary"]},
        "margin": {"l": 44, "r": 24, "t": 48, "b": 40},
        "hoverlabel": {
            "bgcolor": t["bg_elevated"],
            "bordercolor": "rgba(255, 255, 255, 0.14)",
            "font": {"color": t["text_primary"], "size": 12},
        },
        "xaxis": {"gridcolor": "rgba(255, 255, 255, 0.06)", "zerolinecolor": "rgba(255, 255, 255, 0.08)"},
        "yaxis": {"gridcolor": "rgba(255, 255, 255, 0.06)", "zerolinecolor": "rgba(255, 255, 255, 0.08)"},
    }
    if height is not None:
        layout_kwargs["height"] = height
    if extra_layout:
        layout_kwargs.update(extra_layout)

    fig.update_layout(**layout_kwargs)
    return fig
