"""Cached database accessors and shared player mappings for the dashboard."""

import pandas as pd
import streamlit as st
from database import (
    CORE_PLAYERS,
    get_all_months as _db_get_all_months,
    get_core_players_stats as _db_get_core_players_stats,
    get_core_squad_totals as _db_get_core_squad_totals,
    get_player_history as _db_get_player_history,
    get_matches_by_month as _db_get_matches_by_month,
    get_telemetry_stats as _db_get_telemetry_stats,
    get_gc_advanced_squad_stats as _db_get_gc_advanced_squad_stats,
    get_gc_match_insights as _db_get_gc_match_insights,
    get_gc_match_scoreboard as _db_get_gc_match_scoreboard,
    get_leetify_profiles as _db_get_leetify_profiles,
    get_map_stats_by_player as _db_get_map_stats_by_player,
    get_squad_map_stats as _db_get_squad_map_stats,
)

PLAYER_NAME_TO_ID = {
    "KrannDy": 108698,
    "Aquarista": 87484,
    "Art": 108939,
    "Cherki": 540777,
    "Death": 318687,
    "Kinha": 108940,
    "mch": 89302,
    "The merdas": 2502581,
    "Coquinha": 2492447,
    "Allan Daniel": 2650509,
    "Daniel": 2734005,
}


@st.cache_data(ttl=600, show_spinner=False)
def get_all_months(*args, **kwargs):
    return _db_get_all_months(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_core_players_stats(*args, **kwargs):
    return _db_get_core_players_stats(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_core_squad_totals(*args, **kwargs):
    return _db_get_core_squad_totals(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_player_history(*args, **kwargs):
    return _db_get_player_history(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_matches_by_month(*args, **kwargs):
    return _db_get_matches_by_month(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_telemetry_stats(*args, **kwargs):
    return _db_get_telemetry_stats(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_gc_advanced_squad_stats(*args, **kwargs):
    return _db_get_gc_advanced_squad_stats(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_gc_match_scoreboard(*args, **kwargs):
    return _db_get_gc_match_scoreboard(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_gc_match_insights(*args, **kwargs):
    return _db_get_gc_match_insights(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_leetify_profiles(*args, **kwargs):
    return _db_get_leetify_profiles(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_map_stats_by_player(*args, **kwargs):
    return _db_get_map_stats_by_player(*args, **kwargs)


@st.cache_data(ttl=600, show_spinner=False)
def get_squad_map_stats(*args, **kwargs):
    return _db_get_squad_map_stats(*args, **kwargs)


def enrich_squad_per_match_metrics(squad_df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of squad_df enriched with per-match normalized averages."""
    df = squad_df.copy()
    m_denom = df["matches"].replace(0, 1)
    df["kills_per_match"] = (df["kills"] / m_denom).round(1)
    df["deaths_per_match"] = (df["deaths"] / m_denom).round(1)
    df["first_kills_per_match"] = (df["first_kills"] / m_denom).round(2)
    df["multi_kills_per_match"] = (df["multi_kills"] / m_denom).round(2)
    df["plants_per_match"] = (df["bomb_plants"] / m_denom).round(2)
    df["defuses_per_match"] = (df["bomb_defuses"] / m_denom).round(2)
    return df


def lookup_player_row(df: pd.DataFrame, nick: str) -> dict:
    """Safely extract a single player's row as a dict, or {} if absent."""
    if df is None or df.empty:
        return {}
    sub = df[df["nick"] == nick]
    if sub.empty:
        return {}
    return sub.iloc[0].to_dict()


__all__ = [
    "CORE_PLAYERS",
    "PLAYER_NAME_TO_ID",
    "enrich_squad_per_match_metrics",
    "get_all_months",
    "get_core_players_stats",
    "get_core_squad_totals",
    "get_gc_advanced_squad_stats",
    "get_gc_match_insights",
    "get_gc_match_scoreboard",
    "get_leetify_profiles",
    "get_map_stats_by_player",
    "get_matches_by_month",
    "get_player_history",
    "get_squad_map_stats",
    "get_telemetry_stats",
    "lookup_player_row",
]
