"""Tab 7: Match Feed (GC/Leetify Visual Cards) & Official GC Scoreboard Inspector."""

from html import escape
import math
import time
from typing import Any, Optional
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analytics.gc_glossary import (
    ARCHETYPE_TIERS,
    MATCH_ARCHETYPES,
    MATCH_INSIGHTS,
    METRIC_GLOSSARY,
    PLAYER_ARCHETYPES,
)
from analytics.metrics import compute_recent_form
from dashboard.data_cache import (
    CORE_PLAYERS,
    PLAYER_NAME_TO_ID,
    get_gc_match_insights,
    get_gc_match_scoreboard,
    get_matches_by_month,
)
from dashboard.tab_gc_advanced import format_gc_archetype
from ui_theme import style_plotly_figure


MATCH_ARCHETYPE_LABELS = {k: v["label"] for k, v in MATCH_ARCHETYPES.items()}


def format_gc_insight(insight: dict, nick_by_pid: dict) -> tuple[str, str]:
    """Translate a GC match insight object into a PT-BR (title, description) pair."""
    if not isinstance(insight, dict):
        return ("Insight", "")
    key = str(insight.get("key", "") or "")
    params = insight.get("params") or {}
    meta = MATCH_INSIGHTS.get(key) or {}
    title = meta.get("label") or (key.replace("_", " ").title() or "Insight")

    def _nick(pid_val: Any) -> str:
        s = str(pid_val or "")
        return nick_by_pid.get(s, f"Jogador {s}" if s else "?")

    if key == "biggest_rivalry":
        p1, p2 = _nick(params.get("p1")), _nick(params.get("p2"))
        return (title, f"{p1} ({params.get('k1', 0)}) vs ({params.get('k2', 0)}) {p2}")
    if key == "against_all_odds":
        chance = float(params.get("chance", 0) or 0) * 100
        return (title, f"Round {params.get('round', '?')}: Time {params.get('winner', '?')} venceu com {chance:.1f}% de chance")
    if key == "match_points_saved":
        return (title, f"Round {params.get('round', '?')}: Time {params.get('team', '?')} salvou {params.get('saved', 0)} match point(s)")
    if key == "cheapest_round":
        return (title, f"Round {params.get('round', '?')}: Time {params.get('winner', '?')} venceu (${params.get('equipmentWinner', 0)} vs ${params.get('equipmentLoser', 0)})")
    if key == "star_duel":
        p_a, p_b = _nick(params.get("pA")), _nick(params.get("pB"))
        return (title, f"{p_a} ({params.get('kAB', 0)}) vs ({params.get('kBA', 0)}) {p_b}")
    if key == "match_clutch":
        return (title, f"{_nick(params.get('player'))} venceu 1v{params.get('vs', '?')} no round {params.get('round', '?')}")
    if key == "last_second_defuse":
        return (title, f"{_nick(params.get('player'))} defusou no Round {params.get('round', '?')} com {float(params.get('left', 0) or 0):.1f}s restantes")
    if key == "play_of_the_match":
        return (title, f"{_nick(params.get('player'))}: {params.get('play', '?')} no Round {params.get('round', '?')}")
    if key == "turning_point":
        before = float(params.get("before", 0) or 0) * 100
        after = float(params.get("after", 0) or 0) * 100
        return (title, f"{_nick(params.get('player'))} no Round {params.get('round', '?')}: {before:.0f}% → {after:.0f}%")
    if key == "quick_multikill":
        return (title, f"{_nick(params.get('player'))} fez {params.get('kills', '?')}K em {float(params.get('seconds', 0) or 0):.1f}s (Round {params.get('round', '?')})")
    if key == "collateral":
        return (title, f"{_nick(params.get('player'))} matou {params.get('kills', 2)} em 1 tiro de {params.get('weapon', '')} (Round {params.get('round', '?')})")
    if key == "impossible_round":
        return (title, f"Round {params.get('round', '?')}: Time {params.get('winner', '?')} virou {params.get('alive', '?')}v{params.get('aliveOpponent', '?')}")
    if key == "opening_battle":
        conv = float(params.get("conversion", 0) or 0) * 100
        return (title, f"Time {params.get('team', '?')}: {params.get('openings', 0)}/{params.get('total', 0)} aberturas ({conv:.0f}% conv.)")
    if key == "decisive_round":
        return (title, f"{_nick(params.get('player'))} no Round {params.get('round', '?')} (swing {float(params.get('swing', 0) or 0):+.2f})")
    if key == "quick_draw":
        return (title, f"{_nick(params.get('player'))} fez first kill em {float(params.get('seconds', 0) or 0):.1f}s (Round {params.get('round', '?')})")
    return (title, meta.get("desc", ""))
