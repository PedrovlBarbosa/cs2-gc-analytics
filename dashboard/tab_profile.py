"""Tab 5: Flagship GC + Leetify Individual Player Profile."""

from typing import Optional
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from analytics.metrics import (
    calculate_hitbox_distribution,
    compute_performance_pillars,
    compute_recent_form,
)
from dashboard.data_cache import (
    CORE_PLAYERS,
    get_gc_advanced_squad_stats,
    get_leetify_profiles,
    get_map_stats_by_player,
    get_matches_by_month,
    get_player_history,
    get_telemetry_stats,
    lookup_player_row,
)
from dashboard.tab_gc_advanced import format_gc_archetype
from ui_components import (
    render_form_strip,
    render_hitbox_body_card,
    render_leetify_bars_card,
    render_metric_card,
    render_player_rating_card,
    render_section_header,
)
from ui_theme import style_plotly_figure


def render_tab_profile(
    squad_df: pd.DataFrame,
    month_filter: Optional[str],
    platform_filter: str,
    period_label: str,
) -> None:
    """Render the detailed individual player profile tab."""
    selected_player_nick = st.selectbox(
        "Selecione o Jogador para ver o Perfil Detalhado:",
        options=CORE_PLAYERS,
        index=0,
    )

    player_row = squad_df[squad_df["nick"] == selected_player_nick]
    if player_row.empty:
        st.info(f"Sem dados para {selected_player_nick} no período selecionado.")
        return

    p = player_row.iloc[0]
    pid = int(p["player_id"])

    try:
        gc_squad_adv = get_gc_advanced_squad_stats(month=month_filter)
    except Exception:
        gc_squad_adv = pd.DataFrame()
    try:
        p_tel_df = get_telemetry_stats(month=month_filter, platform=platform_filter)
    except Exception:
        p_tel_df = pd.DataFrame()

    gc_adv_row = lookup_player_row(gc_squad_adv, p["nick"])
    tel_row = lookup_player_row(p_tel_df, p["nick"])
    try:
        lp_df = get_leetify_profiles()
    except Exception:
        lp_df = pd.DataFrame()
    lp_row = lookup_player_row(lp_df, p["nick"])
    perf = compute_performance_pillars(p.to_dict(), gc_adv=gc_adv_row, telemetry=tel_row)
    official_arch = gc_adv_row.get("top_archetype_key", "")
    badge_text = format_gc_archetype(official_arch) if official_arch else perf["archetype"]

    st.markdown(
        render_section_header(
            title=f"Perfil Tático de {p['nick']}",
            subtitle=f"Visão unificada Gamers Club + Leetify • {period_label}",
            badge=badge_text,
        ),
        unsafe_allow_html=True,
    )

    # Flagship Rating Card + Recent Form Strip
    summary_pills = {
        "Partidas": f"{int(p['matches']):,}",
        "Win Rate": f"{p['win_rate']:.1f}%",
        "K/D": f"{p['kdr']:.2f}",
        "ADR": f"{p['adr']:.1f}",
        "HS %": f"{p['hs_percent']:.0f}%",
        "KAST": f"{p['kast_percent']:.0f}%",
    }
    st.markdown(
        render_player_rating_card(
            nick=p["nick"],
            overall_score=perf["overall_score"],
            overall_grade=perf["overall_grade"],
            archetype=perf["archetype"],
            stats_summary=summary_pills,
        ),
        unsafe_allow_html=True,
    )

    try:
        p_matches = get_matches_by_month(month_filter, pid, platform=platform_filter)
    except TypeError:
        p_matches = get_matches_by_month(month_filter, pid)
    if p_matches is not None and not p_matches.empty:
        p_form = compute_recent_form(p_matches["win"].tolist(), limit=10)
        st.markdown(render_form_strip(p_form, title=f"Forma Recente de {p['nick']} (Últimos 10)"), unsafe_allow_html=True)

    # 6-Pillar Breakdown + Hitbox Silhouette Side-by-Side
    col_pil, col_hit = st.columns([1.05, 0.95])
    with col_pil:
        st.markdown(
            render_leetify_bars_card(
                perf["pillars"],
                title=f"6 Pilares de Performance — {p['nick']}",
            ),
            unsafe_allow_html=True,
        )
    with col_hit:
        h_pct, c_pct, s_pct, a_pct, l_pct, tot_hits, is_real = calculate_hitbox_distribution(
            p.to_dict(), pnick=p["nick"], gc_advanced_df=gc_squad_adv
        )
        components.html(
            render_hitbox_body_card(
                h_pct, c_pct, s_pct, a_pct, l_pct,
                total_hits=tot_hits,
                is_real=is_real,
                title=f"Hitbox Oficial de {p['nick']}",
            ),
            height=415,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"#### 🎯 Volume Absoluto vs Médias por Partida de {p['nick']}")
    ip1, ip2, ip3, ip4, ip5 = st.columns(5)
    with ip1:
        st.markdown(
            render_metric_card("Abates / Jogo", f"{p['kills_per_match']:.1f}", f"Total: {int(p['kills']):,} kills", accent="orange"),
            unsafe_allow_html=True,
        )
    with ip2:
        st.markdown(
            render_metric_card("First Kills", f"{int(p['first_kills']):,}", f"Média: {p['first_kills_per_match']:.2f} / jogo", accent="violet"),
            unsafe_allow_html=True,
        )
    with ip3:
        st.markdown(
            render_metric_card("Multi Kills (2k+)", f"{int(p['multi_kills']):,}", f"Média: {p['multi_kills_per_match']:.2f} / jogo", accent="sky"),
            unsafe_allow_html=True,
        )
    with ip4:
        st.markdown(
            render_metric_card("Bombas Plantadas", f"{int(p['bomb_plants']):,}", f"Média: {p['plants_per_match']:.2f} / jogo", accent="orange", badge="TR"),
            unsafe_allow_html=True,
        )
    with ip5:
        st.markdown(
            render_metric_card("Bombas Defusadas", f"{int(p['bomb_defuses']):,}", f"Média: {p['defuses_per_match']:.2f} / jogo", accent="emerald", badge="CT"),
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader(f"📈 Evolução Mês a Mês de {p['nick']}")
    try:
        p_history = get_player_history(pid, platform=platform_filter)
    except TypeError:
        p_history = get_player_history(pid)
    if not p_history.empty:
        fig_timeline = go.Figure()
        fig_timeline.add_trace(go.Scatter(
            x=p_history["month"], y=p_history["kdr"],
            mode="lines+markers", name="KDR", line=dict(color="#f97316", width=3),
        ))
        fig_timeline.add_trace(go.Scatter(
            x=p_history["month"], y=p_history["adr"] / 100.0,
            mode="lines+markers", name="ADR (/100)", line=dict(color="#38bdf8", width=2, dash="dot"),
        ))
        fig_timeline.add_trace(go.Scatter(
            x=p_history["month"], y=p_history["win_rate"] / 100.0,
            mode="lines+markers", name="Win Rate (/100)", line=dict(color="#10b981", width=2),
        ))
        style_plotly_figure(
            fig_timeline,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=20, r=20, t=30, b=20),
        )
        st.plotly_chart(fig_timeline, use_container_width=True)
    else:
        st.info("Sem histórico mensal disponível.")

    p_tel = p_tel_df[p_tel_df["nick"] == p["nick"]] if not p_tel_df.empty else pd.DataFrame()
    if not p_tel.empty:
        pt = p_tel.iloc[0]
        st.markdown(f"#### 🎯 Telemetria Avançada & Mira de {p['nick']}")
        t_c1, t_c2, t_c3, t_c4, t_c5, t_c6 = st.columns(6)
        with t_c1:
            st.markdown(render_metric_card("Tempo Reação", f"{pt['avg_reaction_time']:.0f} ms", "Até causar dano", accent="sky"), unsafe_allow_html=True)
        with t_c2:
            st.markdown(render_metric_card("Preaim (Mira)", f"{pt['avg_preaim']:.1f}°", "Erro de abertura", accent="orange"), unsafe_allow_html=True)
        with t_c3:
            st.markdown(render_metric_card("Counter-Strafe", f"{pt['avg_counter_strafe']:.1f}%", "Tiros parado", accent="emerald"), unsafe_allow_html=True)
        with t_c4:
            st.markdown(render_metric_card("Trade Kills", f"{pt['avg_trade_kills']:.1f}%", "Vingou aliado", accent="violet"), unsafe_allow_html=True)
        with t_c5:
            prefix = "+" if pt["avg_leetify_rating"] > 0 else ""
            st.markdown(
                render_metric_card("Leetify Rating", f"{prefix}{pt['avg_leetify_rating']:.2f}%", f"CT: {pt['avg_ct_rating']:.2f}% | TR: {pt['avg_t_rating']:.2f}%", accent="orange"),
                unsafe_allow_html=True,
            )
        with t_c6:
            st.markdown(render_metric_card("Desperdício Util", f"${pt['avg_utility_waste']:.0f}", "Perdido na morte", accent="sky"), unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    if lp_row:
        st.markdown(f"#### 🏅 Patentes & Ratings Oficiais Leetify de {p['nick']}")
        lc1, lc2, lc3, lc4, lc5 = st.columns(5)
        with lc1:
            prem = int(lp_row.get("rank_premier", 0) or 0)
            st.markdown(render_metric_card("Premier CS2", f"{prem:,}" if prem > 0 else "-", "Valve Ranking", accent="sky"), unsafe_allow_html=True)
        with lc2:
            flvl = int(lp_row.get("rank_faceit", 0) or 0)
            felo = int(lp_row.get("rank_faceit_elo", 0) or 0)
            st.markdown(render_metric_card("FACEIT", f"Lv {flvl}" if flvl > 0 else "-", f"ELO: {felo}" if felo > 0 else "Sem ELO", accent="orange"), unsafe_allow_html=True)
        with lc3:
            st.markdown(render_metric_card("Leetify Aim", f"{float(lp_row.get('rating_aim', 0) or 0):.1f}", "Escala 0–100", accent="emerald"), unsafe_allow_html=True)
        with lc4:
            st.markdown(render_metric_card("Positioning", f"{float(lp_row.get('rating_positioning', 0) or 0):.1f}", "Escala 0–100", accent="violet"), unsafe_allow_html=True)
        with lc5:
            st.markdown(render_metric_card("Utility", f"{float(lp_row.get('rating_utility', 0) or 0):.1f}", "Escala 0–100", accent="sky"), unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    if float(gc_adv_row.get("avg_profile_opening", 0) or 0) > 0:
        st.markdown(f"#### 🕸️ Perfil Oficial GC (7 Pilares) de {p['nick']}")
        g7_cols = [
            "avg_profile_opening", "avg_profile_trading", "avg_profile_closing",
            "avg_profile_sniping", "avg_profile_utility", "avg_profile_fragging", "avg_profile_solo",
        ]
        g7_labels = ["Opening", "Trading", "Closing", "Sniping", "Utility", "Fragging", "Solo"]
        g7_vals = [float(gc_adv_row.get(c, 0) or 0) for c in g7_cols]
        fig_g7 = go.Figure(data=[go.Scatterpolar(
            r=g7_vals + [g7_vals[0]],
            theta=g7_labels + [g7_labels[0]],
            fill="toself",
            name=p["nick"],
            line=dict(color="#f97316", width=2),
        )])
        style_plotly_figure(
            fig_g7,
            height=340,
            polar=dict(radialaxis=dict(visible=True, range=[0, 1.8], color="#a1a1aa"), bgcolor="#18181b"),
            margin=dict(l=40, r=40, t=25, b=25),
        )
        st.plotly_chart(fig_g7, use_container_width=True)

    st.markdown(f"#### 🗺️ Desempenho por Mapa de {p['nick']} ({period_label})")
    try:
        p_map_df = get_map_stats_by_player(month=month_filter, player_id=pid, platform=platform_filter)
    except TypeError:
        p_map_df = get_map_stats_by_player(month=month_filter, player_id=pid)

    if not p_map_df.empty:
        p_map_view = p_map_df.sort_values(by=["win_rate", "matches"], ascending=[False, False]).copy()
        p_map_disp = p_map_view[["map", "matches", "wins", "losses", "win_rate", "kdr", "adr", "kills_per_match", "hs_percent"]].copy()
        p_map_disp["win_rate"] = p_map_disp["win_rate"].apply(lambda v: f"{v:.1f}%")
        p_map_disp["kdr"] = p_map_disp["kdr"].apply(lambda v: f"{v:.2f}" if pd.notnull(v) else "-")
        p_map_disp["adr"] = p_map_disp["adr"].apply(lambda v: f"{v:.1f}" if pd.notnull(v) and v > 0 else "-")
        p_map_disp["kills_per_match"] = p_map_disp["kills_per_match"].apply(lambda v: f"{v:.1f}" if pd.notnull(v) and v > 0 else "-")
        p_map_disp["hs_percent"] = p_map_disp["hs_percent"].apply(lambda v: f"{v:.0f}%" if pd.notnull(v) and v > 0 else "-")

        st.dataframe(
            p_map_disp.rename(columns={
                "map": "Mapa",
                "matches": "Partidas",
                "wins": "Vitórias",
                "losses": "Derrotas",
                "win_rate": "Win Rate (%)",
                "kdr": "K/D Ratio",
                "adr": "ADR Médio",
                "kills_per_match": "Kills/Jogo",
                "hs_percent": "HS %",
            }).reset_index(drop=True),
            use_container_width=True,
        )
    else:
        st.info("Sem registro de partidas por mapa para este jogador no período.")
