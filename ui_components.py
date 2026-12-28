"""Reusable, XSS-safe HTML UI components for the CS2 Squad Analytics dashboard."""

from html import escape
from typing import Any, Dict, Iterable, List, Optional

_VALID_ACCENTS = {"orange", "emerald", "sky", "violet"}


def _safe_accent(accent: str) -> str:
    return accent if accent in _VALID_ACCENTS else "orange"


def _grade_class(grade: str) -> str:
    base = (grade or "B").strip()[:1].upper()
    return base if base in {"S", "A", "B", "C", "D"} else "B"


def _pillar_gradient(score: float) -> str:
    if score >= 80:
        return "linear-gradient(90deg, #059669, #34d399)"
    if score >= 65:
        return "linear-gradient(90deg, #0284c7, #38bdf8)"
    if score >= 50:
        return "linear-gradient(90deg, #ea580c, #fb923c)"
    return "linear-gradient(90deg, #dc2626, #f87171)"


def _compact_html(raw: str) -> str:
    """Strip blank lines and leading indentation so Markdown never splits an HTML block."""
    return "".join(line.strip() for line in raw.splitlines() if line.strip())


def render_hero_header(
    title: str,
    subtitle: str,
    period_label: str,
    platform_tag: str,
    player_count: int,
) -> str:
    """Render the top 21st.dev-style SaaS hero shell with live metadata chips."""
    safe_title = escape(str(title))
    safe_subtitle = escape(str(subtitle))
    safe_period = escape(str(period_label))
    safe_platform = escape(str(platform_tag))
    safe_count = escape(str(player_count))

    return _compact_html(f"""
<div class="hero-shell">
    <div class="hero-left">
        <div class="hero-eyebrow">
            <span class="status-pill"><span class="status-dot"></span>Telemetry Active</span>
        </div>
        <div class="hero-title">{safe_title}</div>
        <div class="hero-subtitle">{safe_subtitle}</div>
    </div>
    <div class="hero-meta-row">
        <div class="hero-chip">Período: <strong>{safe_period}</strong></div>
        <div class="hero-chip">Plataforma: <strong>{safe_platform}</strong></div>
        <div class="hero-chip">Roster: <strong>{safe_count} jogadores</strong></div>
    </div>
</div>
""")


def render_section_header(
    title: str,
    subtitle: str = "",
    badge: Optional[str] = None,
) -> str:
    """Render a section header with optional right-aligned status badge."""
    safe_title = escape(str(title))
    safe_subtitle = escape(str(subtitle))
    subtitle_html = f'<div class="section-subtitle">{safe_subtitle}</div>' if subtitle else ""
    badge_html = f'<span class="section-badge">{escape(str(badge))}</span>' if badge else ""

    return _compact_html(f"""
<div class="section-header">
    <div>
        <h3 class="section-title">{safe_title}</h3>
        {subtitle_html}
    </div>
    {badge_html}
</div>
""")


def render_metric_card(
    label: str,
    value: str,
    subtext: str = "",
    accent: str = "orange",
    badge: Optional[str] = None,
) -> str:
    """Render a Bento KPI card with semantic top-edge accent and tabular numerals."""
    safe_label = escape(str(label))
    safe_value = escape(str(value))
    safe_subtext = escape(str(subtext))
    accent_cls = _safe_accent(accent)
    badge_html = f'<span class="metric-pill">{escape(str(badge))}</span>' if badge else ""
    sub_html = f'<div class="metric-sub">{safe_subtext}</div>' if subtext else ""

    return _compact_html(f"""
<div class="metric-card metric-card--{accent_cls}">
    <div class="metric-head">
        <div class="metric-title">{safe_label}</div>
        {badge_html}
    </div>
    <div class="metric-value">{safe_value}</div>
    {sub_html}
</div>
""")


def render_leader_card(
    category: str,
    nick: str,
    stat_text: str,
    subtext: str = "",
    accent: str = "orange",
) -> str:
    """Render a squad leader highlight card with semantic left border accent."""
    safe_cat = escape(str(category))
    safe_nick = escape(str(nick))
    safe_stat = escape(str(stat_text))
    safe_sub = escape(str(subtext))
    accent_cls = _safe_accent(accent)
    sub_html = f'<div class="highlight-sub">{safe_sub}</div>' if subtext else ""

    return _compact_html(f"""
<div class="highlight-card highlight-card--{accent_cls}">
    <div class="highlight-category">{safe_cat}</div>
    <div class="highlight-main">
        <span class="highlight-nick">{safe_nick}</span>
        <span class="highlight-stat">{safe_stat}</span>
    </div>
    {sub_html}
</div>
""")