from ui_components import (
    render_form_strip,
    render_match_history_cards,
    render_section_header,
)


def _platform_badge(plat: str, mtype: str) -> str:
    if plat == "GC":
        return "🏅 GC"
    return "🎯 Premier" if mtype == "premier" else "🎯 Steam MM"


def _is_valid_num(value: Any) -> bool:
    if value is None:
        return False
    try:
        num = float(value)
        return not (math.isnan(num) or math.isinf(num))
    except (TypeError, ValueError):
        return False


def format_rating_diff(value: Any) -> str:
    if not _is_valid_num(value):
        return "-"
    num = int(round(float(value)))
    if num > 0:
        return f"+{num}"
    return str(num) if num != 0 else "-"


def format_optional_int(value: Any, suffix: str = "") -> str:
    if not _is_valid_num(value):
        return "-"
    num = float(value)
    if num <= 0:
        return "-"
    return f"{int(num)}{suffix}"


def format_optional_pct(value: Any) -> str:
    if not _is_valid_num(value):
        return "-"
    num = float(value)
    if num <= 0:
        return "-"
    return f"{num:.1f}%"


def format_signed_pct(value: Any) -> str:
    if not _is_valid_num(value):
        return "-"
    num = float(value)
    if num == 0:
        return "-"
    prefix = "+" if num > 0 else ""
    return f"{prefix}{num:.2f}%"


def format_swing_pct(value: Any) -> str:
    """Format a decimal Round Swing fraction (e.g. 0.056 -> '+5.6%')."""
    if not _is_valid_num(value):
        return "-"
    pct = float(value) * 100.0
    if abs(pct) < 0.05:
        return "0.0%"
    prefix = "+" if pct > 0 else ""
    return f"{prefix}{pct:.1f}%"


def filter_squad_scoreboard(df: pd.DataFrame) -> pd.DataFrame:
    """Filter a GC match scoreboard DataFrame to ONLY known squad players."""
    if df is None or df.empty:
        return df
    mask = pd.Series(False, index=df.index)
    if "is_core_squad" in df.columns:
        mask = mask | (df["is_core_squad"].fillna(0).astype(int) == 1)
    if "nick" in df.columns:
        mask = mask | df["nick"].isin(CORE_PLAYERS)
    return df[mask].copy()


