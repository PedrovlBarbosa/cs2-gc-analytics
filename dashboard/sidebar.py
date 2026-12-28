"""Sidebar rendering: filters first above the fold, primary sync CTA, and squad roster."""

import os
import time
from typing import Optional, Tuple
import streamlit as st

from dashboard.data_cache import CORE_PLAYERS, get_all_months
from ui_components import render_sidebar_brand, render_squad_pills

_PLATFORM_MAP = {
    "🌐 Todas": ("TODOS", "Todas as Plataformas (Geral)"),
    "🏅 GC": ("GC", "Gamers Club"),
    "🎯 Steam": ("STEAM", "Steam (Premier & MM)"),
}


def _clear_and_rerun(delay: float = 0.8) -> None:
    st.cache_data.clear()
    time.sleep(delay)
    st.rerun()


def render_sidebar() -> Tuple[str, str, Optional[str], str]:
    """Render sidebar controls and return (platform_filter, platform_tag, month_filter, period_label)."""
    with st.sidebar:
        st.markdown(
            render_sidebar_brand(
                title="Squad Analytics",
                subtitle="GC + Leetify Telemetry",
                squad_count=len(CORE_PLAYERS),
            ),
            unsafe_allow_html=True,
        )

        # 1. Filtros principais no topo (melhor UX: acesso imediato sem scroll)
        st.markdown("<div class='sidebar-section-label'>🎮 Plataforma</div>", unsafe_allow_html=True)
        plat_options = list(_PLATFORM_MAP.keys())
        if hasattr(st, "segmented_control"):
            selected_plat = st.segmented_control(
                "Plataforma",
                options=plat_options,
                default=plat_options[0],
                label_visibility="collapsed",
                key="sidebar_platform_seg",
            ) or plat_options[0]
        else:
            selected_plat = st.radio(
                "Plataforma",
                options=plat_options,
                index=0,
                horizontal=True,
                label_visibility="collapsed",
                key="sidebar_platform_radio",
            )
        platform_filter, platform_tag = _PLATFORM_MAP[selected_plat]

        st.markdown("<div class='sidebar-section-label'>🗓️ Período</div>", unsafe_allow_html=True)
        try:
            available_months = ["Todo o Histórico (Acumulado)"] + get_all_months(platform=platform_filter)
        except TypeError:
            available_months = ["Todo o Histórico (Acumulado)"] + get_all_months()

        selected_period = st.selectbox(
            "Selecione o Período:",
            options=available_months,
            index=0,
            label_visibility="collapsed",
        )
        month_filter = None if selected_period == "Todo o Histórico (Acumulado)" else selected_period
        period_label = "Todo o Histórico Consolidado" if not month_filter else f"Mês: {month_filter}"

        # 2. Ação principal de sincronização + opções avançadas recolhidas
        st.markdown("<div class='sidebar-section-label'>⚡ Sincronização</div>", unsafe_allow_html=True)
        has_local_config = os.path.exists("config.json")

        if st.button("⚡ Sincronizar Tudo (GC + Steam)", type="primary", use_container_width=True):
            with st.spinner("Sincronizando Gamers Club e Steam..."):
                try:
                    from sync_now import sync_recent
                    _, up_cnt, _ = sync_recent(auto_push=has_local_config, sync_steam=True)
                    if up_cnt > 0:
                        st.success(f"🔥 {up_cnt} nova(s) partida(s) adicionada(s)!")
                    else:
                        st.info("✅ Tudo 100% em dia!")
                    _clear_and_rerun()
                except Exception as e:
                    st.error(f"Erro na sincronização: {e}")

        with st.expander("⚙️ Opções de Sincronização"):
            col_s1, col_s2 = st.columns(2)
            with col_s1:
                if st.button("🔄 Só GC", use_container_width=True, help="Sincronizar apenas Gamers Club"):
                    with st.spinner("Buscando GC..."):
                        try:
                            from sync_now import sync_recent
                            _, up_cnt, _ = sync_recent(auto_push=has_local_config, sync_steam=False)
                            st.success(f"🔥 {up_cnt} novas na GC!") if up_cnt > 0 else st.info("✅ GC em dia!")
                            _clear_and_rerun()
                        except Exception as e:
                            st.error(f"Erro GC: {e}")
            with col_s2:
                if st.button("🎯 Só Steam", use_container_width=True, help="Sincronizar apenas Steam via Leetify"):
                    with st.spinner("Buscando Leetify..."):
                        try:
                            from leetify_collector import sync_steam_matches
                            saved = sync_steam_matches()
                            if saved > 0:
                                st.success(f"🎯 {saved} nova(s) Steam!")
                                if has_local_config:
                                    from sync_now import push_to_github
                                    push_to_github()
                            else:
                                st.info("✅ Steam em dia!")
                            _clear_and_rerun()
                        except Exception as e:
                            st.error(f"Erro Steam: {e}")

            if st.button("🏅 Enriquecer Stats GC", use_container_width=True, help="Busca Entries, Trades, Clutch e Mira detalhados"):
                with st.spinner("Enriquecendo partidas GC..."):
                    try:
                        from enrich_gc_stats import enrich_gc_matches
                        cnt = enrich_gc_matches(limit=50, verbose=False)
                        st.success(f"🔥 {cnt} enriquecida(s)!") if cnt > 0 else st.info("✅ Já completas!")
                        _clear_and_rerun()
                    except Exception as e:
                        st.error(f"Erro GC: {e}")

            if st.button("🧹 Limpar Cache Local", use_container_width=True, help="Força recarregamento imediato do banco"):
                _clear_and_rerun(delay=0.2)

        # 3. Core Squad compacto
        st.markdown(
            f"<div class='sidebar-section-label'>🏆 Core Squad ({len(CORE_PLAYERS)})</div>",
            unsafe_allow_html=True,
        )
        st.markdown(render_squad_pills(CORE_PLAYERS), unsafe_allow_html=True)

    return platform_filter, platform_tag, month_filter, period_label
