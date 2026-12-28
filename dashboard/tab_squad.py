"""Tab 1: Consolidated Squad Overview with GC + Leetify 6-pillar & form strip."""

from typing import Optional
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from analytics.metrics import (
    calculate_hitbox_distribution,
    compute_performance_pillars,
    compute_recent_form,
)
from dashboard.data_cache import (
    get_gc_advanced_squad_stats,
    get_matches_by_month,
    get_telemetry_stats,
)
from ui_components import (
    render_form_strip,
    render_hitbox_body_card,
    render_leetify_bars_card,
    render_metric_card,
    render_section_header,
)


def _mean_dict(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {}
    num_cols = df.select_dtypes(include="number").columns
    return {col: float(df[col].mean()) for col in num_cols}


def render_tab_squad(
    squad_totals: dict,
    squad_df: pd.DataFrame,
    month_filter: Optional[str],
    platform_filter: str,
    period_label: str,
    platform_tag: str,
) -> None:
    """Render the collective Squad overview tab."""
    st.markdown(
        render_section_header(
            title=f"Totais Consolidados do Squad ({period_label})",
            subtitle="Soma, médias acumuladas, forma recente e pilares de performance do time.",
            badge=platform_tag,
        ),
        unsafe_allow_html=True,
    )

    u_matches = squad_totals.get("unique_matches", squad_totals.get("total_matches", 0))
    u_wins = squad_totals.get("unique_wins", squad_totals.get("total_wins", 0))
    u_loss = squad_totals.get("unique_loss", squad_totals.get("total_loss", 0))
    u_wr = squad_totals.get("unique_win_rate", squad_totals.get("win_rate", 0.0))
    tot_part = squad_totals.get("total_participations", u_matches)
    tot_kills = squad_totals.get("total_kills", 0)
    s_kdr = squad_totals.get("kdr", 0.0)
    s_adr = squad_totals.get("adr", 0.0)
    s_first = squad_totals.get("first_kills", 0)
    s_multi = squad_totals.get("multi_kills", 0)
    s_plants = squad_totals.get("bomb_plants", 0)
    s_defuses = squad_totals.get("bomb_defuses", 0)

    u_denom = max(1, u_matches)
    avg_team_kpm = round(tot_kills / u_denom, 1)
    avg_team_fk = round(s_first / u_denom, 1)
    avg_team_mk = round(s_multi / u_denom, 1)
    avg_team_plants = round(s_plants / u_denom, 1)
    avg_team_defuses = round(s_defuses / u_denom, 1)

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        st.markdown(
            render_metric_card("Partidas do Time", f"{u_matches:,}", f"{u_wins:,}V - {u_loss:,}D ({tot_part:,} indiv.)", accent="sky"),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            render_metric_card("Win Rate do Time", f"{u_wr:.1f}%", "Taxa de Vitória Real", accent="emerald"),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            render_metric_card("Kills Coletivas", f"{tot_kills:,}", f"{s_kdr:.2f} K/D • Média: {avg_team_kpm:.1f} / jogo", accent="orange"),
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            render_metric_card("ADR Médio do Squad", f"{s_adr:.1f}", "Dano Médio / Round", accent="orange"),
            unsafe_allow_html=True,
        )
    with c5:
        st.markdown(
            render_metric_card("First Kills (Opening)", f"{s_first:,}", f"Média: {avg_team_fk:.1f} por jogo", accent="violet"),
            unsafe_allow_html=True,
        )
    with c6:
        st.markdown(
            render_metric_card("Multi Kills", f"{s_multi:,}", f"Média: {avg_team_mk:.1f} por jogo", accent="sky"),
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Team Recent Form Strip (últimas 10 partidas únicas do time)
    try:
        recent_matches_df = get_matches_by_month(month_filter, None, platform=platform_filter)
    except TypeError:
        recent_matches_df = get_matches_by_month(month_filter, None)

    if recent_matches_df is not None and not recent_matches_df.empty:
        unique_wins = recent_matches_df.drop_duplicates(subset=["match_id"])["win"].tolist()
        team_form = compute_recent_form(unique_wins, limit=10)
        st.markdown(render_form_strip(team_form, title="Forma Recente do Squad (Últimas 10)"), unsafe_allow_html=True)

    # 6-Pillar Breakdown + C4 Objectives + Collective Hitbox
    try:
        gc_squad_adv = get_gc_advanced_squad_stats(month=month_filter)
    except Exception:
        gc_squad_adv = pd.DataFrame()
    try:
        tel_df = get_telemetry_stats(month=month_filter, platform=platform_filter)
    except Exception:
        tel_df = pd.DataFrame()

    squad_base_avg = {
        "matches": max(1, u_matches),
        "win_rate": u_wr,
        "kdr": s_kdr,
        "adr": s_adr,
        "hs_percent": float(squad_df["hs_percent"].mean()) if not squad_df.empty else 0.0,
        "kast_percent": float(squad_df["kast_percent"].mean()) if not squad_df.empty else 0.0,
        "first_kills": s_first,
        "multi_kills": s_multi,
    }
    squad_pillars = compute_performance_pillars(
        squad_base_avg,
        gc_adv=_mean_dict(gc_squad_adv),
        telemetry=_mean_dict(tel_df),
    )

    col_obj1, col_obj2 = st.columns([1, 1])
    with col_obj1:
        st.markdown(
            render_leetify_bars_card(
                squad_pillars["pillars"],
                title=f"Pilares do Squad • Nota {squad_pillars['overall_score']:.1f} ({squad_pillars['overall_grade']})",
            ),
            unsafe_allow_html=True,
        )
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("#### 💣 Objetivos de C4 Coletivos")
        o1, o2 = st.columns(2)
        with o1:
            st.markdown(
                render_metric_card("Bombas Plantadas", f"{s_plants:,}", f"Média: {avg_team_plants:.1f} / jogo", accent="orange", badge="TR"),
                unsafe_allow_html=True,
            )
        with o2:
            st.markdown(
                render_metric_card("Bombas Defusadas", f"{s_defuses:,}", f"Média: {avg_team_defuses:.1f} / jogo", accent="emerald", badge="CT"),
                unsafe_allow_html=True,
            )

    with col_obj2:
        hitbox_input = {**squad_totals, "hs_percent": squad_base_avg["hs_percent"]}
        h_pct, c_pct, s_pct, a_pct, l_pct, tot_hits, is_real = calculate_hitbox_distribution(
            hitbox_input, gc_advanced_df=gc_squad_adv
        )
        components.html(
            render_hitbox_body_card(
                h_pct, c_pct, s_pct, a_pct, l_pct,
                total_hits=tot_hits,
                is_real=is_real,
                title="Hitbox Coletiva do Squad",
            ),
            height=415,
        )