def render_squad_pills(players: Iterable[str]) -> str:
    """Render a flex-wrapped pill grid of core squad players."""
    pills = "".join(
        f'<span class="squad-badge">🎮 {escape(str(nick))}</span>'
        for nick in players
    )
    return f'<div class="squad-pills">{pills}</div>'


def render_sidebar_brand(title: str, subtitle: str, squad_count: int) -> str:
    """Render a compact 21st.dev obsidian header block for the sidebar."""
    safe_title = escape(str(title))
    safe_sub = escape(str(subtitle))
    safe_cnt = escape(str(squad_count))
    return _compact_html(f"""
<div class="sidebar-brand">
    <div class="sidebar-brand-top">
        <span class="sidebar-brand-title">🎯 {safe_title}</span>
        <span class="sidebar-count-pill">{safe_cnt} ativos</span>
    </div>
    <div class="sidebar-brand-sub">{safe_sub}</div>
</div>
""")


def render_player_rating_card(
    nick: str,
    overall_score: float,
    overall_grade: str,
    archetype: str,
    stats_summary: Dict[str, Any],
) -> str:
    """Render a flagship GC + Leetify player overview card with grade ring and role."""
    safe_nick = escape(str(nick))
    safe_grade = escape(str(overall_grade))
    grade_cls = _grade_class(overall_grade)
    safe_arch = escape(str(archetype))
    score_val = f"{float(overall_score):.1f}"

    minis = "".join(
        f'<div class="stat-mini">'
        f'<div class="stat-mini-label">{escape(str(k))}</div>'
        f'<div class="stat-mini-val">{escape(str(v))}</div>'
        f"</div>"
        for k, v in stats_summary.items()
    )

    return _compact_html(f"""
<div class="rating-card">
    <div class="rating-identity">
        <div class="rating-ring rating-grade--{grade_cls}">
            <span class="rating-grade-text">{safe_grade}</span>
            <span class="rating-score-sub">{score_val}</span>
        </div>
        <div>
            <div class="rating-nick">{safe_nick}</div>
            <span class="archetype-pill">{safe_arch}</span>
        </div>
    </div>
    <div class="stat-mini-grid">{minis}</div>
</div>
""")


def render_leetify_bars_card(
    pillars: List[Dict[str, Any]],
    title: str = "Pilares de Performance (GC + Leetify)",
) -> str:
    """Render the 6-pillar Leetify-style breakdown card with animated progress bars."""
    safe_title = escape(str(title))
    rows_html = []
    for p in pillars:
        label = escape(str(p.get("label", p.get("key", ""))))
        detail = escape(str(p.get("detail", "")))
        score = max(0.0, min(100.0, float(p.get("score", 0.0))))
        grade = escape(str(p.get("grade", "B")))
        grade_cls = _grade_class(grade)
        grad = _pillar_gradient(score)
        detail_html = f'<span class="pillar-detail">({detail})</span>' if detail else ""
        rows_html.append(
            f'<div class="pillar-row">'
            f'<div class="pillar-meta">'
            f'<span><span class="pillar-label">{label}</span>{detail_html}</span>'
            f'<span class="pillar-right">'
            f'<span class="pillar-score">{score:.0f}</span>'
            f'<span class="pillar-grade rating-grade--{grade_cls}">{grade}</span>'
            f"</span>"
            f"</div>"
            f'<div class="pillar-bar-bg"><div class="pillar-bar-fill" style="width:{score:.1f}%;background:{grad};"></div></div>'
            f"</div>"
        )

    return _compact_html(f"""
<div class="pillar-card">
    <div class="pillar-card-title">{safe_title}</div>
    {''.join(rows_html)}
</div>
""")


def render_form_strip(
    form_data: Dict[str, Any],
    title: str = "Forma Recente (Últimos 10)",
) -> str:
    """Render a compact W/L form strip with streak badge and win rate."""
    safe_title = escape(str(title))
    results = form_data.get("results", [])
    pills_html = "".join(
        f'<span class="form-pill--{"W" if r == "W" else "L"}">{"V" if r == "W" else "D"}</span>'
        for r in results
    )
    if not pills_html:
        pills_html = '<span class="match-meta">Sem partidas recentes</span>'

    wins = int(form_data.get("wins", 0))
    losses = int(form_data.get("losses", 0))
    wr = float(form_data.get("win_rate", 0.0))
    streak = escape(str(form_data.get("streak_label", "-")))

    return _compact_html(f"""
<div class="form-strip">
    <div class="form-strip-left">
        <span class="form-strip-title">{safe_title}</span>
        <div class="form-pills">{pills_html}</div>
    </div>
    <div class="form-strip-left">
        <span class="match-meta"><b>{wins}V - {losses}D</b> ({wr:.1f}%)</span>
        <span class="streak-badge">Sequência: {streak}</span>
    </div>
</div>
""")


