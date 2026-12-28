"""Tab 6: Map Pool Analysis with Tier Classification and Squad Comparison."""

from typing import Optional
import pandas as pd
import plotly.express as px
import streamlit as st

from analytics.metrics import classify_map_tier
from dashboard.data_cache import (
    CORE_PLAYERS,
    PLAYER_NAME_TO_ID,
    get_map_stats_by_player,
    get_squad_map_stats,
)
from ui_components import render_leader_card, render_section_header
from ui_theme import style_plotly_figure


def render_tab_maps(
    month_filter: Optional[str],
    platform_filter: str,
    period_label: str,
) -> None:
    """Render the Map Pool analysis tab."""
    st.markdown(
        render_section_header(
            title=f"Desempenho e Estatísticas por Mapa ({period_label})",
            subtitle="Map Pool com classificação por Tier (S/A/B/C/D) e comparativo direto entre jogadores.",
            badge="Map Pool",
        ),
        unsafe_allow_html=True,
    )

    map_view_tab1, map_view_tab2 = st.tabs([
        "👤 Estatísticas por Jogador em Cada Mapa",
        "⚔️ Comparativo do Squad por Mapa (Quem joga melhor?)",
    ])

    with map_view_tab1:
        col_p_sel, _ = st.columns([1, 2])
        with col_p_sel:
            selected_map_player = st.selectbox(
                "Selecione o Jogador:",
                options=["Todos do Squad (Coletivo)"] + CORE_PLAYERS,
                index=0,
                key="map_player_tab1_select",
            )

        if selected_map_player == "Todos do Squad (Coletivo)":
            try:
                p_map_data = get_squad_map_stats(month=month_filter, platform=platform_filter)
            except TypeError:
                p_map_data = get_squad_map_stats(month=month_filter)
        else:
            target_pid = PLAYER_NAME_TO_ID.get(selected_map_player)
            try:
                p_map_data = get_map_stats_by_player(month=month_filter, player_id=target_pid, platform=platform_filter)
            except TypeError:
                p_map_data = get_map_stats_by_player(month=month_filter, player_id=target_pid)

        if p_map_data.empty:
            st.info(f"Nenhuma partida com registro de mapa encontrada para {selected_map_player} no período selecionado.")
        else:
            valid_min = p_map_data[p_map_data["matches"] >= 3] if (p_map_data["matches"] >= 3).any() else p_map_data
            best_wr = valid_min.sort_values(by=["win_rate", "matches"], ascending=[False, False]).iloc[0]
            most_played = p_map_data.sort_values(by="matches", ascending=False).iloc[0]

            has_kd = "kdr" in p_map_data.columns and p_map_data["kdr"].notnull().any()
            valid_kd = p_map_data[p_map_data["kdr"].notnull() & (p_map_data["matches"] >= 2)] if has_kd else pd.DataFrame()
            best_kd = valid_kd.sort_values(by="kdr", ascending=False).iloc[0] if not valid_kd.empty else None

            has_adr = "adr" in p_map_data.columns and (p_map_data["adr"] > 0).any()
            valid_adr = p_map_data[(p_map_data["adr"] > 0) & (p_map_data["matches"] >= 2)] if has_adr else pd.DataFrame()
            best_adr = valid_adr.sort_values(by="adr", ascending=False).iloc[0] if not valid_adr.empty else None

            mc1, mc2, mc3, mc4 = st.columns(4)
            with mc1:
                st.markdown(
                    render_leader_card(
                        "🏆 Maior Win Rate",
                        best_wr["map"],
                        f"{best_wr['win_rate']:.1f}%",
                        f"{int(best_wr['wins'])}V - {int(best_wr['losses'])}D em {int(best_wr['matches'])} partidas",
                        accent="emerald",
                    ),
                    unsafe_allow_html=True,
                )
            with mc2:
                if best_kd is not None:
                    st.markdown(
                        render_leader_card(
                            "💀 Maior K/D Ratio",
                            best_kd["map"],
                            f"{best_kd['kdr']:.2f} KDR",
                            f"Eficiência de abates ({int(best_kd['matches'])} jogos)",
                            accent="sky",
                        ),
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        render_leader_card(
                            "🎮 Mais Disputado",
                            most_played["map"],
                            f"{int(most_played['matches'])} jogos",
                            "Volume total de partidas",
                            accent="sky",
                        ),
                        unsafe_allow_html=True,
                    )
            with mc3:
                if best_adr is not None:
                    st.markdown(
                        render_leader_card(
                            "🔥 Maior ADR",
                            best_adr["map"],
                            f"{best_adr['adr']:.1f} ADR",
                            "Dano médio causado por round",
                            accent="orange",
                        ),
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        render_leader_card(
                            "🏆 Vitórias Acumuladas",
                            f"{int(p_map_data['wins'].sum())} Vitórias",
                            "",
                            f"Em {int(p_map_data['matches'].sum())} partidas no período",
                            accent="orange",
                        ),
                        unsafe_allow_html=True,
                    )
            with mc4:
                st.markdown(
                    render_leader_card(
                        "🗺️ Mapa Mais Frequente",
                        most_played["map"],
                        f"{int(most_played['matches'])} jogos",
                        f"Taxa: {most_played['win_rate']:.1f}% ({int(most_played['wins'])}V - {int(most_played['losses'])}D)",
                        accent="violet",
                    ),
                    unsafe_allow_html=True,
                )

            st.markdown("<br>", unsafe_allow_html=True)

            m_col1, m_col2 = st.columns(2)
            with m_col1:
                fig_map_vol = px.bar(
                    p_map_data.sort_values(by=["matches", "wins"], ascending=[False, False]),
                    x="map", y=["wins", "losses"],
                    title=f"Vitórias e Derrotas por Mapa ({selected_map_player})",
                    color_discrete_map={"wins": "#10b981", "losses": "#ef4444"},
                    barmode="stack",
                    labels={"value": "Partidas", "map": "Mapa", "variable": "Resultado"},
                )
                style_plotly_figure(fig_map_vol, margin=dict(l=20, r=20, t=35, b=20))
                st.plotly_chart(fig_map_vol, use_container_width=True)

            with m_col2:
                map_stats_wr = p_map_data.sort_values(by=["win_rate", "matches"], ascending=[False, False])
                fig_map_wr = px.bar(
                    map_stats_wr, x="map", y="win_rate",
                    title=f"Taxa de Vitória (%) por Mapa ({selected_map_player}) - Maior é Melhor",
                    color="win_rate", color_continuous_scale="Tealgrn", text="win_rate",
                    labels={"win_rate": "Taxa de Vitória (%)", "map": "Mapa"},
                )
                fig_map_wr.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                style_plotly_figure(fig_map_wr, yaxis_range=[0, 105], margin=dict(l=20, r=20, t=35, b=20))
                st.plotly_chart(fig_map_wr, use_container_width=True)

            if has_kd and has_adr:
                m_col3, m_col4 = st.columns(2)
                with m_col3:
                    kd_df = p_map_data[p_map_data["kdr"].notnull() & (p_map_data["kdr"] > 0)].sort_values(by="kdr", ascending=False)
                    if not kd_df.empty:
                        fig_mkd = px.bar(
                            kd_df, x="map", y="kdr",
                            title=f"K/D Ratio por Mapa ({selected_map_player}) - Maior é Melhor",
                            color="kdr", color_continuous_scale="Blues", text="kdr",
                            labels={"kdr": "K/D Ratio", "map": "Mapa"},
                        )
                        fig_mkd.update_traces(texttemplate="%{text:.2f}", textposition="outside")
                        style_plotly_figure(fig_mkd, margin=dict(l=20, r=20, t=35, b=20))
                        st.plotly_chart(fig_mkd, use_container_width=True)
                with m_col4:
                    adr_df = p_map_data[p_map_data["adr"].notnull() & (p_map_data["adr"] > 0)].sort_values(by="adr", ascending=False)
                    if not adr_df.empty:
                        fig_madr = px.bar(
                            adr_df, x="map", y="adr",
                            title=f"Dano Médio / Round (ADR) por Mapa ({selected_map_player})",
                            color="adr", color_continuous_scale="Oranges", text="adr",
                            labels={"adr": "ADR Médio", "map": "Mapa"},
                        )
                        fig_madr.update_traces(texttemplate="%{text:.1f}", textposition="outside")
                        style_plotly_figure(fig_madr, margin=dict(l=20, r=20, t=35, b=20))
                        st.plotly_chart(fig_madr, use_container_width=True)

            st.markdown(f"### 📋 Tabela de Estatísticas por Mapa — {selected_map_player}")
            table_df = p_map_data.sort_values(by=["win_rate", "matches"], ascending=[False, False]).copy()
            table_df["tier"] = table_df.apply(lambda r: classify_map_tier(r["win_rate"], r["matches"]), axis=1)
            cols_show = ["map", "tier", "matches", "wins", "losses", "win_rate", "kdr", "adr"]
            if "kills_per_match" in table_df.columns:
                cols_show.append("kills_per_match")
            if "hs_percent" in table_df.columns:
                cols_show.append("hs_percent")

            t_disp = table_df[[c for c in cols_show if c in table_df.columns]].copy()
            t_disp["win_rate"] = t_disp["win_rate"].apply(lambda v: f"{v:.1f}%")
            if "kdr" in t_disp.columns:
                t_disp["kdr"] = t_disp["kdr"].apply(lambda v: f"{v:.2f}" if pd.notnull(v) else "-")
            if "adr" in t_disp.columns:
                t_disp["adr"] = t_disp["adr"].apply(lambda v: f"{v:.1f}" if pd.notnull(v) and v > 0 else "-")
            if "kills_per_match" in t_disp.columns:
                t_disp["kills_per_match"] = t_disp["kills_per_match"].apply(lambda v: f"{v:.1f}" if pd.notnull(v) and v > 0 else "-")
            if "hs_percent" in t_disp.columns:
                t_disp["hs_percent"] = t_disp["hs_percent"].apply(lambda v: f"{v:.0f}%" if pd.notnull(v) and v > 0 else "-")

            st.dataframe(
                t_disp.rename(columns={
                    "map": "Mapa",
                    "tier": "Tier",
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

    with map_view_tab2:
        st.markdown("#### ⚔️ Comparação Direta entre os Jogadores no Mapa Selecionado")
        st.caption("Ranking dos jogadores em cada mapa com aproveitamento, K/D e ADR.")

        try:
            all_players_maps = get_map_stats_by_player(month=month_filter, platform=platform_filter)
        except TypeError:
            all_players_maps = get_map_stats_by_player(month=month_filter)

        if all_players_maps.empty:
            st.info("Nenhum dado por mapa encontrado para o filtro selecionado.")
        else:
            popular_maps = all_players_maps.groupby("map")["matches"].sum().sort_values(ascending=False).index.tolist()
            c_sel_map, _ = st.columns([1, 2])
            with c_sel_map:
                chosen_comp_map = st.selectbox(
                    "Selecione um Mapa para Comparar os Jogadores:",
                    options=popular_maps,
                    index=0,
                    key="map_comp_map_select",
                )

            comp_df = all_players_maps[all_players_maps["map"] == chosen_comp_map].sort_values(by=["win_rate", "matches"], ascending=[False, False]).copy()
            if comp_df.empty:
                st.info(f"Nenhum registro para o mapa {chosen_comp_map}.")
            else:
                top_m_wr = comp_df.iloc[0]
                has_m_kd = comp_df["kdr"].notnull().any()
                top_m_kd = comp_df[comp_df["kdr"].notnull()].sort_values(by="kdr", ascending=False).iloc[0] if has_m_kd else None
                has_m_adr = (comp_df["adr"] > 0).any()
                top_m_adr = comp_df[comp_df["adr"] > 0].sort_values(by="adr", ascending=False).iloc[0] if has_m_adr else None
                top_m_vol = comp_df.sort_values(by="matches", ascending=False).iloc[0]

                cm1, cm2, cm3, cm4 = st.columns(4)
                with cm1:
                    st.markdown(
                        render_leader_card(
                            f"👑 Rei de {chosen_comp_map}",
                            top_m_wr["nick"],
                            f"{top_m_wr['win_rate']:.1f}% WR",
                            f"{int(top_m_wr['wins'])}V - {int(top_m_wr['losses'])}D em {int(top_m_wr['matches'])} jogos",
                            accent="emerald",
                        ),
                        unsafe_allow_html=True,
                    )
                with cm2:
                    if top_m_kd is not None:
                        st.markdown(
                            render_leader_card(
                                f"🎯 Maior K/D ({chosen_comp_map})",
                                top_m_kd["nick"],
                                f"{top_m_kd['kdr']:.2f} KDR",
                                f"{int(top_m_kd['matches'])} partidas jogadas",
                                accent="sky",
                            ),
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            render_leader_card("🎮 Mais Presente", top_m_vol["nick"], f"{int(top_m_vol['matches'])} jogos", "", accent="sky"),
                            unsafe_allow_html=True,
                        )
                with cm3:
                    if top_m_adr is not None:
                        st.markdown(
                            render_leader_card(
                                f"🔥 Maior ADR ({chosen_comp_map})",
                                top_m_adr["nick"],
                                f"{top_m_adr['adr']:.1f} ADR",
                                "Dano médio por round",
                                accent="orange",
                            ),
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            render_leader_card("🏆 Mais Vitorioso", top_m_wr["nick"], f"{int(top_m_wr['wins'])} vitórias", "", accent="orange"),
                            unsafe_allow_html=True,
                        )
                with cm4:
                    st.markdown(
                        render_leader_card(
                            f"🎮 Mais Jogos ({chosen_comp_map})",
                            top_m_vol["nick"],
                            f"{int(top_m_vol['matches'])} jogos",
                            f"Win Rate: {top_m_vol['win_rate']:.1f}%",
                            accent="violet",
                        ),
                        unsafe_allow_html=True,
                    )

                st.markdown("<br>", unsafe_allow_html=True)

                cg1, cg2 = st.columns(2)
                with cg1:
                    fig_c_wr = px.bar(
                        comp_df.sort_values(by="win_rate", ascending=False),
                        x="nick", y="win_rate",
                        title=f"Taxa de Vitória (%) dos Jogadores em {chosen_comp_map}",
                        color="win_rate", color_continuous_scale="Tealgrn", text="win_rate",
                        labels={"win_rate": "Win Rate (%)", "nick": "Jogador"},
                    )
                    fig_c_wr.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                    style_plotly_figure(fig_c_wr, yaxis_range=[0, 105], margin=dict(l=20, r=20, t=35, b=20))
                    st.plotly_chart(fig_c_wr, use_container_width=True)

                with cg2:
                    if has_m_kd:
                        kd_comp = comp_df[comp_df["kdr"].notnull()].sort_values(by="kdr", ascending=False)
                        fig_c_kd = px.bar(
                            kd_comp, x="nick", y="kdr",
                            title=f"K/D Ratio dos Jogadores em {chosen_comp_map}",
                            color="kdr", color_continuous_scale="Blues", text="kdr",
                            labels={"kdr": "K/D Ratio", "nick": "Jogador"},
                        )
                        fig_c_kd.update_traces(texttemplate="%{text:.2f}", textposition="outside")
                        style_plotly_figure(fig_c_kd, margin=dict(l=20, r=20, t=35, b=20))
                        st.plotly_chart(fig_c_kd, use_container_width=True)
                    else:
                        fig_c_vol = px.bar(
                            comp_df.sort_values(by="matches", ascending=False),
                            x="nick", y="matches",
                            title=f"Volume de Partidas dos Jogadores em {chosen_comp_map}",
                            color="matches", color_continuous_scale="Viridis", text="matches",
                            labels={"matches": "Partidas", "nick": "Jogador"},
                        )
                        fig_c_vol.update_traces(texttemplate="%{text}", textposition="outside")
                        style_plotly_figure(fig_c_vol, margin=dict(l=20, r=20, t=35, b=20))
                        st.plotly_chart(fig_c_vol, use_container_width=True)

                st.markdown(f"### 📋 Ranking dos Jogadores em **{chosen_comp_map}**")
                cols_c = ["nick", "matches", "wins", "losses", "win_rate", "kdr", "adr", "kills_per_match", "hs_percent"]
                tbl_c = comp_df[cols_c].copy()
                tbl_c["win_rate"] = tbl_c["win_rate"].apply(lambda v: f"{v:.1f}%")
                tbl_c["kdr"] = tbl_c["kdr"].apply(lambda v: f"{v:.2f}" if pd.notnull(v) else "-")
                tbl_c["adr"] = tbl_c["adr"].apply(lambda v: f"{v:.1f}" if pd.notnull(v) and v > 0 else "-")
                tbl_c["kills_per_match"] = tbl_c["kills_per_match"].apply(lambda v: f"{v:.1f}" if pd.notnull(v) and v > 0 else "-")
                tbl_c["hs_percent"] = tbl_c["hs_percent"].apply(lambda v: f"{v:.0f}%" if pd.notnull(v) and v > 0 else "-")

                st.dataframe(
                    tbl_c.rename(columns={
                        "nick": "Jogador",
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
