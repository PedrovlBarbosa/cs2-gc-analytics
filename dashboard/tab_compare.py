"""Tab 2: Squad Comparative Leaderboard (GC + Leetify Grade & Charts)."""

from typing import Optional
import pandas as pd
import plotly.express as px
import streamlit as st

from analytics.metrics import compute_performance_pillars
from dashboard.data_cache import (
    get_gc_advanced_squad_stats,
    get_telemetry_stats,
    lookup_player_row,
)
from ui_components import render_leader_card, render_section_header
from ui_theme import style_plotly_figure


def render_tab_compare(
    squad_df: pd.DataFrame,
    month_filter: Optional[str],
    platform_filter: str,
    period_label: str,
) -> None:
    """Render the Squad comparative tab with GC/Leetify grades and charts."""
    st.markdown(
        render_section_header(
            title=f"Comparativo Direto do Squad ({period_label})",
            subtitle="Destaques individuais, ranking unificado GC + Leetify e comparativo de performance.",
            badge=f"{len(squad_df)} jogadores",
        ),
        unsafe_allow_html=True,
    )

    min_m = 3 if (squad_df["matches"] >= 3).any() else 1
    eval_squad = squad_df[squad_df["matches"] >= min_m]
    if eval_squad.empty:
        eval_squad = squad_df

    top_kills = eval_squad.loc[eval_squad["kills_per_match"].idxmax()]
    top_adr = eval_squad.loc[eval_squad["adr"].idxmax()]
    top_kdr = eval_squad.loc[eval_squad["kdr"].idxmax()]
    top_first = eval_squad.loc[eval_squad["first_kills_per_match"].idxmax()]

    h1, h2, h3, h4 = st.columns(4)
    with h1:
        st.markdown(
            render_leader_card(
                "👑 Maior Média de Kills",
                top_kills["nick"],
                f"{top_kills['kills_per_match']:.1f} Kills/Jogo",
                f"Total: {top_kills['kills']:,} kills em {top_kills['matches']} jogos",
                accent="orange",
            ),
            unsafe_allow_html=True,
        )
    with h2:
        st.markdown(
            render_leader_card(
                "🔥 Maior ADR (Dano Médio)",
                top_adr["nick"],
                f"{top_adr['adr']:.1f} ADR",
                "Dano médio causado por round",
                accent="sky",
            ),
            unsafe_allow_html=True,
        )
    with h3:
        st.markdown(
            render_leader_card(
                "🎯 Maior K/D Ratio",
                top_kdr["nick"],
                f"{top_kdr['kdr']:.2f} KDR",
                "Eficiência de abates por morte",
                accent="emerald",
            ),
            unsafe_allow_html=True,
        )
    with h4:
        st.markdown(
            render_leader_card(
                "⚡ Rei do First Kill",
                top_first["nick"],
                f"{top_first['first_kills_per_match']:.2f} FK/Jogo",
                f"Total: {top_first['first_kills']:,} aberturas ({top_first['matches']} jogos)",
                accent="violet",
            ),
            unsafe_allow_html=True,
        )

    # GC + Leetify Unified Squad Leaderboard
    try:
        gc_adv_df = get_gc_advanced_squad_stats(month=month_filter)
    except Exception:
        gc_adv_df = pd.DataFrame()
    try:
        tel_df = get_telemetry_stats(month=month_filter, platform=platform_filter)
    except Exception:
        tel_df = pd.DataFrame()

    leaderboard_rows = []
    for _, row in squad_df.iterrows():
        nick = row["nick"]
        perf = compute_performance_pillars(
            row.to_dict(),
            gc_adv=lookup_player_row(gc_adv_df, nick),
            telemetry=lookup_player_row(tel_df, nick),
        )
        leaderboard_rows.append({
            "Jogador": nick,
            "Grade": perf["overall_grade"],
            "Score": perf["overall_score"],
            "Estilo": perf["archetype"],
            "Partidas": int(row["matches"]),
            "Win Rate (%)": round(float(row["win_rate"]), 1),
            "K/D": round(float(row["kdr"]), 2),
            "ADR": round(float(row["adr"]), 1),
            "HS %": round(float(row["hs_percent"]), 1),
            "KAST %": round(float(row["kast_percent"]), 1),
            "Kills/Jogo": float(row["kills_per_match"]),
            "FK/Jogo": float(row["first_kills_per_match"]),
        })

    if leaderboard_rows:
        st.markdown("### 🏆 Ranking Geral GC + Leetify")
        lb_df = pd.DataFrame(leaderboard_rows).sort_values(by=["Score", "K/D"], ascending=[False, False]).reset_index(drop=True)
        st.dataframe(lb_df, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    chart_view_mode = st.radio(
        "Modo de Exibição dos Gráficos Comparativos:",
        options=["📊 Médias por Partida (Performance / Jogo)", "🔢 Totais Absolutos (Volume Acumulado)"],
        horizontal=True,
        key="comparative_chart_view_mode",
    )

    g_col1, g_col2 = st.columns(2)
    with g_col1:
        fig_adr = px.bar(
            squad_df.sort_values(by="adr", ascending=True),
            x="adr", y="nick", orientation="h",
            title="Dano Médio por Round (ADR)",
            color="adr", color_continuous_scale="Oranges", text="adr",
        )
        fig_adr.update_traces(texttemplate="%{text:.1f}", textposition="outside")
        style_plotly_figure(fig_adr, height=350)
        st.plotly_chart(fig_adr, use_container_width=True)

    with g_col2:
        fig_kdr = px.bar(
            squad_df.sort_values(by="kdr", ascending=True),
            x="kdr", y="nick", orientation="h",
            title="K/D Ratio (KDR Geral)",
            color="kdr", color_continuous_scale="Blues", text="kdr",
        )
        fig_kdr.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        style_plotly_figure(fig_kdr, height=350)
        st.plotly_chart(fig_kdr, use_container_width=True)

    g_col3, g_col4 = st.columns(2)
    with g_col3:
        if "Médias" in chart_view_mode:
            fig_kills = px.bar(
                squad_df.sort_values(by="kills_per_match", ascending=True),
                x="kills_per_match", y="nick", orientation="h",
                title="Média de Abates por Jogo (Kills / Jogo)",
                color="kills_per_match", color_continuous_scale="Viridis", text="kills_per_match",
            )
            fig_kills.update_traces(texttemplate="%{text:.1f} / j", textposition="outside")
        else:
            fig_kills = px.bar(
                squad_df.sort_values(by="kills", ascending=True),
                x="kills", y="nick", orientation="h",
                title="Total de Abates Acumulados (Kills)",
                color="kills", color_continuous_scale="Viridis", text="kills",
            )
            fig_kills.update_traces(texttemplate="%{text:,}", textposition="outside")
        style_plotly_figure(fig_kills, height=350)
        st.plotly_chart(fig_kills, use_container_width=True)

    with g_col4:
        if "Médias" in chart_view_mode:
            fig_fk = px.bar(
                squad_df.sort_values(by="first_kills_per_match", ascending=True),
                x="first_kills_per_match", y="nick", orientation="h",
                title="Média de Aberturas por Jogo (First Kills / Jogo)",
                color="first_kills_per_match", color_continuous_scale="Sunsetdark", text="first_kills_per_match",
            )
            fig_fk.update_traces(texttemplate="%{text:.2f} / j", textposition="outside")
        else:
            fig_fk = px.bar(
                squad_df.sort_values(by="first_kills", ascending=True),
                x="first_kills", y="nick", orientation="h",
                title="Total de Primeiras Kills (First Kills / Opening)",
                color="first_kills", color_continuous_scale="Sunsetdark", text="first_kills",
            )
            fig_fk.update_traces(texttemplate="%{text:,}", textposition="outside")
        style_plotly_figure(fig_fk, height=350)
        st.plotly_chart(fig_fk, use_container_width=True)

    st.markdown("### 📋 Tabela Geral Comparativa do Squad (Completa)")
    st.caption("💡 As métricas de médias por jogo (K/D, ADR, Kills/Jogo, FK/Jogo) permitem avaliar o impacto real independentemente do volume de partidas.")
    cols_display = [
        "nick", "matches", "win_rate", "kdr", "adr",
        "kills_per_match", "deaths_per_match", "first_kills_per_match", "multi_kills_per_match",
        "plants_per_match", "defuses_per_match", "hs_percent", "kast_percent",
        "kills", "deaths", "first_kills", "multi_kills", "wins", "loss",
    ]
    renamed = {
        "nick": "Jogador",
        "matches": "Partidas",
        "win_rate": "Win Rate (%)",
        "kdr": "K/D",
        "adr": "ADR",
        "kills_per_match": "Kills/Jogo",
        "deaths_per_match": "Mortes/Jogo",
        "first_kills_per_match": "FK/Jogo",
        "multi_kills_per_match": "Multi/Jogo",
        "plants_per_match": "Plants/Jogo",
        "defuses_per_match": "Defuses/Jogo",
        "hs_percent": "HS %",
        "kast_percent": "KAST %",
        "kills": "Kills (Total)",
        "deaths": "Mortes (Total)",
        "first_kills": "FK (Total)",
        "multi_kills": "Multi (Total)",
        "wins": "Vitórias",
        "loss": "Derrotas",
    }
    styled_df = squad_df.sort_values(by=["kdr", "adr"], ascending=False)[cols_display].rename(columns=renamed).reset_index(drop=True)
    st.dataframe(styled_df, use_container_width=True)
