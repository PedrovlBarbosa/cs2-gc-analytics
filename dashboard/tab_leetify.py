"""Tab 4: Advanced Leetify Telemetry & Aim Radar."""

import json
from typing import Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.data_cache import get_leetify_profiles, get_telemetry_stats
from ui_components import render_leader_card, render_section_header
from ui_theme import style_plotly_figure

TELEMETRY_TABLE_COLUMNS = [
    "nick",
    "analyzed_matches",
    "avg_leetify_rating",
    "avg_ct_rating",
    "avg_t_rating",
    "avg_adr",
    "avg_hs_percent",
    "avg_reaction_time",
    "avg_preaim",
    "avg_counter_strafe",
    "avg_spray_accuracy",
    "avg_accuracy_spotted",
    "avg_accuracy_head",
    "avg_survival_pct",
    "avg_trade_kills",
    "avg_traded_deaths",
    "avg_flash_duration",
    "avg_flash_leading_to_kill",
    "avg_flash_hit_friend",
    "avg_he_damage",
    "avg_he_friends_damage",
    "avg_utility_waste",
]

TELEMETRY_COLUMN_LABELS = {
    "nick": "Jogador",
    "analyzed_matches": "Partidas",
    "avg_leetify_rating": "Leetify Rating",
    "avg_ct_rating": "CT Rating",
    "avg_t_rating": "TR Rating",
    "avg_adr": "ADR",
    "avg_hs_percent": "HS (%)",
    "avg_reaction_time": "Reação (ms)",
    "avg_preaim": "Preaim (°)",
    "avg_counter_strafe": "Counter-Strafe (%)",
    "avg_spray_accuracy": "Spray (%)",
    "avg_accuracy_spotted": "Spotted Acc (%)",
    "avg_accuracy_head": "Head Acc (%)",
    "avg_survival_pct": "Sobrev. (%)",
    "avg_trade_kills": "Trade Kills (%)",
    "avg_traded_deaths": "Mortes Trocadas (%)",
    "avg_flash_duration": "Flash (s)",
    "avg_flash_leading_to_kill": "Flash→Kill/j",
    "avg_flash_hit_friend": "Team Flash/j",
    "avg_he_damage": "Dano HE",
    "avg_he_friends_damage": "Dano HE Aliado",
    "avg_utility_waste": "Desperdício ($)",
}


