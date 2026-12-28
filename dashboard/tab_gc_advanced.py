"""Tab 3: Official Gamers Club Advanced Stats (Entries, Trades, Clutch, Solo, Utility, Aim, Profile, Round Swing)."""

from typing import Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics.gc_glossary import ARCHETYPE_TIERS, PLAYER_ARCHETYPES, format_player_archetype
from dashboard.data_cache import get_gc_advanced_squad_stats
from ui_components import render_leader_card, render_section_header
from ui_theme import style_plotly_figure

GC_ARCHETYPE_LABELS = {k: v["label"] for k, v in PLAYER_ARCHETYPES.items()}


def format_gc_archetype(key: Optional[str]) -> str:
    """Convert an official GC archetype key to a friendly PT-BR label."""
    info = format_player_archetype(key)
    return info["label"] if info["label"] else "-"


def render_tab_gc_advanced(month_filter: Optional[str], period_label: str) -> None:
    """Render the official Gamers Club advanced metrics tab."""
    st.markdown(
        render_section_header(
            title=f"Novas Estatísticas Oficiais da Gamers Club ({period_label})",
            subtitle="Métricas nativas da Gamers Club: Entries, Trades, Clutch, Utilitárias, Mira e Round Swing.",
            badge="GC Oficial",
        ),
        unsafe_allow_html=True,
    )

    try:
        gc_squad_df = get_gc_advanced_squad_stats(month=month_filter)
    except Exception:
        gc_squad_df = pd.DataFrame()

    if gc_squad_df.empty:
        st.info("ℹ️ Nenhuma partida recente com as novas estatísticas da Gamers Club encontrada para o período selecionado. Use o botão '🏅 Novas Stats GC' na barra lateral para sincronizar!")
        return

    v_entry = gc_squad_df[gc_squad_df["total_entry_duels"] >= 3] if (gc_squad_df["total_entry_duels"] >= 3).any() else gc_squad_df
    best_entry = v_entry.sort_values(by="entry_success_rate", ascending=False).iloc[0] if not v_entry.empty else None
    best_trader = gc_squad_df.sort_values(by="avg_trades_per_match", ascending=False).iloc[0] if "avg_trades_per_match" in gc_squad_df.columns else None
    v_clutch = gc_squad_df[gc_squad_df["total_clutches"] >= 2] if (gc_squad_df["total_clutches"] >= 2).any() else gc_squad_df
    best_clutch = v_clutch.sort_values(by="clutch_win_rate", ascending=False).iloc[0] if not v_clutch.empty else None
    best_util = gc_squad_df.sort_values(by="avg_util_damage", ascending=False).iloc[0] if "avg_util_damage" in gc_squad_df.columns else None
    best_aim = gc_squad_df.sort_values(by="avg_accuracy", ascending=False).iloc[0] if "avg_accuracy" in gc_squad_df.columns else None
    best_swing = (
        gc_squad_df.sort_values(by="avg_round_swing", ascending=False).iloc[0]
        if "avg_round_swing" in gc_squad_df.columns and (gc_squad_df["avg_round_swing"] != 0).any()
        else None
    )

    r1_c1, r1_c2, r1_c3 = st.columns(3)
    with r1_c1:
        if best_entry is not None:
            st.markdown(
                render_leader_card(
                    "🚪 Melhor Entry Fragger",
                    best_entry["nick"],
                    f"{best_entry['entry_success_rate']:.1f}%",
                    f"{int(best_entry['total_entry_won'])}/{int(best_entry['total_entry_duels'])} duelos • {best_entry['avg_entry_per_round']:.2f}/round",
                    accent="orange",
                ),
                unsafe_allow_html=True,
            )
    with r1_c2:
        if best_trader is not None:
            st.markdown(
                render_leader_card(
                    "🔄 Rei dos Trades",
                    best_trader["nick"],
                    f"{best_trader.get('avg_trades_per_match', 0):.1f}/jogo",
                    f"Taxa: {best_trader['avg_trade_rate']:.1f}% (Tempo: {best_trader['avg_trade_time']:.1f}s)",
                    accent="sky",
                ),
                unsafe_allow_html=True,
            )
    with r1_c3:
        if best_clutch is not None:
            st.markdown(
                render_leader_card(
                    "🏆 Rei do Clutch",
                    best_clutch["nick"],
                    f"{best_clutch['clutch_win_rate']:.0f}%",
                    f"Média: {best_clutch.get('avg_clutches_per_match', 0):.2f}/jogo ({int(best_clutch['total_clutches_won'])} vitórias)",
                    accent="emerald",
                ),
                unsafe_allow_html=True,
            )

    r2_c1, r2_c2, r2_c3 = st.columns(3)
    with r2_c1:
        if best_util is not None:
            st.markdown(
                render_leader_card(
                    "💣 Mestre Utilitário",
                    best_util["nick"],
                    f"{best_util['avg_util_damage']:.0f} dmg/j",
                    f"Média: {best_util.get('avg_enemies_flashed_per_match', 0):.1f} cegados/jogo",
                    accent="orange",
                ),
                unsafe_allow_html=True,
            )
    with r2_c2:
        if best_aim is not None:
            st.markdown(
                render_leader_card(
                    "🎯 Mira Mais Precisa",
                    best_aim["nick"],
                    f"{best_aim['avg_accuracy']:.1f}%",
                    f"Head Acc: {best_aim['avg_head_acc']:.1f}% • {best_aim['avg_kpr']:.2f} KPR",
                    accent="sky",
                ),
                unsafe_allow_html=True,
            )
    with r2_c3:
        if best_swing is not None:
            s_val = float(best_swing.get("avg_round_swing", 0.0) or 0.0) * 100.0
            s_tot = float(best_swing.get("total_round_swing", 0.0) or 0.0) * 100.0
            s_sign = "+" if s_val > 0 else ""
            t_sign = "+" if s_tot > 0 else ""
            st.markdown(
                render_leader_card(
                    "📈 Maior Round Swing",
                    best_swing["nick"],
                    f"{s_sign}{s_val:.1f}%",
                    f"Impacto médio/round (Acumulado: {t_sign}{s_tot:.1f}%)",
                    accent="violet",
                ),
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    sub_geral, sub_ent, sub_trd, sub_clt, sub_solo, sub_utl, sub_aim = st.tabs([
        "📊 GERAL",
        "🚪 OPENING",
        "🔄 TRADING",
        "🏆 CLOSING",
        "🥷 LURKING",
        "💣 UTILITY",
        "🎯 FRAGGING & SNIPING",
    ])

    with sub_geral:
        st.markdown("#### 📊 Scoreboard Consolidado da Gamers Club (GERAL)")
        g_cols = [
            "nick", "top_archetype_key", "analyzed_matches", "avg_gc_rating", "avg_round_swing",
            "total_kills", "total_assists", "total_deaths", "avg_adr", "avg_kdr", "avg_kast", "avg_rating_points",
        ]
        g_df = gc_squad_df[[c for c in g_cols if c in gc_squad_df.columns]].sort_values(by="avg_gc_rating", ascending=False).copy()
        if "top_archetype_key" in g_df.columns:
            g_df["top_archetype_key"] = g_df["top_archetype_key"].apply(format_gc_archetype)
        if "avg_round_swing" in g_df.columns:
            g_df["avg_round_swing"] = g_df["avg_round_swing"].apply(lambda v: f"{'+' if float(v or 0) > 0 else ''}{float(v or 0) * 100.0:.1f}%")
        if "avg_kast" in g_df.columns:
            g_df["avg_kast"] = g_df["avg_kast"].apply(lambda v: f"{float(v or 0):.1f}%" if pd.notnull(v) else "-")
        st.dataframe(g_df.rename(columns={
            "nick": "Jogador", "top_archetype_key": "Arquétipo", "analyzed_matches": "Jogos",
            "avg_gc_rating": "GC Rating", "avg_round_swing": "SWING",
            "total_kills": "K", "total_assists": "A", "total_deaths": "D",
            "avg_adr": "ADR", "avg_kdr": "KDR", "avg_kast": "KAST", "avg_rating_points": "RP Méd.",
        }).reset_index(drop=True), use_container_width=True)

        col_swg_gra, col_rad = st.columns([1.0, 1.0])
        with col_swg_gra:
            chart_df = gc_squad_df.sort_values(by="avg_round_swing", ascending=False).copy()
            chart_df["swing_pct"] = chart_df["avg_round_swing"].fillna(0) * 100.0
            chart_df["color_swing"] = chart_df["swing_pct"].apply(lambda v: "#10b981" if v >= 0 else "#ef4444")
            fig_swg = px.bar(
                chart_df, x="nick", y="swing_pct",
                title="Round Swing Médio por Jogador (%)",
                color="color_swing", color_discrete_map="identity",
                labels={"swing_pct": "Round Swing (%)", "nick": "Jogador"},
            )
            style_plotly_figure(fig_swg, margin=dict(l=20, r=20, t=35, b=20), showlegend=False)
            st.plotly_chart(fig_swg, use_container_width=True)
        with col_rad:
            prof_cols = [
                "avg_profile_opening", "avg_profile_trading", "avg_profile_closing",
                "avg_profile_sniping", "avg_profile_utility", "avg_profile_fragging", "avg_profile_solo",
            ]
            if all(c in gc_squad_df.columns for c in prof_cols) and (gc_squad_df["avg_profile_opening"].fillna(0) != 0).any():
                sel_prof = st.multiselect(
                    "Jogadores no Radar 7 Pilares GC:",
                    options=gc_squad_df["nick"].tolist(),
                    default=gc_squad_df["nick"].tolist()[:3],
                    key="gc_7pillar_multiselect",
                )
                if sel_prof:
                    labels_7 = ["Opening", "Trading", "Closing", "Sniping", "Utility", "Fragging", "Solo"]
                    rad_fig = go.Figure()
                    for pnick in sel_prof:
                        pr = gc_squad_df[gc_squad_df["nick"] == pnick].iloc[0]
                        vals = [float(pr.get(c, 0.0) or 0.0) for c in prof_cols]
                        rad_fig.add_trace(go.Scatterpolar(r=vals + [vals[0]], theta=labels_7 + [labels_7[0]], fill="toself", name=pnick))
                    style_plotly_figure(
                        rad_fig,
                        height=330,
                        polar=dict(radialaxis=dict(visible=True, range=[0, 1.8], color="#a1a1aa"), bgcolor="#18181b"),
                        margin=dict(l=35, r=35, t=25, b=25),
                    )
                    st.plotly_chart(rad_fig, use_container_width=True)

        with st.expander("ℹ️ Como funciona o GC Rating & Round Swing?"):
            st.markdown(
                "**Fórmula empírica calibrada em 1.394 registros do squad (`R² = 0.964`, erro médio `±0.036`):**\n\n"
                "`GC Rating ≈ 0.538 + 2.354 × Swing + 0.499 × KPR + 0.0018 × ADR`\n\n"
                "- **Round Swing (~43,5%):** variação média da probabilidade de vitória do time (`winProbABefore → winProbAAfter`) nos eventos em que você participou.\n"
                "- **KPR & Multi-Kills (~40,6%):** abates por round ponderados pelo contexto.\n"
                "- **ADR (~12,7%) & Economia (~3,2%):** dano médio por round (cap 100/inimigo) + ajuste econômico (`ratingNormalization`)."
            )

        with st.expander("📖 Guia de Badges & Arquétipos da GC"):
            legacy_skip = {"clutch_king", "support", "sniper", "lurker", "trader", "wall", "carry", "fragger", "flash_master"}
            for tier_key in ("mvp", "prestige", "solid", "fun"):
                tier_info = ARCHETYPE_TIERS[tier_key]
                items = [v for k, v in PLAYER_ARCHETYPES.items() if v["tier"] == tier_key and k not in legacy_skip]
                st.markdown(f"**{tier_info['label']}** — *{tier_info['desc']}*")
                st.markdown("\n".join([f"- **{it['label']}**: {it['desc']}" for it in items]))

    with sub_ent:
        st.markdown("#### 🚪 Duelos de Abertura de Round (Entries)")
        col_ent_tbl, col_ent_gra = st.columns([1.15, 0.85])
        sorted_ent = gc_squad_df.sort_values(by=["entry_success_rate", "total_entry_won"], ascending=[False, False])
        with col_ent_tbl:
            e_cols = ["nick", "analyzed_matches", "total_entry_duels", "total_entry_won", "total_entry_lost", "entry_success_rate", "entry_ct_rate", "entry_t_rate", "opening_conversion_rate", "avg_entry_per_round"]
            e_df = sorted_ent[[c for c in e_cols if c in sorted_ent.columns]].copy()
            rename_e = {
                "nick": "Jogador", "analyzed_matches": "Jogos", "total_entry_duels": "Duelos",
                "total_entry_won": "Venc.", "total_entry_lost": "Perd.",
                "entry_success_rate": "Sucesso (%)", "entry_ct_rate": "CT (%)",
                "entry_t_rate": "TR (%)", "opening_conversion_rate": "Conv. Pós-Entry (%)",
                "avg_entry_per_round": "Abert./Round",
            }
            for pct_col in ("entry_success_rate", "entry_ct_rate", "entry_t_rate", "opening_conversion_rate"):
                if pct_col in e_df.columns:
                    e_df[pct_col] = e_df[pct_col].apply(lambda v: f"{v:.1f}%" if pd.notnull(v) else "-")
            st.dataframe(e_df.rename(columns=rename_e).reset_index(drop=True), use_container_width=True)
        with col_ent_gra:
            fig_e_df = gc_squad_df.sort_values(by=["total_entry_won", "total_entry_duels"], ascending=[False, False])
            fig_e = px.bar(
                fig_e_df, x="nick", y=["total_entry_won", "total_entry_lost"],
                title="Duelos de Abertura: Vencidos vs Perdidos (Ordenado por Vencidos)",
                color_discrete_map={"total_entry_won": "#10b981", "total_entry_lost": "#ef4444"},
                barmode="stack", labels={"value": "Duelos", "nick": "Jogador", "variable": "Resultado"},
            )
            style_plotly_figure(fig_e, margin=dict(l=20, r=20, t=35, b=20))
            st.plotly_chart(fig_e, use_container_width=True)

    with sub_trd:
        st.markdown("#### 🔄 Eficiência e Velocidade de Trade (Vingar Parceiro)")
        col_trd_tbl, col_trd_gra = st.columns([1.15, 0.85])
        sorted_trd = gc_squad_df.sort_values(by=["avg_trades_per_match", "avg_trade_rate"], ascending=[False, False])
        with col_trd_tbl:
            t_cols = ["nick", "analyzed_matches", "avg_trades_per_match", "avg_trade_rate", "avg_trade_time", "total_trades_ct", "total_trades_t", "total_untraded_deaths", "total_trades_made", "total_traded_deaths"]
            t_df = sorted_trd[[c for c in t_cols if c in sorted_trd.columns]].copy()
            rename_t = {
                "nick": "Jogador", "analyzed_matches": "Jogos", "avg_trades_per_match": "Trades/Jogo",
                "avg_trade_rate": "Taxa Troca (%)", "avg_trade_time": "Tempo Médio (s)",
                "total_trades_ct": "Trades CT", "total_trades_t": "Trades TR",
                "total_untraded_deaths": "Sem Troca", "total_trades_made": "Trades Total",
                "total_traded_deaths": "Mortes Trocadas",
            }
            if "avg_trade_rate" in t_df.columns:
                t_df["avg_trade_rate"] = t_df["avg_trade_rate"].apply(lambda v: f"{v:.1f}%" if pd.notnull(v) else "-")
            if "avg_trade_time" in t_df.columns:
                t_df["avg_trade_time"] = t_df["avg_trade_time"].apply(lambda v: f"{v:.1f}s" if pd.notnull(v) else "-")
            st.dataframe(t_df.rename(columns=rename_t).reset_index(drop=True), use_container_width=True)
        with col_trd_gra:
            fig_t = px.bar(
                gc_squad_df.sort_values(by="avg_trades_per_match", ascending=False),
                x="nick", y="avg_trades_per_match",
                title="Média de Trades Feitos por Jogo (Maior é Melhor)",
                color="avg_trades_per_match", color_continuous_scale="Viridis", text="avg_trades_per_match",
            )
            fig_t.update_traces(texttemplate="%{text:.1f} / j", textposition="outside")
            style_plotly_figure(fig_t, margin=dict(l=20, r=20, t=35, b=20))
            st.plotly_chart(fig_t, use_container_width=True)

    with sub_clt:
        st.markdown("#### 🏆 Desempenho em Situações de Clutch")
        col_clt_tbl, col_clt_gra = st.columns([1.1, 0.9])
        sorted_clt = gc_squad_df.sort_values(by=["clutch_win_rate", "total_clutches_won"], ascending=[False, False])
        with col_clt_tbl:
            c_df = sorted_clt[["nick", "analyzed_matches", "total_clutches", "total_clutches_won", "avg_clutches_per_match", "clutch_win_rate", "total_1v1_won", "total_1v1_played", "total_1vn_won", "total_1vn_played"]].copy()
            c_df["1v1 (Venc/Total)"] = c_df.apply(lambda r: f"{int(r['total_1v1_won'])}/{int(r['total_1v1_played'])}", axis=1)
            c_df["1vN (Venc/Total)"] = c_df.apply(lambda r: f"{int(r['total_1vn_won'])}/{int(r['total_1vn_played'])}", axis=1)
            c_df = c_df[["nick", "analyzed_matches", "clutch_win_rate", "avg_clutches_per_match", "total_clutches_won", "total_clutches", "1v1 (Venc/Total)", "1vN (Venc/Total)"]]
            c_df.columns = ["Jogador", "Jogos", "Aproveitamento (%)", "Clutches/Jogo", "Vencidos", "Situações", "1v1 (Venc/Total)", "1vN (Venc/Total)"]
            c_df["Aproveitamento (%)"] = c_df["Aproveitamento (%)"].apply(lambda v: f"{v:.1f}%")
            st.dataframe(c_df.reset_index(drop=True), use_container_width=True)
        with col_clt_gra:
            fig_c = px.bar(
                gc_squad_df.sort_values(by="clutch_win_rate", ascending=False),
                x="nick", y="clutch_win_rate",
                title="Taxa de Aproveitamento em Clutches (%) - Maior é Melhor",
                color="clutch_win_rate", color_continuous_scale="Tealgrn", text="clutch_win_rate",
            )
            fig_c.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            style_plotly_figure(fig_c, margin=dict(l=20, r=20, t=35, b=20))
            st.plotly_chart(fig_c, use_container_width=True)

    with sub_solo:
        st.markdown("#### 🥷 Jogo Solo & Lurking (Isolamento por Lado)")
        st.caption("Mede quanto tempo o jogador atua isolado dos companheiros nos lados TR e CT, além dos abates solo.")
        has_solo = "avg_solo_isolated_t" in gc_squad_df.columns and (gc_squad_df["avg_solo_isolated_t"].fillna(0) > 0).any()
        if not has_solo:
            st.info("Rode `python enrich_gc_stats.py --refresh-incomplete` para preencher os dados de Solo/Lurk das partidas antigas.")
        else:
            col_s_tbl, col_s_gra = st.columns([1.05, 0.95])
            s_sorted = gc_squad_df.sort_values(by=["total_solo_kills", "avg_solo_isolated_t"], ascending=[False, False])
            with col_s_tbl:
                s_cols = ["nick", "analyzed_matches", "avg_solo_isolated_t", "avg_solo_isolated_ct", "total_solo_kills", "avg_solo_kpr"]
                s_df = s_sorted[[c for c in s_cols if c in s_sorted.columns]].copy()
                if "avg_solo_isolated_t" in s_df.columns:
                    s_df["avg_solo_isolated_t"] = s_df["avg_solo_isolated_t"].apply(lambda v: f"{v:.1f}%" if pd.notnull(v) else "-")
                if "avg_solo_isolated_ct" in s_df.columns:
                    s_df["avg_solo_isolated_ct"] = s_df["avg_solo_isolated_ct"].apply(lambda v: f"{v:.1f}%" if pd.notnull(v) else "-")
                st.dataframe(s_df.rename(columns={
                    "nick": "Jogador", "analyzed_matches": "Jogos",
                    "avg_solo_isolated_t": "Isolado TR (%)", "avg_solo_isolated_ct": "Isolado CT (%)",
                    "total_solo_kills": "Solo Kills", "avg_solo_kpr": "Solo KPR",
                }).reset_index(drop=True), use_container_width=True)
            with col_s_gra:
                fig_s = px.bar(
                    s_sorted, x="nick", y=["avg_solo_isolated_t", "avg_solo_isolated_ct"],
                    barmode="group", title="% Isolado por Lado (TR vs CT)",
                    color_discrete_map={"avg_solo_isolated_t": "#f97316", "avg_solo_isolated_ct": "#38bdf8"},
                    labels={"value": "Isolamento (%)", "nick": "Jogador", "variable": "Lado"},
                )
                style_plotly_figure(fig_s, margin=dict(l=20, r=20, t=35, b=20))
                st.plotly_chart(fig_s, use_container_width=True)

    with sub_utl:
        st.markdown("#### 💣 Utilitárias, Granadas e Assistências com Flash")
        col_utl_tbl, col_utl_gra = st.columns([1.15, 0.85])
        sorted_utl = gc_squad_df.sort_values(by=["avg_util_damage", "total_util_damage"], ascending=[False, False])
        with col_utl_tbl:
            u_cols = [
                "nick", "analyzed_matches", "avg_util_damage", "avg_damage_per_grenade",
                "avg_enemies_flashed_per_match", "avg_allies_flashed_per_match",
                "total_flashes_thrown", "total_smokes_thrown", "total_util_damage", "total_flash_assists",
            ]
            u_df = sorted_utl[[c for c in u_cols if c in sorted_utl.columns]].copy()
            rename_u = {
                "nick": "Jogador", "analyzed_matches": "Jogos", "avg_util_damage": "Dano/Jogo",
                "avg_damage_per_grenade": "Dano/Gran.", "avg_enemies_flashed_per_match": "Inim. Ceg./J",
                "avg_allies_flashed_per_match": "Aliad. Ceg./J", "total_flashes_thrown": "Flashes",
                "total_smokes_thrown": "Smokes", "total_util_damage": "Dano Total", "total_flash_assists": "Flash Ast.",
            }
            st.dataframe(u_df.rename(columns=rename_u).reset_index(drop=True), use_container_width=True)
        with col_utl_gra:
            fig_u = px.bar(
                gc_squad_df.sort_values(by="avg_util_damage", ascending=False),
                x="nick", y="avg_util_damage",
                title="Dano Médio de Utilitária por Partida (dmg / jogo)",
                color="avg_util_damage", color_continuous_scale="Sunset", text="avg_util_damage",
            )
            fig_u.update_traces(texttemplate="%{text:.0f} dmg", textposition="outside")
            style_plotly_figure(fig_u, margin=dict(l=20, r=20, t=35, b=20))
            st.plotly_chart(fig_u, use_container_width=True)

    with sub_aim:
        st.markdown("#### 🎯 Precisão de Mira, Hitboxes Reais e Multi-Kills")
        col_aim_tbl, col_aim_gra = st.columns([1.1, 0.9])
        sorted_aim = gc_squad_df.sort_values(by=["avg_accuracy", "avg_head_acc"], ascending=[False, False])
        with col_aim_tbl:
            a_cols = ["nick", "avg_accuracy", "avg_hs_rate", "avg_head_acc", "avg_kpr", "avg_survival_rate", "total_2k", "total_3k", "total_4k", "total_5k", "avg_gc_rating"]
            a_df = sorted_aim[[c for c in a_cols if c in sorted_aim.columns]].copy()
            for pc in ("avg_accuracy", "avg_hs_rate", "avg_head_acc", "avg_survival_rate"):
                if pc in a_df.columns:
                    a_df[pc] = a_df[pc].apply(lambda v: f"{v:.1f}%" if pd.notnull(v) else "-")
            st.dataframe(a_df.rename(columns={
                "nick": "Jogador", "avg_accuracy": "Precisão", "avg_hs_rate": "HS%",
                "avg_head_acc": "Head Acc", "avg_kpr": "KPR", "avg_survival_rate": "Sobrev.%",
                "total_2k": "2K", "total_3k": "3K", "total_4k": "4K", "total_5k": "ACE", "avg_gc_rating": "GC Rating",
            }).reset_index(drop=True), use_container_width=True)
        with col_aim_gra:
            fig_a_df = gc_squad_df.sort_values(by=["avg_accuracy", "avg_head_acc"], ascending=[False, False])
            fig_a = px.bar(
                fig_a_df, x="nick", y=["avg_accuracy", "avg_head_acc"],
                title="Precisão Geral (%) vs Head Accuracy (%) - Ordenado por Precisão",
                color_discrete_map={"avg_accuracy": "#38bdf8", "avg_head_acc": "#ec4899"},
                barmode="group", labels={"value": "Porcentagem (%)", "nick": "Jogador", "variable": "Métrica"},
            )
            style_plotly_figure(fig_a, margin=dict(l=20, r=20, t=35, b=20))
            st.plotly_chart(fig_a, use_container_width=True)

        hit_cols = ["total_hit_head", "total_hit_chest", "total_hit_stomach", "total_hit_arms", "total_hit_legs"]
        if all(c in gc_squad_df.columns for c in hit_cols) and gc_squad_df["total_hit_chest"].fillna(0).sum() > 0:
            st.markdown("##### 🧍 Hitbox Anatômica Real (Tiro a Tiro GC)")
            hb_rows = []
            for _, r in gc_squad_df.iterrows():
                tot_h = sum(int(r[c] or 0) for c in hit_cols)
                if tot_h <= 0:
                    continue
                hb_rows.append({
                    "Jogador": r["nick"],
                    "Tiros": int(r.get("total_aim_shots", 0) or 0),
                    "Acertos": tot_h,
                    "Cabeça (%)": f"{int(r['total_hit_head'] or 0) / tot_h * 100:.1f}%",
                    "Peito (%)": f"{int(r['total_hit_chest'] or 0) / tot_h * 100:.1f}%",
                    "Abdômen (%)": f"{int(r['total_hit_stomach'] or 0) / tot_h * 100:.1f}%",
                    "Braços (%)": f"{int(r['total_hit_arms'] or 0) / tot_h * 100:.1f}%",
                    "Pernas (%)": f"{int(r['total_hit_legs'] or 0) / tot_h * 100:.1f}%",
                })
            if hb_rows:
                st.dataframe(pd.DataFrame(hb_rows), use_container_width=True)