def render_match_history_cards(
    records: List[Dict[str, Any]],
    limit: int = 10,
) -> str:
    """Render a compact GC/Leetify-style visual match feed."""
    rows_html = []
    for rec in records[:limit]:
        is_win = int(rec.get("win", 0)) == 1
        row_cls = "match-row--win" if is_win else "match-row--loss"
        badge = "🏆 V" if is_win else "❌ D"
        map_name = escape(str(rec.get("map", "-")))
        score = escape(str(rec.get("score", "0 x 0")))
        platform = escape(str(rec.get("platform", "")))
        detail = escape(str(rec.get("detail", "")))
        rows_html.append(
            f'<div class="match-row {row_cls}">'
            f'<div class="match-main">'
            f'<span class="match-meta">{badge}</span>'
            f'<span class="match-map">{map_name}</span>'
            f'<span class="match-score">{score}</span>'
            f'<span class="match-meta">{platform}</span>'
            f"</div>"
            f'<div class="match-meta">{detail}</div>'
            f"</div>"
        )
    return f'<div class="match-feed">{"".join(rows_html)}</div>'


def render_hitbox_body_card(
    head_pct: float,
    chest_pct: float,
    stomach_pct: float,
    arms_pct: float,
    legs_pct: float,
    total_hits: int = 0,
    is_real: bool = False,
    title: str = "Hitbox • Distribuição de Tiros",
) -> str:
    """Render the anatomical SVG hitbox distribution card."""
    safe_title = escape(str(title))
    if is_real and total_hits > 0:
        badge_html = f"<span class='badge real'>{int(total_hits):,} tiros computados</span>"
    else:
        badge_html = "<span class='badge calib'>Calibrado c/ Head Accuracy Real</span>"

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
    body {{ background: transparent; color: #fafafa; padding: 2px; overflow: hidden; -webkit-font-smoothing: antialiased; }}
    .card {{
        background: linear-gradient(145deg, #18181b 0%, #111114 100%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 16px 20px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.04);
    }}
    .header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        padding-bottom: 10px;
    }}
    .title-box h3 {{
        font-size: 1.05rem;
        font-weight: 800;
        color: #fafafa;
        display: flex;
        align-items: center;
        gap: 6px;
    }}
    .subtitle {{ font-size: 0.76rem; color: #a1a1aa; margin-top: 2px; }}
    .badge {{
        font-size: 0.72rem;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 20px;
        font-variant-numeric: tabular-nums;
    }}
    .badge.real {{ background: rgba(56, 189, 248, 0.12); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.35); }}
    .badge.calib {{ background: rgba(16, 185, 129, 0.12); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.35); }}
    .body-content {{ display: flex; flex-direction: row; align-items: center; justify-content: space-between; gap: 20px; }}
    .silhouette-wrapper {{
        position: relative;
        width: 210px;
        height: 315px;
        flex-shrink: 0;
        display: flex;
        justify-content: center;
        align-items: center;
        background: radial-gradient(circle at center, #18181b 0%, #09090b 100%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 6px;
        box-shadow: inset 0 0 20px rgba(0,0,0,0.5);
    }}
    .stats-panel {{ flex: 1; min-width: 200px; display: flex; flex-direction: column; gap: 8px; }}
    .stat-row {{ display: flex; flex-direction: column; gap: 3px; }}
    .stat-meta {{ display: flex; justify-content: space-between; font-size: 0.82rem; font-weight: 700; font-variant-numeric: tabular-nums; }}
    .progress-bg {{ background: #18181b; border-radius: 6px; height: 7px; overflow: hidden; border: 1px solid rgba(255,255,255,0.06); }}
    .progress-bar {{ height: 100%; border-radius: 6px; transition-property: width; transition-duration: 600ms; transition-timing-function: ease-out; }}
    .summary-footer {{
        background: #09090b;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 7px 12px;
        font-size: 0.74rem;
        color: #a1a1aa;
        display: flex;
        justify-content: space-between;
        margin-top: 4px;
        font-variant-numeric: tabular-nums;
    }}
    .hitbox-part {{ transition-property: opacity, filter; transition-duration: 200ms; transition-timing-function: ease-out; }}
    .hitbox-part:hover {{ opacity: 1 !important; filter: brightness(1.25) drop-shadow(0 0 6px rgba(255,255,255,0.4)); }}
</style>
</head>
<body>
<div class='card'>
    <div class='header'>
        <div class='title-box'>
            <h3>🎯 {safe_title}</h3>
            <div class='subtitle'>Silhueta anatômica de impacto estilo oficial Gamers Club</div>
        </div>
        {badge_html}
    </div>
    <div class='body-content'>
        <div class='silhouette-wrapper'>
            <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 280 400' width='100%' height='305' style='filter:drop-shadow(0 4px 10px rgba(0,0,0,0.6)); font-family:sans-serif;'>
                <defs>
                    <linearGradient id='gradHead' x1='0%' y1='0%' x2='100%' y2='100%'><stop offset='0%' stop-color='#fbbf24' /><stop offset='100%' stop-color='#d97706' /></linearGradient>
                    <linearGradient id='gradChest' x1='0%' y1='0%' x2='100%' y2='100%'><stop offset='0%' stop-color='#38bdf8' /><stop offset='100%' stop-color='#0284c7' /></linearGradient>
                    <linearGradient id='gradStomach' x1='0%' y1='0%' x2='100%' y2='100%'><stop offset='0%' stop-color='#34d399' /><stop offset='100%' stop-color='#059669' /></linearGradient>
                    <linearGradient id='gradArms' x1='0%' y1='0%' x2='100%' y2='100%'><stop offset='0%' stop-color='#c084fc' /><stop offset='100%' stop-color='#7e22ce' /></linearGradient>
                    <linearGradient id='gradLegs' x1='0%' y1='0%' x2='100%' y2='100%'><stop offset='0%' stop-color='#f87171' /><stop offset='100%' stop-color='#dc2626' /></linearGradient>
                </defs>
                <g fill='#0b0f19' stroke='#1e293b' stroke-width='2.5' opacity='0.7'>
                    <ellipse cx='140' cy='46' rx='25' ry='28' />
                    <path d='M 124 74 L 88 84 C 82 92, 82 120, 94 158 L 186 158 C 198 120, 198 92, 192 84 L 156 74 Z' />
                    <path d='M 96 162 L 184 162 L 176 214 L 140 220 L 104 214 Z' />
                    <path d='M 86 86 C 72 94, 56 122, 50 156 L 36 210 C 34 220, 48 226, 54 212 L 68 165 C 74 140, 80 120, 92 102 Z' />
                    <path d='M 194 86 C 208 94, 224 122, 230 156 L 244 210 C 246 220, 232 226, 226 212 L 212 165 C 206 140, 200 120, 188 102 Z' />
                    <path d='M 106 220 L 136 224 L 132 296 L 136 388 L 92 388 L 98 296 C 96 260, 98 238, 106 220 Z' />
                    <path d='M 174 220 C 182 238, 184 260, 182 296 L 188 388 L 144 388 L 148 296 L 144 224 Z' />
                </g>
                <g class='hitbox-part' cursor='pointer'>
                    <ellipse cx='140' cy='46' rx='23' ry='26' fill='url(#gradHead)' opacity='0.9' stroke='#fde68a' stroke-width='2' />
                    <rect x='112' y='36' width='56' height='20' rx='10' fill='#0f172a' stroke='#f59e0b' stroke-width='1.5' />
                    <text x='140' y='50' fill='#fbbf24' font-size='11' font-weight='900' text-anchor='middle'>{head_pct:.1f}%</text>
                </g>
                <g class='hitbox-part' cursor='pointer'>
                    <path d='M 124 76 L 90 85 C 84 94, 84 120, 96 156 L 184 156 C 196 120, 196 94, 190 85 L 156 76 Z' fill='url(#gradChest)' opacity='0.88' stroke='#7dd3fc' stroke-width='2' />
                    <rect x='108' y='105' width='64' height='22' rx='11' fill='#0f172a' stroke='#38bdf8' stroke-width='1.5' />
                    <text x='140' y='120' fill='#38bdf8' font-size='12' font-weight='900' text-anchor='middle'>{chest_pct:.1f}%</text>
                </g>
                <g class='hitbox-part' cursor='pointer'>
                    <path d='M 97 162 L 183 162 L 175 213 L 140 218 L 105 213 Z' fill='url(#gradStomach)' opacity='0.88' stroke='#6ee7b7' stroke-width='2' />
                    <rect x='110' y='178' width='60' height='20' rx='10' fill='#0f172a' stroke='#10b981' stroke-width='1.5' />
                    <text x='140' y='192' fill='#34d399' font-size='11' font-weight='900' text-anchor='middle'>{stomach_pct:.1f}%</text>
                </g>
                <g class='hitbox-part' cursor='pointer'>
                    <path d='M 86 88 C 73 95, 58 122, 52 155 L 38 208 C 36 218, 48 224, 54 210 L 67 165 C 73 140, 79 120, 91 103 Z' fill='url(#gradArms)' opacity='0.85' stroke='#d8b4fe' stroke-width='2' />
                    <path d='M 194 88 C 207 95, 222 122, 228 155 L 242 208 C 244 218, 232 224, 226 210 L 213 165 C 207 140, 201 120, 189 103 Z' fill='url(#gradArms)' opacity='0.85' stroke='#d8b4fe' stroke-width='2' />
                    <rect x='14' y='140' width='48' height='18' rx='9' fill='#0f172a' stroke='#a855f7' stroke-width='1.2' />
                    <text x='38' y='153' fill='#c084fc' font-size='10' font-weight='800' text-anchor='middle'>{arms_pct:.1f}%</text>
                    <rect x='218' y='140' width='48' height='18' rx='9' fill='#0f172a' stroke='#a855f7' stroke-width='1.2' />
                    <text x='242' y='153' fill='#c084fc' font-size='10' font-weight='800' text-anchor='middle'>{arms_pct:.1f}%</text>
                </g>
                <g class='hitbox-part' cursor='pointer'>
                    <path d='M 107 222 L 135 225 L 131 296 L 135 385 L 94 385 L 100 296 C 98 260, 100 238, 107 222 Z' fill='url(#gradLegs)' opacity='0.85' stroke='#fca5a5' stroke-width='2' />
                    <path d='M 173 222 C 180 238, 182 260, 180 296 L 186 385 L 145 385 L 149 296 L 145 225 Z' fill='url(#gradLegs)' opacity='0.85' stroke='#fca5a5' stroke-width='2' />
                    <rect x='110' y='285' width='60' height='20' rx='10' fill='#0f172a' stroke='#ef4444' stroke-width='1.5' />
                    <text x='140' y='299' fill='#f87171' font-size='11' font-weight='900' text-anchor='middle'>{legs_pct:.1f}%</text>
                </g>
            </svg>
        </div>
        <div class='stats-panel'>
            <div class='stat-row'>
                <div class='stat-meta'><span style='color:#fbbf24;'>🎯 Cabeça (Head)</span><span>{head_pct:.1f}%</span></div>
                <div class='progress-bg'><div class='progress-bar' style='background:linear-gradient(90deg,#f59e0b,#fbbf24);width:{min(100.0, head_pct)}%;'></div></div>
            </div>
            <div class='stat-row'>
                <div class='stat-meta'><span style='color:#38bdf8;'>🛡️ Peito / Tórax</span><span>{chest_pct:.1f}%</span></div>
                <div class='progress-bg'><div class='progress-bar' style='background:linear-gradient(90deg,#0284c7,#38bdf8);width:{min(100.0, chest_pct)}%;'></div></div>
            </div>
            <div class='stat-row'>
                <div class='stat-meta'><span style='color:#10b981;'>⚡ Estômago / Abdômen</span><span>{stomach_pct:.1f}%</span></div>
                <div class='progress-bg'><div class='progress-bar' style='background:linear-gradient(90deg,#059669,#10b981);width:{min(100.0, stomach_pct)}%;'></div></div>
            </div>
            <div class='stat-row'>
                <div class='stat-meta'><span style='color:#a855f7;'>💪 Braços / Mãos</span><span>{arms_pct:.1f}%</span></div>
                <div class='progress-bg'><div class='progress-bar' style='background:linear-gradient(90deg,#7e22ce,#a855f7);width:{min(100.0, arms_pct)}%;'></div></div>
            </div>
            <div class='stat-row'>
                <div class='stat-meta'><span style='color:#ef4444;'>🦵 Pernas / Pés</span><span>{legs_pct:.1f}%</span></div>
                <div class='progress-bg'><div class='progress-bar' style='background:linear-gradient(90deg,#dc2626,#ef4444);width:{min(100.0, legs_pct)}%;'></div></div>
            </div>
            <div class='summary-footer'>
                <span>Foco Superior: <b style='color:#38bdf8;'>{head_pct + chest_pct:.1f}%</b></span>
                <span>Tiros Baixos: <b style='color:#10b981;'>{stomach_pct + legs_pct:.1f}%</b></span>
            </div>
        </div>
    </div>
</div>
</body>
</html>"""