def render_tab_leetify(
    month_filter: Optional[str],
    platform_filter: str,
    period_label: str,
) -> None:
    """Render the Leetify telemetry, radar, and CT/TR impact tab."""
    st.markdown(
        render_section_header(
            title=f"Telemetria Avançada & Análise de Mira ({period_label})",
            subtitle="Métricas telemétricas via demos (Leetify): reação, preaim, counter-strafe, trocas e utilitários.",
            badge="Leetify Telemetry",
        ),
        unsafe_allow_html=True,
    )

    telemetry_df = get_telemetry_stats(month=month_filter, platform=platform_filter)

    try:
        profiles_df = get_leetify_profiles()
    except Exception:
        profiles_df = None

    if profiles_df is not None and not profiles_df.empty:
        st.markdown("### 🏅 Ratings & Patentes Oficiais Leetify (`/v3/profile`)")
        p_cols = [
            "nick", "rank_premier", "rank_faceit", "rank_faceit_elo", "rank_wingman",
            "winrate", "rating_aim", "rating_positioning", "rating_utility",
            "rating_clutch", "rating_opening", "stat_ct_opening_duel", "stat_t_opening_duel",
            "stat_ct_opening_aggression", "stat_t_opening_aggression",
        ]
        p_view = profiles_df[[c for c in p_cols if c in profiles_df.columns]].copy()
        st.dataframe(p_view.rename(columns={
            "nick": "Jogador", "rank_premier": "Premier", "rank_faceit": "FACEIT Lv",
            "rank_faceit_elo": "FACEIT ELO", "rank_wingman": "Wingman", "winrate": "WR (%)",
            "rating_aim": "Aim (0-100)", "rating_positioning": "Pos. (0-100)", "rating_utility": "Util (0-100)",
            "rating_clutch": "Clutch", "rating_opening": "Opening",
            "stat_ct_opening_duel": "CT Open%", "stat_t_opening_duel": "TR Open%",
            "stat_ct_opening_aggression": "CT Aggr%", "stat_t_opening_aggression": "TR Aggr%",
        }).reset_index(drop=True), use_container_width=True)

        # Patentes competitivas por mapa
        if "competitive_ranks_json" in profiles_df.columns:
            map_rows = []
            for _, prow in profiles_df.iterrows():
                try:
                    ranks_list = json.loads(prow.get("competitive_ranks_json") or "[]")
                except (ValueError, TypeError):
                    ranks_list = []
                active = [f"{str(r.get('map_name', '')).replace('de_', '').upper()}: {r.get('rank')}" for r in ranks_list if isinstance(r, dict) and int(r.get("rank") or 0) > 0]
                if active:
                    map_rows.append({"Jogador": prow["nick"], "Patentes por Mapa": " • ".join(active)})
            if map_rows:
                with st.expander("🗺️ Patentes Competitivas por Mapa (CS2)"):
                    st.dataframe(pd.DataFrame(map_rows), use_container_width=True)

        # Evolução do Premier Rating (recent_matches_json)
        if "recent_matches_json" in profiles_df.columns:
            prem_rows = []
            for _, prow in profiles_df.iterrows():
                try:
                    rm_list = json.loads(prow.get("recent_matches_json") or "[]")
                except (ValueError, TypeError):
                    rm_list = []
                for rm in rm_list:
                    if isinstance(rm, dict) and str(rm.get("rank_type", "")).lower() == "premier" and int(rm.get("rank") or 0) > 0:
                        prem_rows.append({
                            "Jogador": prow["nick"],
                            "Data": str(rm.get("finished_at", ""))[:10],
                            "Premier": int(rm["rank"]),
                        })
            if prem_rows:
                prem_df = pd.DataFrame(prem_rows).sort_values("Data")
                fig_prem = px.line(prem_df, x="Data", y="Premier", color="Jogador", markers=True, title="📈 Evolução do CS Rating (Premier)")
                style_plotly_figure(fig_prem, height=320)
                st.plotly_chart(fig_prem, use_container_width=True)
        st.markdown("<br>", unsafe_allow_html=True)
    else:
        st.caption("ℹ️ Patentes (Premier/FACEIT) e Ratings 0–100 (Aim/Positioning/Utility) serão exibidos automaticamente após sincronizar com `LEETIFY_API_KEY`.")

    if telemetry_df.empty:
        st.info("Nenhum dado telemétrico encontrado para o filtro selecionado. Experimente selecionar 'Todo o Histórico (Acumulado)' ou 'Todas as Plataformas'.")
        return

    st.markdown("### 🌟 Destaques & Especialistas do Squad")

    rt_pos = telemetry_df[telemetry_df["avg_reaction_time"] > 0]
    best_reaction = rt_pos.sort_values(by="avg_reaction_time", ascending=True).iloc[0] if not rt_pos.empty else None
    pre_pos = telemetry_df[telemetry_df["avg_preaim"] > 0]
    best_preaim = pre_pos.sort_values(by="avg_preaim", ascending=True).iloc[0] if not pre_pos.empty else None
    best_cs = telemetry_df.sort_values(by="avg_counter_strafe", ascending=False).iloc[0]
    best_trades = telemetry_df.sort_values(by="avg_trade_kills", ascending=False).iloc[0]
    best_leetify = telemetry_df.sort_values(by="avg_leetify_rating", ascending=False).iloc[0]
    util_pos = telemetry_df[telemetry_df["avg_utility_waste"] > 0]
    best_util = util_pos.sort_values(by="avg_utility_waste", ascending=True).iloc[0] if not util_pos.empty else None

    t1, t2, t3 = st.columns(3)
    with t1:
        if best_reaction is not None:
            st.markdown(
                render_leader_card(
                    "⚡ Gatilho Mais Rápido",
                    best_reaction["nick"],
                    f"{best_reaction['avg_reaction_time']:.0f} ms",
                    "Tempo médio até o primeiro dano causado",
                    accent="sky",
                ),
                unsafe_allow_html=True,
            )
        st.markdown(
            render_leader_card(
                "🛑 Rei do Counter-Strafe",
                best_cs["nick"],
                f"{best_cs['avg_counter_strafe']:.1f}%",
                "Tiros efetuados 100% parado (precisão perfeita)",
                accent="emerald",
            ),
            unsafe_allow_html=True,
        )

    with t2:
        if best_preaim is not None:
            st.markdown(
                render_leader_card(
                    "🎯 Pixel Mais Afiado (Preaim)",
                    best_preaim["nick"],
                    f"{best_preaim['avg_preaim']:.1f}°",
                    "Menor desvio angular ao abrir o pixel",
                    accent="orange",
                ),
                unsafe_allow_html=True,
            )
        st.markdown(
            render_leader_card(
                "🤝 Rei das Trocas (Trade Kills)",
                best_trades["nick"],
                f"{best_trades['avg_trade_kills']:.1f}%",
                "Eficiência em vingar mortes de aliados",
                accent="violet",
            ),
            unsafe_allow_html=True,
        )

    with t3:
        prefix = "+" if best_leetify["avg_leetify_rating"] > 0 else ""
        st.markdown(
            render_leader_card(
                "👑 Maior Leetify Rating",
                best_leetify["nick"],
                f"{prefix}{best_leetify['avg_leetify_rating']:.2f}%",
                "Impacto geral nas vitórias de rounds",
                accent="orange",
            ),
            unsafe_allow_html=True,
        )
        if best_util is not None:
            st.markdown(
                render_leader_card(
                    "💰 Menor Desperdício de Util",
                    best_util["nick"],
                    f"${best_util['avg_utility_waste']:.0f}/morte",
                    "Menor valor em granadas perdidas na morte",
                    accent="sky",
                ),
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    st.subheader("🕸️ Radar de Habilidades Comparativo")
    st.caption("Selecione quais jogadores quer sobrepor no radar (dimensões normalizadas de 0 a 100).")

    selected_radar_players = st.multiselect(
        "Jogadores no Radar:",
        options=telemetry_df["nick"].tolist(),
        default=telemetry_df["nick"].tolist()[:3],
    )

    if selected_radar_players:
        categories = ["Tempo Reação", "Mira / Preaim", "Counter-Strafe", "Spray Accuracy", "Trade Kills", "Dano HE"]
        radar_fig = go.Figure()

        for p_nick in selected_radar_players:
            p_row = telemetry_df[telemetry_df["nick"] == p_nick].iloc[0]
            rt_norm = max(0, min(100, 100 - (p_row["avg_reaction_time"] - 500) / 2.5))
            preaim_norm = max(0, min(100, 100 - (p_row["avg_preaim"] - 5.0) * 10))
            cs_norm = max(0, min(100, p_row["avg_counter_strafe"]))
            spray_norm = max(0, min(100, p_row["avg_spray_accuracy"] * 2.2))
            trade_norm = max(0, min(100, p_row["avg_trade_kills"] * 1.5))
            he_norm = max(0, min(100, p_row["avg_he_damage"] * 5.0))
            values = [rt_norm, preaim_norm, cs_norm, spray_norm, trade_norm, he_norm, rt_norm]

            radar_fig.add_trace(go.Scatterpolar(
                r=values,
                theta=categories + [categories[0]],
                fill="toself",
                name=p_nick,
            ))

        style_plotly_figure(
            radar_fig,
            height=450,
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 100], color="#a1a1aa"),
                bgcolor="#18181b",
            ),
            margin=dict(l=40, r=40, t=30, b=30),
        )
        st.plotly_chart(radar_fig, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("🛡️ Lado Defensor (CT) vs ⚔️ Lado Atacante (TR)")
    st.caption("Comparativo de Rating Leetify de acordo com o lado jogado.")

    side_order = telemetry_df.sort_values(by="avg_leetify_rating", ascending=False)["nick"].tolist()
    side_df = telemetry_df.sort_values(by="avg_leetify_rating", ascending=False).melt(
        id_vars=["nick"],
        value_vars=["avg_ct_rating", "avg_t_rating"],
        var_name="Lado",
        value_name="Rating",
    )
    side_df["Lado"] = side_df["Lado"].map({"avg_ct_rating": "Defensor (CT)", "avg_t_rating": "Atacante (TR)"})

    fig_sides = px.bar(
        side_df, x="nick", y="Rating", color="Lado", barmode="group",
        title="Impacto por Lado (CT Rating vs TR Rating - Ordenado por Rating Geral)",
        category_orders={"nick": side_order},
        color_discrete_map={"Defensor (CT)": "#38bdf8", "Atacante (TR)": "#f97316"},
        text="Rating",
    )
    fig_sides.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
    style_plotly_figure(fig_sides, height=380)
    st.plotly_chart(fig_sides, use_container_width=True)

    tg1, tg2 = st.columns(2)
    with tg1:
        rt_df = telemetry_df[telemetry_df["avg_reaction_time"] > 0].sort_values(by="avg_reaction_time", ascending=False)
        if not rt_df.empty:
            fig_rt = px.bar(
                rt_df, x="avg_reaction_time", y="nick", orientation="h",
                title="⚡ Tempo de Reação até o Dano (ms - Menor no Topo / Mais Rápido)",
                color="avg_reaction_time", color_continuous_scale="Teal_r", text="avg_reaction_time",
            )
            fig_rt.update_traces(texttemplate="%{text:.0f} ms", textposition="outside")
            style_plotly_figure(fig_rt, height=350)
            st.plotly_chart(fig_rt, use_container_width=True)

    with tg2:
        fig_cs = px.bar(
            telemetry_df.sort_values(by="avg_counter_strafe", ascending=True),
            x="avg_counter_strafe", y="nick", orientation="h",
            title="🛑 Counter-Strafe (% Tiros Parado - Maior no Topo)",
            color="avg_counter_strafe", color_continuous_scale="Purp", text="avg_counter_strafe",
        )
        fig_cs.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        style_plotly_figure(fig_cs, height=350, xaxis_range=[60, 100])
        st.plotly_chart(fig_cs, use_container_width=True)

    tg3, tg4 = st.columns(2)
    with tg3:
        fig_flash = px.bar(
            telemetry_df.sort_values(by="avg_flash_duration", ascending=True),
            x="avg_flash_duration", y="nick", orientation="h",
            title="✨ Duração de Cegueira por Flashbang no Inimigo (s)",
            color="avg_flash_duration", color_continuous_scale="YlOrBr", text="avg_flash_duration",
        )
        fig_flash.update_traces(texttemplate="%{text:.2f}s", textposition="outside")
        style_plotly_figure(fig_flash, height=350)
        st.plotly_chart(fig_flash, use_container_width=True)

    with tg4:
        waste_df = telemetry_df[telemetry_df["avg_utility_waste"] > 0].sort_values(by="avg_utility_waste", ascending=False)
        if not waste_df.empty:
            fig_waste = px.bar(
                waste_df, x="avg_utility_waste", y="nick", orientation="h",
                title="💸 Desperdício de Utilitários ao Morrer ($ - Menor no Topo)",
                color="avg_utility_waste", color_continuous_scale="Reds_r", text="avg_utility_waste",
            )
            fig_waste.update_traces(texttemplate="$%{text:.0f}", textposition="outside")
            style_plotly_figure(fig_waste, height=350)
            st.plotly_chart(fig_waste, use_container_width=True)

    st.markdown("### 📋 Tabela Geral de Telemetria e Mira")
    available_cols = [c for c in TELEMETRY_TABLE_COLUMNS if c in telemetry_df.columns]
    st.dataframe(telemetry_df[available_cols].rename(columns=TELEMETRY_COLUMN_LABELS), use_container_width=True)

    has_new_util = (
        "avg_flash_leading_to_kill" in telemetry_df.columns
        and (telemetry_df["avg_flash_leading_to_kill"].fillna(0) > 0).any()
    )
    if has_new_util:
        st.markdown("### 💣 Friendly Fire & Impacto de Flash")
        ff1, ff2 = st.columns(2)
        with ff1:
            fig_fk = px.bar(
                telemetry_df.sort_values(by="avg_flash_leading_to_kill", ascending=True),
                x="avg_flash_leading_to_kill", y="nick", orientation="h",
                title="✨ Flashes que Resultaram em Kill (média/jogo)",
                color="avg_flash_leading_to_kill", color_continuous_scale="Tealgrn",
            )
            style_plotly_figure(fig_fk, height=320)
            st.plotly_chart(fig_fk, use_container_width=True)
        with ff2:
            fig_tf = px.bar(
                telemetry_df.sort_values(by="avg_flash_hit_friend", ascending=False),
                x="avg_flash_hit_friend", y="nick", orientation="h",
                title="🙈 Aliados Cegados / Jogo (Menor no Topo)",
                color="avg_flash_hit_friend", color_continuous_scale="Reds_r",
            )
            style_plotly_figure(fig_tf, height=320)
            st.plotly_chart(fig_tf, use_container_width=True)

    extra_cols = [
        c for c in (
            "nick", "banned_matches_count", "total_shots_hit_friend", "total_shots_hit_friend_head",
            "total_he_thrown", "total_molotov_thrown", "total_smoke_thrown", "total_flash_thrown",
            "total_mvps", "total_leetify_2k", "total_leetify_3k", "total_leetify_4k", "total_leetify_5k",
        )
        if c in telemetry_df.columns
    ]
    if len(extra_cols) > 2:
        st.markdown("### 🚫 Cheaters, Friendly Fire & Volume de Utilitárias")
        st.dataframe(
            telemetry_df[extra_cols].rename(columns={
                "nick": "Jogador",
                "banned_matches_count": "Partidas c/ Cheater",
                "total_shots_hit_friend": "Tiros em Aliado",
                "total_shots_hit_friend_head": "HS em Aliado",
                "total_he_thrown": "HEs",
                "total_molotov_thrown": "Molotovs",
                "total_smoke_thrown": "Smokes",
                "total_flash_thrown": "Flashes",
                "total_mvps": "MVPs",
                "total_leetify_2k": "2K",
                "total_leetify_3k": "3K",
                "total_leetify_4k": "4K",
                "total_leetify_5k": "5K",
            }).reset_index(drop=True),
            use_container_width=True,
        )