def render_tab_matches(
    month_filter: Optional[str],
    platform_filter: str,
    period_label: str,
) -> None:
    """Render the recent matches visual feed, table, and GC scoreboard inspector."""
    st.markdown(
        render_section_header(
            title=f"Histórico de Partidas ({period_label})",
            subtitle="Feed visual de resultados recentes, tabela completa e inspetor oficial de scoreboard da GC.",
            badge="Match History",
        ),
        unsafe_allow_html=True,
    )

    col_p_match, _ = st.columns([1, 2])
    with col_p_match:
        selected_p_match = st.selectbox(
            "Filtrar Partidas por Jogador:",
            options=["Todos do Squad"] + CORE_PLAYERS,
            index=0,
            key="matches_player_select",
        )
    target_match_pid = PLAYER_NAME_TO_ID.get(selected_p_match) if selected_p_match != "Todos do Squad" else None

    try:
        matches_df = get_matches_by_month(month_filter, target_match_pid, platform=platform_filter)
    except TypeError:
        matches_df = get_matches_by_month(month_filter, target_match_pid)

    if matches_df.empty:
        st.info("Nenhuma partida listada para este período/filtro.")
        return

    if target_match_pid is None:
        grouped_records = []
        feed_records = []
        for mid, grp in matches_df.groupby("match_id", sort=False):
            first = grp.iloc[0]
            nicks_in_match = ", ".join(grp["player_nick"].dropna().unique().tolist())
            plat = first.get("platform", "GC")
            mtype = first.get("match_type", "lobby")
            plat_badge = _platform_badge(plat, mtype)
            clean_id = str(mid).replace("steam_", "")[:10] + "..." if str(mid).startswith("steam_") else str(mid)
            score_str = f"{first['score_a']} x {first['score_b']}"
            grouped_records.append({
                "match_id": clean_id,
                "plataforma": plat_badge,
                "jogadores": nicks_in_match,
                "resultado": "🏆 Vitória" if first["win"] == 1 else "❌ Derrota",
                "map": first["map"],
                "placar": score_str,
                "win": first["win"],
            })
            if len(feed_records) < 10:
                feed_records.append({
                    "win": first["win"],
                    "map": first["map"],
                    "score": score_str,
                    "platform": plat_badge,
                    "detail": nicks_in_match,
                })

        m_display = pd.DataFrame(grouped_records)
        form = compute_recent_form(m_display["win"].tolist(), limit=10)
        st.markdown(render_form_strip(form, title="Sequência Recente (Squad)"), unsafe_allow_html=True)
        st.markdown(render_match_history_cards(feed_records, limit=10), unsafe_allow_html=True)

        total_time_matches = len(m_display)
        limit_display = min(100, total_time_matches)
        with st.expander(f"📋 Ver Tabela Completa ({limit_display} de {total_time_matches} partidas)"):
            cols = ["match_id", "plataforma", "resultado", "map", "placar", "jogadores"]
            renamed = {
                "match_id": "ID Partida",
                "plataforma": "Plataforma",
                "resultado": "Resultado",
                "map": "Mapa",
                "placar": "Placar",
                "jogadores": "Jogadores Presentes",
            }
            st.dataframe(m_display.head(limit_display)[cols].rename(columns=renamed), use_container_width=True)
    else:
        form = compute_recent_form(matches_df["win"].tolist(), limit=10)
        st.markdown(render_form_strip(form, title=f"Sequência Recente ({selected_p_match})"), unsafe_allow_html=True)

        feed_records = []
        for _, r in matches_df.head(10).iterrows():
            plat_badge = _platform_badge(r.get("platform", "GC"), r.get("match_type", "lobby"))
            k_val = int(r.get("kills", 0) or 0)
            d_val = int(r.get("deaths", 0) or 0)
            adr_val = float(r.get("adr", 0) or 0)
            detail_str = f"{k_val}/{d_val} • ADR {adr_val:.1f}" if k_val > 0 or adr_val > 0 else f"Rating {r.get('rating_player', '-')}"
            feed_records.append({
                "win": r["win"],
                "map": r["map"],
                "score": f"{r['score_a']} x {r['score_b']}",
                "platform": plat_badge,
                "detail": detail_str,
            })
        st.markdown(render_match_history_cards(feed_records, limit=10), unsafe_allow_html=True)

        m_display = matches_df.copy()
        m_display["plataforma"] = m_display.apply(
            lambda r: _platform_badge(r.get("platform", "GC"), r.get("match_type", "lobby")), axis=1
        )
        m_display["clean_id"] = m_display["match_id"].apply(
            lambda x: str(x).replace("steam_", "")[:10] + "..." if str(x).startswith("steam_") else str(x)
        )
        m_display["resultado"] = m_display["win"].apply(lambda w: "🏆 Vitória" if w == 1 else "❌ Derrota")
        m_display["placar"] = m_display.apply(lambda r: f"{r['score_a']} x {r['score_b']}", axis=1)
        m_display["diff"] = m_display["rating_diff"].apply(format_rating_diff)

        has_steam_stats = m_display["kills"].fillna(0).sum() > 0
        has_telemetry = "reaction_time" in m_display.columns and m_display["reaction_time"].fillna(0).sum() > 0
        if has_telemetry:
            m_display["rt_fmt"] = m_display["reaction_time"].apply(lambda v: format_optional_int(v, " ms"))
            m_display["cs_fmt"] = m_display["counter_strafe_pct"].apply(format_optional_pct)
            m_display["lr_fmt"] = m_display["leetify_rating"].apply(format_signed_pct)
            cols = ["clean_id", "plataforma", "resultado", "map", "placar", "kills", "deaths", "adr", "lr_fmt", "rt_fmt", "cs_fmt"]
            renamed = {
                "clean_id": "ID Partida", "plataforma": "Plataforma", "resultado": "Resultado", "map": "Mapa",
                "placar": "Placar", "kills": "Kills", "deaths": "Deaths", "adr": "ADR",
                "lr_fmt": "Leetify Rating", "rt_fmt": "Reação", "cs_fmt": "Counter-Strafe",
            }
        elif has_steam_stats:
            cols = ["clean_id", "plataforma", "resultado", "map", "placar", "kills", "deaths", "adr", "diff"]
            renamed = {
                "clean_id": "ID Partida", "plataforma": "Plataforma", "resultado": "Resultado", "map": "Mapa",
                "placar": "Placar", "kills": "Kills", "deaths": "Deaths", "adr": "ADR", "diff": "Pontos (RP)",
            }
        else:
            cols = ["clean_id", "plataforma", "resultado", "map", "placar", "team_name_a", "team_name_b", "rating_player", "diff"]
            renamed = {
                "clean_id": "ID Partida", "plataforma": "Plataforma", "resultado": "Resultado", "map": "Mapa",
                "placar": "Placar", "team_name_a": "Time A", "team_name_b": "Time B",
                "rating_player": "Rating Final", "diff": "Pontos (RP)",
            }

        with st.expander(f"📋 Ver Tabela Completa ({len(matches_df)} partidas de {selected_p_match})"):
            st.dataframe(m_display[cols].rename(columns=renamed), use_container_width=True)

    # Inspetor de Partida: Scoreboard Oficial Gamers Club
    st.markdown("---")
    st.subheader("🔍 Detalhes da Partida (Interface Oficial da Gamers Club)")
    st.caption("Selecione uma partida para ver o scoreboard completo: Geral, Entries, Trades, Clutch, Utilitárias e Mira.")

    all_match_ids = matches_df["match_id"].dropna().unique().tolist()
    if not all_match_ids:
        return

    def format_match_label(mid):
        rows_m = matches_df[matches_df["match_id"] == mid]
        if rows_m.empty:
            return str(mid)
        r0 = rows_m.iloc[0]
        res_str = "🏆 Vitória" if r0.get("win") == 1 else "❌ Derrota"
        score_str = f"{r0.get('score_a', 0)} x {r0.get('score_b', 0)}"
        map_str = r0.get("map", "")
        plat_str = "🏅 GC" if r0.get("platform") == "GC" else "🎯 Steam"
        return f"{plat_str} • {map_str} ({score_str}) • {res_str} • ID: {mid}"

    c_sel_m, c_act_m = st.columns([3, 1])
    with c_sel_m:
        chosen_mid = st.selectbox(
            "Selecione uma partida para inspecionar:",
            options=all_match_ids[:30],
            format_func=format_match_label,
            key="gc_match_selector",
        )

    if not chosen_mid:
        return

    sb_data = get_gc_match_scoreboard(str(chosen_mid))
    try:
        match_insights = get_gc_match_insights(str(chosen_mid))
    except Exception:
        match_insights = None
    with c_act_m:
        st.write("")
        st.write("")
        if st.button("🔄 Atualizar Stats Desta Partida", use_container_width=True, key=f"btn_rf_{chosen_mid}"):
            with st.spinner("Buscando na Gamers Club..."):
                from collector import GamersClubCollector, load_config
                c_coll = GamersClubCollector(load_config())
                if c_coll.fetch_and_save_gc_match_stats(str(chosen_mid)):
                    st.cache_data.clear()
                    st.success("✅ Partida atualizada!")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.warning("Estatísticas detalhadas indisponíveis para esta partida.")

    if sb_data.empty:
        st.info(f"ℹ️ As novas abas detalhadas da GC ainda não foram sincronizadas para a partida #{chosen_mid}. Clique no botão acima para sincronizar!")
        return

    # Mantém mapa de nicks completo para os insights (ex.: Maior Rivalidade com o adversário)
    nick_by_pid = {str(r["player_id"]): str(r["nick"]) for _, r in sb_data.iterrows()}
    squad_sb = filter_squad_scoreboard(sb_data)

    if squad_sb.empty:
        st.info("Nenhum jogador conhecido do squad foi encontrado no scoreboard detalhado desta partida.")
        return

    m_info_rows = matches_df[matches_df["match_id"] == chosen_mid]
    m_first = m_info_rows.iloc[0] if not m_info_rows.empty else None
    m_map = escape(str(m_first.get("map", ""))) if m_first is not None else ""
    s_a = m_first.get("score_a", 0) if m_first is not None else 0
    s_b = m_first.get("score_b", 0) if m_first is not None else 0
    t_a_name = str(m_first.get("team_name_a", "Time A")) if m_first is not None else "Time A"
    t_b_name = str(m_first.get("team_name_b", "Time B")) if m_first is not None else "Time B"

    match_arch_badge = ""
    if match_insights and match_insights.get("match_archetype_key"):
        ak = match_insights["match_archetype_key"]
        label = MATCH_ARCHETYPE_LABELS.get(ak, ak.replace("_", " ").title())
        match_arch_badge = f" &nbsp;•&nbsp; <span style='color:#10b981; font-size:0.9rem;'>{escape(label)}</span>"
    pistol_badge = ""
    if match_insights and (match_insights.get("pistol_wins_a") or match_insights.get("pistol_wins_b")):
        pistol_badge = (
            f" &nbsp;•&nbsp; <span style='color:#a1a1aa; font-size:0.85rem;'>"
            f"Pistols: {int(match_insights.get('pistol_wins_a', 0))} x {int(match_insights.get('pistol_wins_b', 0))}</span>"
        )
    prob_badge = ""
    if match_insights and float(match_insights.get("prob_win_a") or 0) > 0:
        prob_badge = (
            f" &nbsp;•&nbsp; <span style='color:#38bdf8; font-size:0.85rem;'>"
            f"{float(match_insights['prob_win_a']):.1f}% de vitória</span>"
        )
    banned_badge = ""
    if m_first is not None and int(m_first.get("has_banned_player") or 0) == 1:
        banned_badge = " &nbsp;•&nbsp; <span style='color:#f87171; font-weight:700; font-size:0.85rem;'>🚫 Cheater Banido</span>"

    st.markdown(f"""
    <div style='background:linear-gradient(90deg, #18181b 0%, #111114 100%); border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:12px 18px; margin-bottom:12px; font-variant-numeric:tabular-nums;'>
        <span style='font-size:1.25rem; font-weight:800; color:#fafafa;'>{m_map}</span> &nbsp;•&nbsp;
        <span style='font-size:1.35rem; font-weight:800; color:#f97316;'>{s_a}</span> <span style='color:#a1a1aa;'>x</span> <span style='font-size:1.35rem; font-weight:800; color:#38bdf8;'>{s_b}</span> &nbsp;•&nbsp;
        <span style='color:#a1a1aa;'>{escape(t_a_name)} vs {escape(t_b_name)}</span>{match_arch_badge}{pistol_badge}{prob_badge}{banned_badge}
    </div>
    """, unsafe_allow_html=True)

    (
        m_tab_overview,
        m_tab_geral,
        m_tab_opening,
        m_tab_trading,
        m_tab_closing,
        m_tab_lurking,
        m_tab_utility,
        m_tab_fragging,
    ) = st.tabs([
        "📈 OVERVIEW",
        "📊 GERAL",
        "🚪 OPENING",
        "🔄 TRADING",
        "🏆 CLOSING",
        "🥷 LURKING",
        "💣 UTILITY",
        "🎯 FRAGGING & SNIPING",
    ])

    def prep_p(df_in: pd.DataFrame) -> pd.DataFrame:
        p_df = df_in.copy()
        p_df["Jogador"] = p_df["nick"]
        p_df["Nível"] = p_df["level"].apply(lambda l: f"Lv {int(l)}" if pd.notnull(l) and float(l) > 0 else "-")
        return p_df

    with m_tab_overview:
        if match_insights and match_insights.get("demo_url", "").startswith("https://"):
            st.link_button("⬇ Baixar Demo da Partida", match_insights["demo_url"])
        if match_insights and match_insights.get("insights"):
            ins_list = match_insights["insights"][:3]
            ins_cols = st.columns(len(ins_list))
            for col, ins_obj in zip(ins_cols, ins_list):
                i_title, i_desc = format_gc_insight(ins_obj, nick_by_pid)
                with col:
                    st.markdown(
                        f"<div style='background:#18181b; border:1px solid rgba(255,255,255,0.08); border-radius:10px; padding:10px 12px; margin-bottom:10px;'>"
                        f"<div style='font-size:0.78rem; color:#f97316; font-weight:700;'>{escape(i_title)}</div>"
                        f"<div style='font-size:0.86rem; color:#e4e4e7; margin-top:2px;'>{escape(i_desc)}</div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
        rounds = match_insights.get("rounds", []) if match_insights else []
        if rounds:
            rd_nums = [r.get("r", i + 1) for i, r in enumerate(rounds)]
            rd_wp = [float(r.get("wpStart", 0.5)) * 100.0 for r in rounds]
            rd_colors = ["#10b981" if r.get("w") == "A" else "#ef4444" for r in rounds]
            fig_wp = go.Figure()
            fig_wp.add_trace(go.Scatter(
                x=rd_nums, y=rd_wp, mode="lines+markers",
                line=dict(color="#38bdf8", width=2.5),
                marker=dict(color=rd_colors, size=8),
                hovertemplate="Round %{x}<br>Prob. Vitória A: %{y:.1f}%<extra></extra>",
                name="Prob. Vitória A",
            ))
            fig_wp.add_hline(y=50, line_dash="dash", line_color="rgba(255,255,255,0.25)")
            style_plotly_figure(fig_wp, height=280, margin=dict(l=20, r=20, t=30, b=25), yaxis=dict(range=[0, 100], title="Prob. (%)"), xaxis=dict(title="Round"))
            st.plotly_chart(fig_wp, use_container_width=True)
        else:
            st.info("Rode `python enrich_gc_stats.py --refresh-incomplete` para carregar o gráfico round-a-round.")

    with m_tab_geral:
        g_df = prep_p(squad_sb).sort_values(by=["gc_rating", "kills", "adr"], ascending=[False, False, False])
        g_df["GC RATING"] = g_df["gc_rating"].apply(lambda v: f"{float(v or 0):.2f}")
        g_df["SWING"] = g_df["round_swing"].apply(format_swing_pct)
        g_df["DIFF"] = g_df.apply(lambda r: f"+{int(r['kills'] - r['deaths'])}" if (r["kills"] - r["deaths"]) > 0 else str(int(r["kills"] - r["deaths"])), axis=1)
        g_df["KAST"] = g_df["kast"].apply(lambda v: f"{float(v or 0):.0f}%")
        cols_g = ["Jogador", "Nível", "GC RATING", "SWING", "kills", "assists", "deaths", "DIFF", "adr", "kdr", "KAST"]
        rename_g = {"kills": "K", "assists": "A", "deaths": "D", "adr": "ADR", "kdr": "KDR"}
        if "rating_points" in g_df.columns:
            g_df["RP"] = g_df["rating_points"].apply(lambda v: f"{int(v)}" if _is_valid_num(v) and int(v) != 0 else "-")
            cols_g.append("RP")
        if "archetype_key" in g_df.columns:
            g_df["ARQUÉTIPO"] = g_df["archetype_key"].apply(format_gc_archetype)
            cols_g.append("ARQUÉTIPO")
        st.dataframe(g_df[cols_g].rename(columns=rename_g).reset_index(drop=True), use_container_width=True)

    with m_tab_opening:
        en_df = prep_p(squad_sb).sort_values(by=["entry_won", "entry_duels", "entry_success_rate"], ascending=[False, False, False])
        en_df["DUELOS"] = en_df["entry_duels"]
        en_df["VENCIDOS"] = en_df["entry_won"]
        en_df["PERDIDOS"] = en_df["entry_lost"]
        en_df["SUCESSO"] = en_df["entry_success_rate"].apply(lambda v: f"{float(v or 0):.0f}%")
        en_df["ABERTURAS/R"] = en_df["entry_per_round"].apply(lambda v: f"{float(v or 0):.2f}")
        en_cols = ["Jogador", "Nível", "DUELOS", "VENCIDOS", "PERDIDOS", "SUCESSO", "ABERTURAS/R"]
        if "profile_opening" in en_df.columns:
            en_df["NOTA OPENING"] = en_df["profile_opening"].apply(lambda v: f"{float(v or 0):.2f}")
            en_cols.append("NOTA OPENING")
        st.dataframe(en_df[en_cols].reset_index(drop=True), use_container_width=True)

    with m_tab_trading:
        tr_df = prep_p(squad_sb).sort_values(by=["trades_made", "traded_deaths", "trade_rate"], ascending=[False, False, False])
        tr_df["TRADES FEITOS"] = tr_df["trades_made"]
        tr_df["MORTES TROCADAS"] = tr_df["traded_deaths"]
        tr_df["TAXA DE TROCA"] = tr_df["trade_rate"].apply(lambda v: f"{float(v or 0):.0f}%")
        tr_df["TEMPO MÉDIO"] = tr_df["trade_avg_time"].apply(lambda v: f"{float(v or 0):.1f}s")
        tr_cols = ["Jogador", "Nível", "TRADES FEITOS", "MORTES TROCADAS", "TAXA DE TROCA", "TEMPO MÉDIO"]
        if "profile_trading" in tr_df.columns:
            tr_df["NOTA TRADING"] = tr_df["profile_trading"].apply(lambda v: f"{float(v or 0):.2f}")
            tr_cols.append("NOTA TRADING")
        st.dataframe(tr_df[tr_cols].reset_index(drop=True), use_container_width=True)

    with m_tab_closing:
        cl_df = prep_p(squad_sb).sort_values(by=["clutch_won", "clutch_situations", "clutch_rate"], ascending=[False, False, False])
        cl_df["SITUAÇÕES"] = cl_df["clutch_situations"]
        cl_df["VENCIDOS"] = cl_df["clutch_won"]
        cl_df["APROVEITAMENTO"] = cl_df["clutch_rate"].apply(lambda v: f"{float(v or 0):.0f}%")
        cl_df["1V1"] = cl_df.apply(lambda r: f"{int(r['clutch_1v1_won'])}/{int(r['clutch_1v1_total'])}", axis=1)
        cl_df["1VN"] = cl_df.apply(lambda r: f"{int(r['clutch_1vn_won'])}/{int(r['clutch_1vn_total'])}", axis=1)
        cl_df["MAIOR VIRADA"] = cl_df["clutch_biggest"].fillna("-")
        cl_cols = ["Jogador", "Nível", "SITUAÇÕES", "VENCIDOS", "APROVEITAMENTO", "1V1", "1VN", "MAIOR VIRADA"]
        if "profile_closing" in cl_df.columns:
            cl_df["NOTA CLOSING"] = cl_df["profile_closing"].apply(lambda v: f"{float(v or 0):.2f}")
            cl_cols.append("NOTA CLOSING")
        st.dataframe(cl_df[cl_cols].reset_index(drop=True), use_container_width=True)

    with m_tab_lurking:
        if "solo_isolated_t" in squad_sb.columns:
            sl_df = prep_p(squad_sb).sort_values(by=["solo_kills", "solo_isolated_t"], ascending=[False, False])
            sl_df["ISOLADO TR"] = sl_df["solo_isolated_t"].apply(lambda v: f"{float(v or 0):.1f}%")
            sl_df["ISOLADO CT"] = sl_df["solo_isolated_ct"].apply(lambda v: f"{float(v or 0):.1f}%")
            sl_df["SOLO KILLS"] = sl_df["solo_kills"]
            sl_df["SOLO KPR"] = sl_df["solo_kills_per_round"].apply(lambda v: f"{float(v or 0):.2f}")
            sl_cols = ["Jogador", "Nível", "ISOLADO TR", "ISOLADO CT", "SOLO KILLS", "SOLO KPR"]
            if "profile_solo" in sl_df.columns:
                sl_df["NOTA SOLO"] = sl_df["profile_solo"].apply(lambda v: f"{float(v or 0):.2f}")
                sl_cols.append("NOTA SOLO")
            st.dataframe(sl_df[sl_cols].reset_index(drop=True), use_container_width=True)
        else:
            st.info("Atualize esta partida para visualizar métricas Lurking / Solo.")

    with m_tab_utility:
        ut_df = prep_p(squad_sb).sort_values(by=["utility_damage", "flash_assists", "enemies_flashed"], ascending=[False, False, False])
        ut_df["DANO UTIL."] = ut_df["utility_damage"]
        ut_df["FLASH ASSIST"] = ut_df["flash_assists"]
        ut_df["INIM. CEGADOS"] = ut_df["enemies_flashed"]
        ut_cols = ["Jogador", "Nível", "DANO UTIL.", "FLASH ASSIST", "INIM. CEGADOS"]
        if "allies_flashed" in ut_df.columns:
            ut_df["ALIAD. CEGADOS"] = ut_df["allies_flashed"]
            ut_cols.append("ALIAD. CEGADOS")
        ut_df["GRANADAS"] = ut_df["grenades_thrown"]
        ut_df["DANO/GRAN."] = ut_df["damage_per_grenade"].apply(lambda v: f"{float(v or 0):.1f}")
        ut_cols.extend(["GRANADAS", "DANO/GRAN."])
        if "profile_utility" in ut_df.columns:
            ut_df["NOTA UTILITY"] = ut_df["profile_utility"].apply(lambda v: f"{float(v or 0):.2f}")
            ut_cols.append("NOTA UTILITY")
        st.dataframe(ut_df[ut_cols].reset_index(drop=True), use_container_width=True)

    with m_tab_fragging:
        ai_df = prep_p(squad_sb).sort_values(by=["aim_accuracy", "aim_head_acc", "aim_hs_rate"], ascending=[False, False, False])
        ai_df["PRECISÃO"] = ai_df["aim_accuracy"].apply(lambda v: f"{float(v or 0):.0f}%")
        ai_df["HS%"] = ai_df["aim_hs_rate"].apply(lambda v: f"{float(v or 0):.0f}%")
        ai_df["HEAD ACC."] = ai_df["aim_head_acc"].apply(lambda v: f"{float(v or 0):.0f}%")
        ai_df["KPR"] = ai_df["aim_kpr"].apply(lambda v: f"{float(v or 0):.2f}")
        ai_df["ARMA"] = ai_df["main_weapon"].fillna("-")
        ai_cols = ["Jogador", "Nível", "PRECISÃO", "HS%", "HEAD ACC.", "KPR", "ARMA"]
        if all(c in ai_df.columns for c in ("multi_2k", "multi_3k", "multi_4k", "multi_5k")):
            ai_df["2K/3K/4K/5K"] = ai_df.apply(
                lambda r: f"{int(r['multi_2k'] or 0)}/{int(r['multi_3k'] or 0)}/{int(r['multi_4k'] or 0)}/{int(r['multi_5k'] or 0)}",
                axis=1,
            )
            ai_cols.append("2K/3K/4K/5K")
        if "profile_fragging" in ai_df.columns:
            ai_df["FRAGGING"] = ai_df["profile_fragging"].apply(lambda v: f"{float(v or 0):.2f}")
            ai_cols.append("FRAGGING")
        if "profile_sniping" in ai_df.columns:
            ai_df["SNIPING"] = ai_df["profile_sniping"].apply(lambda v: f"{float(v or 0):.2f}")
            ai_cols.append("SNIPING")
        st.dataframe(ai_df[ai_cols].reset_index(drop=True), use_container_width=True)

    with st.expander("📖 O que significa cada Badge, Arquétipo & Sigla?"):
        legacy_skip = {"clutch_king", "support", "sniper", "lurker", "trader", "wall", "carry", "fragger", "flash_master"}
        for tier_key in ("mvp", "prestige", "solid", "fun"):
            tier_info = ARCHETYPE_TIERS[tier_key]
            items = [v for k, v in PLAYER_ARCHETYPES.items() if v["tier"] == tier_key and k not in legacy_skip]
            st.markdown(f"**{tier_info['label']}** — *{tier_info['desc']}*")
            st.markdown("\n".join([f"- **{it['label']}**: {it['desc']}" for it in items]))
        st.markdown("**Siglas do Scoreboard**")
        st.markdown("\n".join([f"- **{m['code']}**: {m['desc']}" for m in METRIC_GLOSSARY]))
