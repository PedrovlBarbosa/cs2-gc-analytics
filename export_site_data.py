"""Export precomputed Squad Analytics slices from SQLite to static JSON for Astro."""

from datetime import datetime, timezone
import gzip
import json
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from analytics.gc_glossary import get_glossary_payload
from analytics.gc_levels import (
    GC_LEVEL_THRESHOLDS,
    compute_level_progress,
    get_gc_level_tier,
    infer_level_from_points,
    resolve_current_gc_level,
)
from analytics.metrics import (
    calculate_hitbox_distribution,
    classify_map_tier,
    compute_performance_pillars,
    compute_recent_form,
)
from database import (
    CORE_PLAYERS,
    get_all_gc_match_insights,
    get_all_months,
    get_all_players,
    get_core_players_stats,
    get_core_squad_totals,
    get_gc_advanced_squad_stats,
    get_gc_levels_snapshot,
    get_gc_squad_scoreboards_map,
    get_leetify_profiles,
    get_matches_by_month,
    get_player_history,
    get_squad_map_stats,
    get_telemetry_stats,
)

PLATFORMS: Tuple[str, ...] = ("TODOS", "GC", "STEAM")
PLAYER_EXPORT_FIELDS: Tuple[str, ...] = (
    "nick",
    "player_id",
    "level",
    "matches",
    "wins",
    "loss",
    "win_rate",
    "kills",
    "deaths",
    "kdr",
    "adr",
    "hs_percent",
    "kast_percent",
    "first_kills",
    "multi_kills",
    "bomb_plants",
    "bomb_defuses",
)


def sanitize_for_json(obj: Any) -> Any:
    """Recursively convert NaN/Inf floats and numpy/pandas scalars into JSON-safe Python types."""
    if obj is None:
        return None
    if isinstance(obj, dict):
        return {str(k): sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_for_json(item) for item in obj]
    if hasattr(obj, "item") and callable(obj.item):
        return sanitize_for_json(obj.item())
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, int):
        return obj
    if isinstance(obj, float):
        return 0.0 if (math.isnan(obj) or math.isinf(obj)) else obj
    if pd.isna(obj):
        return None
    return obj


def _mean_dict(df: Optional[pd.DataFrame]) -> Dict[str, float]:
    if df is None or df.empty:
        return {}
    num_cols = df.select_dtypes(include="number").columns
    return {col: float(df[col].mean()) for col in num_cols if not pd.isna(df[col].mean())}


def _safe_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        num = float(value)
        return default if (math.isnan(num) or math.isinf(num)) else num
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    if value is None:
        return default
    try:
        num = float(value)
        if math.isnan(num) or math.isinf(num):
            return default
        return int(num)
    except (TypeError, ValueError):
        return default


def _serialize_players(squad_df: Optional[pd.DataFrame]) -> List[Dict[str, Any]]:
    if squad_df is None or squad_df.empty:
        return []

    records: List[Dict[str, Any]] = []
    for _, row in squad_df.iterrows():
        player = {field: row.get(field) for field in PLAYER_EXPORT_FIELDS if field in squad_df.columns}
        records.append(sanitize_for_json(player))

    records.sort(key=lambda item: (_safe_float(item.get("adr")), _safe_float(item.get("kdr"))), reverse=True)
    return records


def build_squad_slice(
    squad_totals: Dict[str, Any],
    squad_df: Optional[pd.DataFrame],
    recent_matches_df: Optional[pd.DataFrame],
    gc_adv_df: Optional[pd.DataFrame],
    telemetry_df: Optional[pd.DataFrame],
) -> Dict[str, Any]:
    """Assemble one precomputed Tab 1 Squad slice ready for JSON serialization."""
    u_matches = _safe_int(squad_totals.get("unique_matches", squad_totals.get("total_matches", 0)))
    u_wins = _safe_int(squad_totals.get("unique_wins", squad_totals.get("total_wins", 0)))
    u_loss = _safe_int(squad_totals.get("unique_loss", squad_totals.get("total_loss", 0)))
    u_wr = round(_safe_float(squad_totals.get("unique_win_rate", squad_totals.get("win_rate", 0.0))), 1)
    tot_part = _safe_int(squad_totals.get("total_participations", u_matches))
    tot_kills = _safe_int(squad_totals.get("total_kills", 0))
    s_kdr = round(_safe_float(squad_totals.get("kdr", 0.0)), 2)
    s_adr = round(_safe_float(squad_totals.get("adr", 0.0)), 1)
    s_first = _safe_int(squad_totals.get("first_kills", 0))
    s_multi = _safe_int(squad_totals.get("multi_kills", 0))
    s_plants = _safe_int(squad_totals.get("bomb_plants", 0))
    s_defuses = _safe_int(squad_totals.get("bomb_defuses", 0))

    u_denom = max(1, u_matches)
    totals = {
        "unique_matches": u_matches,
        "unique_wins": u_wins,
        "unique_loss": u_loss,
        "unique_win_rate": u_wr,
        "total_participations": tot_part,
        "total_kills": tot_kills,
        "kdr": s_kdr,
        "adr": s_adr,
        "first_kills": s_first,
        "multi_kills": s_multi,
        "bomb_plants": s_plants,
        "bomb_defuses": s_defuses,
        "avg_kpm": round(tot_kills / u_denom, 1),
        "avg_fk": round(s_first / u_denom, 1),
        "avg_mk": round(s_multi / u_denom, 1),
        "avg_plants": round(s_plants / u_denom, 1),
        "avg_defuses": round(s_defuses / u_denom, 1),
    }

    if recent_matches_df is not None and not recent_matches_df.empty:
        unique_wins = recent_matches_df.drop_duplicates(subset=["match_id"])["win"].tolist()
    else:
        unique_wins = []
    recent_form = compute_recent_form(unique_wins, limit=10)

    has_df = squad_df is not None and not squad_df.empty
    mean_hs = float(squad_df["hs_percent"].mean()) if has_df and "hs_percent" in squad_df.columns else 0.0
    mean_kast = float(squad_df["kast_percent"].mean()) if has_df and "kast_percent" in squad_df.columns else 0.0
    squad_base_avg = {
        "matches": u_denom,
        "win_rate": u_wr,
        "kdr": s_kdr,
        "adr": s_adr,
        "hs_percent": _safe_float(mean_hs),
        "kast_percent": _safe_float(mean_kast),
        "first_kills": s_first,
        "multi_kills": s_multi,
    }
    pillars = compute_performance_pillars(
        squad_base_avg,
        gc_adv=_mean_dict(gc_adv_df),
        telemetry=_mean_dict(telemetry_df),
    )

    hitbox_input = {**squad_totals, "hs_percent": squad_base_avg["hs_percent"]}
    h_pct, c_pct, s_pct, a_pct, l_pct, tot_hits, is_real = calculate_hitbox_distribution(
        hitbox_input,
        gc_advanced_df=gc_adv_df,
    )
    hitbox = {
        "head": h_pct,
        "chest": c_pct,
        "stomach": s_pct,
        "arms": a_pct,
        "legs": l_pct,
        "totalHits": _safe_int(tot_hits),
        "isReal": bool(is_real),
    }

    return sanitize_for_json(
        {
            "totals": totals,
            "recentForm": recent_form,
            "pillars": pillars,
            "hitbox": hitbox,
            "players": _serialize_players(squad_df),
        }
    )


def _fetch_slice_for_period(platform: str, month: Optional[str]) -> Optional[Dict[str, Any]]:
    try:
        squad_df = get_core_players_stats(month=month, platform=platform)
        squad_totals = get_core_squad_totals(month=month, platform=platform)
    except TypeError:
        squad_df = get_core_players_stats(month=month)
        squad_totals = get_core_squad_totals(month=month)

    if squad_df is None or squad_df.empty or not squad_totals:
        return None

    try:
        recent_matches_df = get_matches_by_month(month, None, platform=platform)
    except TypeError:
        recent_matches_df = get_matches_by_month(month, None)

    try:
        gc_adv_df = get_gc_advanced_squad_stats(month=month) if platform != "STEAM" else pd.DataFrame()
    except Exception:
        gc_adv_df = pd.DataFrame()

    try:
        telemetry_df = get_telemetry_stats(month=month, platform=platform)
    except Exception:
        telemetry_df = pd.DataFrame()

    return build_squad_slice(squad_totals, squad_df, recent_matches_df, gc_adv_df, telemetry_df)


def export_poc_data(output_path: str = "web/src/data/squad-poc.json") -> Dict[str, Any]:
    """Export all platform/month Squad overview slices from gc_stats.db into a static JSON file."""
    months_by_platform: Dict[str, List[str]] = {}
    slices: Dict[str, Dict[str, Any]] = {}

    for platform in PLATFORMS:
        try:
            months = list(get_all_months(platform=platform))
        except TypeError:
            months = list(get_all_months())
        months_by_platform[platform] = months

        all_slice = _fetch_slice_for_period(platform, None)
        if all_slice is not None:
            slices[f"{platform}::ALL"] = all_slice

        for month in months:
            month_slice = _fetch_slice_for_period(platform, month)
            if month_slice is not None:
                slices[f"{platform}::{month}"] = month_slice

    payload = sanitize_for_json(
        {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "corePlayers": list(CORE_PLAYERS),
            "platforms": list(PLATFORMS),
            "monthsByPlatform": months_by_platform,
            "slices": slices,
        }
    )

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    out_file.write_text(serialized, encoding="utf-8")
    return payload


def build_maps_slice(squad_maps_df: Optional[pd.DataFrame]) -> List[Dict[str, Any]]:
    """Convert squad_maps_df into a tier-classified list sorted by matches descending."""
    if squad_maps_df is None or squad_maps_df.empty:
        return []

    rows: List[Dict[str, Any]] = []
    for _, row in squad_maps_df.iterrows():
        matches = _safe_int(row.get("matches"))
        wins = _safe_int(row.get("wins"))
        losses = _safe_int(row.get("losses"))
        wr = round(_safe_float(row.get("win_rate")), 1)
        kills = _safe_int(row.get("kills"))
        deaths = _safe_int(row.get("deaths"))
        kdr = round(_safe_float(row.get("kdr")), 2)
        adr = round(_safe_float(row.get("adr")), 1)
        rows.append(
            sanitize_for_json(
                {
                    "map": str(row.get("map") or "Unknown"),
                    "matches": matches,
                    "wins": wins,
                    "losses": losses,
                    "win_rate": wr,
                    "kills": kills,
                    "deaths": deaths,
                    "kdr": kdr,
                    "adr": adr,
                    "tier": classify_map_tier(wr, matches),
                }
            )
        )

    rows.sort(key=lambda item: (item["matches"], item["win_rate"]), reverse=True)
    return rows


def export_maps_data(output_path: str = "web/src/data/maps.json") -> Dict[str, Any]:
    """Export map pool statistics across platforms and months."""
    months_by_platform: Dict[str, List[str]] = {}
    slices: Dict[str, List[Dict[str, Any]]] = {}

    for platform in PLATFORMS:
        try:
            months = list(get_all_months(platform=platform))
        except TypeError:
            months = list(get_all_months())
        months_by_platform[platform] = months

        try:
            all_df = get_squad_map_stats(month=None, platform=platform)
        except TypeError:
            all_df = get_squad_map_stats(month=None)
        slices[f"{platform}::ALL"] = build_maps_slice(all_df)

        for month in months:
            try:
                m_df = get_squad_map_stats(month=month, platform=platform)
            except TypeError:
                m_df = get_squad_map_stats(month=month)
            m_slice = build_maps_slice(m_df)
            if m_slice:
                slices[f"{platform}::{month}"] = m_slice

    def _safe_json_list(raw_val: Any) -> List[Any]:
        if isinstance(raw_val, list):
            return raw_val
        if isinstance(raw_val, str) and raw_val.strip():
            try:
                parsed = json.loads(raw_val)
                return parsed if isinstance(parsed, list) else []
            except (ValueError, TypeError):
                return []
        return []

    steam_to_nick: Dict[str, str] = {}
    try:
        all_p_df = get_all_players()
        if all_p_df is not None and not all_p_df.empty and "steam_id" in all_p_df.columns:
            for _, prow in all_p_df.iterrows():
                sid = str(prow.get("steam_id") or "").strip()
                if sid:
                    steam_to_nick[sid] = str(prow.get("nick") or "")
    except Exception:
        steam_to_nick = {}

    profiles_list: List[Dict[str, Any]] = []
    try:
        prof_df = get_leetify_profiles()
        if prof_df is not None and not prof_df.empty:
            for _, row in prof_df.iterrows():
                comp_raw = _safe_json_list(row.get("competitive_ranks_json"))
                comp_ranks = sorted(
                    [
                        {"map_name": str(r.get("map_name") or ""), "rank": _safe_int(r.get("rank"))}
                        for r in comp_raw
                        if isinstance(r, dict) and _safe_int(r.get("rank")) > 0
                    ],
                    key=lambda item: item["rank"],
                    reverse=True,
                )
                bans_list = _safe_json_list(row.get("bans_json"))
                tm_raw = _safe_json_list(row.get("recent_teammates_json"))
                teammates = [
                    {
                        "steam64_id": str(tm.get("steam64_id") or ""),
                        "nick": steam_to_nick.get(str(tm.get("steam64_id") or ""), ""),
                        "recent_matches_count": _safe_int(tm.get("recent_matches_count")),
                    }
                    for tm in tm_raw
                    if isinstance(tm, dict)
                ]
                rm_raw = _safe_json_list(row.get("recent_matches_json"))
                premier_history = sorted(
                    [
                        {
                            "date": str(rm.get("finished_at") or "")[:10],
                            "finished_at": str(rm.get("finished_at") or ""),
                            "rank": _safe_int(rm.get("rank")),
                            "map": str(rm.get("map_name") or ""),
                            "outcome": str(rm.get("outcome") or ""),
                        }
                        for rm in rm_raw
                        if isinstance(rm, dict)
                        and str(rm.get("rank_type") or "").lower() == "premier"
                        and _safe_int(rm.get("rank")) > 0
                    ],
                    key=lambda item: item["finished_at"],
                )
                profiles_list.append(
                    sanitize_for_json(
                        {
                            "nick": str(row.get("nick") or ""),
                            "player_id": _safe_int(row.get("player_id")),
                            "winrate": round(_safe_float(row.get("winrate")), 1),
                            "total_matches": _safe_int(row.get("total_matches")),
                            "rank_leetify": round(_safe_float(row.get("rank_leetify")), 2),
                            "rank_premier": _safe_int(row.get("rank_premier")),
                            "rank_faceit": _safe_int(row.get("rank_faceit")),
                            "rank_faceit_elo": _safe_int(row.get("rank_faceit_elo")),
                            "rank_wingman": _safe_int(row.get("rank_wingman")),
                            "competitive_ranks": comp_ranks,
                            "rating_aim": round(_safe_float(row.get("rating_aim")), 1),
                            "rating_positioning": round(_safe_float(row.get("rating_positioning")), 1),
                            "rating_utility": round(_safe_float(row.get("rating_utility")), 1),
                            "rating_clutch": round(_safe_float(row.get("rating_clutch")), 4),
                            "rating_opening": round(_safe_float(row.get("rating_opening")), 4),
                            "rating_ct_leetify": round(_safe_float(row.get("rating_ct_leetify")), 2),
                            "rating_t_leetify": round(_safe_float(row.get("rating_t_leetify")), 2),
                            "stat_ct_opening_duel": round(_safe_float(row.get("stat_ct_opening_duel")), 1),
                            "stat_t_opening_duel": round(_safe_float(row.get("stat_t_opening_duel")), 1),
                            "stat_ct_opening_aggression": round(_safe_float(row.get("stat_ct_opening_aggression")), 1),
                            "stat_t_opening_aggression": round(_safe_float(row.get("stat_t_opening_aggression")), 1),
                            "stat_accuracy_enemy_spotted": round(_safe_float(row.get("stat_accuracy_enemy_spotted")), 1),
                            "stat_reaction_time_ms": round(_safe_float(row.get("stat_reaction_time_ms")), 0),
                            "stat_counter_strafe": round(_safe_float(row.get("stat_counter_strafe")), 1),
                            "stat_preaim": round(_safe_float(row.get("stat_preaim")), 1),
                            "stat_spray_accuracy": round(_safe_float(row.get("stat_spray_accuracy")), 1),
                            "stat_trade_kills_pct": round(_safe_float(row.get("stat_trade_kills_pct")), 1),
                            "stat_traded_deaths_pct": round(_safe_float(row.get("stat_traded_deaths_pct")), 1),
                            "stat_flash_foe_avg_duration": round(_safe_float(row.get("stat_flash_foe_avg_duration")), 2),
                            "stat_flash_leading_to_kill": round(_safe_float(row.get("stat_flash_leading_to_kill")), 2),
                            "stat_he_foes_damage_avg": round(_safe_float(row.get("stat_he_foes_damage_avg")), 1),
                            "stat_he_friends_damage_avg": round(_safe_float(row.get("stat_he_friends_damage_avg")), 1),
                            "stat_utility_on_death_avg": round(_safe_float(row.get("stat_utility_on_death_avg")), 1),
                            "bans": bans_list,
                            "recent_teammates": teammates,
                            "premier_history": premier_history,
                        }
                    )
                )
    except Exception:
        profiles_list = []

    payload = sanitize_for_json(
        {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "platforms": list(PLATFORMS),
            "monthsByPlatform": months_by_platform,
            "slices": slices,
            "profiles": profiles_list,
        }
    )

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


def _serialize_history(hist_df: Optional[pd.DataFrame]) -> List[Dict[str, Any]]:
    if hist_df is None or hist_df.empty:
        return []

    records: List[Dict[str, Any]] = []
    for _, row in hist_df.iterrows():
        records.append(
            sanitize_for_json(
                {
                    "month": str(row.get("month") or ""),
                    "matches": _safe_int(row.get("matches")),
                    "wins": _safe_int(row.get("wins")),
                    "loss": _safe_int(row.get("loss")),
                    "win_rate": round(_safe_float(row.get("win_rate")), 1),
                    "kdr": round(_safe_float(row.get("kdr")), 2),
                    "adr": round(_safe_float(row.get("adr")), 1),
                    "kills": _safe_int(row.get("kills")),
                    "deaths": _safe_int(row.get("deaths")),
                    "hs_percent": round(_safe_float(row.get("hs_percent")), 1),
                    "kast_percent": round(_safe_float(row.get("kast_percent")), 1),
                }
            )
        )
    records.sort(key=lambda item: item["month"])
    return records


def export_profiles_data(output_path: str = "web/src/data/profiles.json") -> Dict[str, Any]:
    """Export per-player overall stats, hitbox, and monthly history per platform."""
    stats_by_platform: Dict[str, Dict[str, Dict[str, Any]]] = {}
    player_ids: Dict[str, int] = {}
    try:
        gc_adv_df = get_gc_advanced_squad_stats(month=None)
    except Exception:
        gc_adv_df = pd.DataFrame()

    for platform in PLATFORMS:
        try:
            df = get_core_players_stats(month=None, platform=platform)
        except TypeError:
            df = get_core_players_stats(month=None)

        plat_map: Dict[str, Dict[str, Any]] = {}
        if df is not None and not df.empty:
            for _, row in df.iterrows():
                nick = str(row.get("nick") or "")
                if not nick:
                    continue
                pid = _safe_int(row.get("player_id"))
                if pid > 0 and nick not in player_ids:
                    player_ids[nick] = pid
                row_dict = row.to_dict()
                h, c, s, a, l, tot_hits, is_real = calculate_hitbox_distribution(
                    row_dict, pnick=nick, gc_advanced_df=gc_adv_df
                )
                plat_map[nick] = sanitize_for_json(
                    {
                        "nick": nick,
                        "player_id": pid,
                        "matches": _safe_int(row.get("matches")),
                        "wins": _safe_int(row.get("wins")),
                        "loss": _safe_int(row.get("loss")),
                        "win_rate": round(_safe_float(row.get("win_rate")), 1),
                        "kills": _safe_int(row.get("kills")),
                        "deaths": _safe_int(row.get("deaths")),
                        "kdr": round(_safe_float(row.get("kdr")), 2),
                        "adr": round(_safe_float(row.get("adr")), 1),
                        "hs_percent": round(_safe_float(row.get("hs_percent")), 1),
                        "kast_percent": round(_safe_float(row.get("kast_percent")), 1),
                        "first_kills": _safe_int(row.get("first_kills")),
                        "multi_kills": _safe_int(row.get("multi_kills")),
                        "bomb_plants": _safe_int(row.get("bomb_plants")),
                        "bomb_defuses": _safe_int(row.get("bomb_defuses")),
                        "hitbox": {
                            "head": h,
                            "chest": c,
                            "stomach": s,
                            "arms": a,
                            "legs": l,
                            "totalHits": _safe_int(tot_hits),
                            "isReal": bool(is_real),
                        },
                    }
                )
        stats_by_platform[platform] = plat_map

    players: Dict[str, Any] = {}
    for nick in CORE_PLAYERS:
        pid = player_ids.get(nick, 0)
        by_platform: Dict[str, Any] = {}
        for platform in PLATFORMS:
            summary = stats_by_platform[platform].get(nick)
            if pid > 0:
                try:
                    hist_df = get_player_history(pid, platform=platform)
                except TypeError:
                    hist_df = get_player_history(pid)
                history = _serialize_history(hist_df)
            else:
                history = []
            by_platform[platform] = {
                "summary": summary,
                "history": history,
            }
        players[nick] = {
            "nick": nick,
            "player_id": pid,
            "byPlatform": by_platform,
        }

    payload = sanitize_for_json(
        {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "platforms": list(PLATFORMS),
            "corePlayers": list(CORE_PLAYERS),
            "players": players,
        }
    )

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


def export_gc_advanced_data(output_path: str = "web/src/data/gc-advanced.json") -> Dict[str, Any]:
    """Export GC advanced telemetry slices (entries, trades, clutches, utility, aim) by month."""
    try:
        months = list(get_all_months(platform="GC"))
    except TypeError:
        months = list(get_all_months())

    def _serialize_gc_df(df: Optional[pd.DataFrame]) -> List[Dict[str, Any]]:
        if df is None or df.empty:
            return []
        rows: List[Dict[str, Any]] = []
        for _, row in df.iterrows():
            rows.append(
                sanitize_for_json(
                    {
                        "nick": str(row.get("nick") or ""),
                        "player_id": _safe_int(row.get("player_id")),
                        "analyzed_matches": _safe_int(row.get("analyzed_matches")),
                        "total_kills": _safe_int(row.get("total_kills")),
                        "total_assists": _safe_int(row.get("total_assists")),
                        "total_deaths": _safe_int(row.get("total_deaths")),
                        "avg_adr": round(_safe_float(row.get("avg_adr")), 1),
                        "avg_kdr": round(_safe_float(row.get("avg_kdr")), 2),
                        "avg_kast": round(_safe_float(row.get("avg_kast")), 1),
                        "avg_rating_points": round(_safe_float(row.get("avg_rating_points")), 1),
                        "total_rating_points": _safe_int(row.get("total_rating_points")),
                        "avg_gc_rating": round(_safe_float(row.get("avg_gc_rating")), 2),
                        "avg_round_swing": round(_safe_float(row.get("avg_round_swing")), 4),
                        "total_round_swing": round(_safe_float(row.get("total_round_swing")), 3),
                        "total_entry_duels": _safe_int(row.get("total_entry_duels")),
                        "total_entry_won": _safe_int(row.get("total_entry_won")),
                        "total_entry_lost": _safe_int(row.get("total_entry_lost")),
                        "total_opening_deaths": _safe_int(row.get("total_opening_deaths")),
                        "entry_success_rate": round(_safe_float(row.get("entry_success_rate")), 1),
                        "avg_entry_per_round": round(_safe_float(row.get("avg_entry_per_round")), 2),
                        "total_trades_made": _safe_int(row.get("total_trades_made")),
                        "total_traded_deaths": _safe_int(row.get("total_traded_deaths")),
                        "avg_trade_rate": round(_safe_float(row.get("avg_trade_rate")), 1),
                        "avg_trades_per_match": round(_safe_float(row.get("avg_trades_per_match")), 1),
                        "avg_trade_time": round(_safe_float(row.get("avg_trade_time")), 1),
                        "total_clutches": _safe_int(row.get("total_clutches")),
                        "total_clutches_won": _safe_int(row.get("total_clutches_won")),
                        "total_1v1_won": _safe_int(row.get("total_1v1_won")),
                        "total_1v1_played": _safe_int(row.get("total_1v1_played")),
                        "total_1vn_won": _safe_int(row.get("total_1vn_won")),
                        "total_1vn_played": _safe_int(row.get("total_1vn_played")),
                        "clutch_win_rate": round(_safe_float(row.get("clutch_win_rate")), 1),
                        "avg_clutches_per_match": round(_safe_float(row.get("avg_clutches_per_match")), 2),
                        "total_util_damage": _safe_int(row.get("total_util_damage")),
                        "avg_util_damage": round(_safe_float(row.get("avg_util_damage")), 1),
                        "total_flash_assists": _safe_int(row.get("total_flash_assists")),
                        "avg_flash_assists_per_match": round(_safe_float(row.get("avg_flash_assists_per_match")), 2),
                        "total_grenades": _safe_int(row.get("total_grenades")),
                        "avg_grenades_per_match": round(_safe_float(row.get("avg_grenades_per_match")), 1),
                        "avg_damage_per_grenade": round(_safe_float(row.get("avg_damage_per_grenade")), 1),
                        "avg_enemies_flashed_per_match": round(_safe_float(row.get("avg_enemies_flashed_per_match")), 1),
                        "avg_allies_flashed_per_match": round(_safe_float(row.get("avg_allies_flashed_per_match")), 1),
                        "total_allies_flashed": _safe_int(row.get("total_allies_flashed")),
                        "total_flashes_thrown": _safe_int(row.get("total_flashes_thrown")),
                        "total_smokes_thrown": _safe_int(row.get("total_smokes_thrown")),
                        "avg_head_acc": round(_safe_float(row.get("avg_head_acc")), 1),
                        "avg_hs_rate": round(_safe_float(row.get("avg_hs_rate")), 1),
                        "avg_accuracy": round(_safe_float(row.get("avg_accuracy")), 1),
                        "avg_kpr": round(_safe_float(row.get("avg_kpr")), 2),
                        "total_aim_shots": _safe_int(row.get("total_aim_shots")),
                        "total_hit_head": _safe_int(row.get("total_hit_head")),
                        "total_hit_chest": _safe_int(row.get("total_hit_chest")),
                        "total_hit_stomach": _safe_int(row.get("total_hit_stomach")),
                        "total_hit_arms": _safe_int(row.get("total_hit_arms")),
                        "total_hit_legs": _safe_int(row.get("total_hit_legs")),
                        "avg_solo_isolated_t": round(_safe_float(row.get("avg_solo_isolated_t")), 1),
                        "avg_solo_isolated_ct": round(_safe_float(row.get("avg_solo_isolated_ct")), 1),
                        "total_solo_kills": _safe_int(row.get("total_solo_kills")),
                        "avg_solo_kpr": round(_safe_float(row.get("avg_solo_kpr")), 3),
                        "avg_profile_opening": round(_safe_float(row.get("avg_profile_opening")), 2),
                        "avg_profile_trading": round(_safe_float(row.get("avg_profile_trading")), 2),
                        "avg_profile_closing": round(_safe_float(row.get("avg_profile_closing")), 2),
                        "avg_profile_sniping": round(_safe_float(row.get("avg_profile_sniping")), 2),
                        "avg_profile_utility": round(_safe_float(row.get("avg_profile_utility")), 2),
                        "avg_profile_fragging": round(_safe_float(row.get("avg_profile_fragging")), 2),
                        "avg_profile_solo": round(_safe_float(row.get("avg_profile_solo")), 2),
                        "entry_ct_rate": round(_safe_float(row.get("entry_ct_rate")), 1),
                        "entry_t_rate": round(_safe_float(row.get("entry_t_rate")), 1),
                        "opening_conversion_rate": round(_safe_float(row.get("opening_conversion_rate")), 1),
                        "total_untraded_deaths": _safe_int(row.get("total_untraded_deaths")),
                        "total_trades_ct": _safe_int(row.get("total_trades_ct")),
                        "total_trades_t": _safe_int(row.get("total_trades_t")),
                        "total_2k": _safe_int(row.get("total_2k")),
                        "total_3k": _safe_int(row.get("total_3k")),
                        "total_4k": _safe_int(row.get("total_4k")),
                        "total_5k": _safe_int(row.get("total_5k")),
                        "avg_survival_rate": round(_safe_float(row.get("avg_survival_rate")), 1),
                        "top_archetype_key": str(row.get("top_archetype_key") or ""),
                        "top_weapon": str(row.get("top_weapon") or ""),
                    }
                )
            )
        rows.sort(key=lambda item: item["avg_gc_rating"], reverse=True)
        return rows

    slices: Dict[str, List[Dict[str, Any]]] = {"ALL": _serialize_gc_df(get_gc_advanced_squad_stats(month=None))}
    for m in months:
        m_rows = _serialize_gc_df(get_gc_advanced_squad_stats(month=m))
        if m_rows:
            slices[m] = m_rows

    payload = sanitize_for_json(
        {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "months": months,
            "slices": slices,
            "glossary": get_glossary_payload(),
        }
    )
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


def export_leetify_data(output_path: str = "web/src/data/leetify.json") -> Dict[str, Any]:
    """Export Leetify telemetry slices across platforms and months."""
    months_by_platform: Dict[str, List[str]] = {}
    slices: Dict[str, List[Dict[str, Any]]] = {}

    def _serialize_tel_df(df: Optional[pd.DataFrame]) -> List[Dict[str, Any]]:
        if df is None or df.empty:
            return []
        rows: List[Dict[str, Any]] = []
        for _, row in df.iterrows():
            rows.append(
                sanitize_for_json(
                    {
                        "nick": str(row.get("nick") or ""),
                        "player_id": _safe_int(row.get("player_id")),
                        "analyzed_matches": _safe_int(row.get("analyzed_matches")),
                        "avg_leetify_rating": round(_safe_float(row.get("avg_leetify_rating")), 2),
                        "avg_ct_rating": round(_safe_float(row.get("avg_ct_rating")), 2),
                        "avg_t_rating": round(_safe_float(row.get("avg_t_rating")), 2),
                        "avg_reaction_time": round(_safe_float(row.get("avg_reaction_time")), 0),
                        "avg_preaim": round(_safe_float(row.get("avg_preaim")), 1),
                        "avg_spray_accuracy": round(_safe_float(row.get("avg_spray_accuracy")), 1),
                        "avg_counter_strafe": round(_safe_float(row.get("avg_counter_strafe")), 1),
                        "avg_trade_kills": round(_safe_float(row.get("avg_trade_kills")), 1),
                        "avg_traded_deaths": round(_safe_float(row.get("avg_traded_deaths")), 1),
                        "avg_flash_duration": round(_safe_float(row.get("avg_flash_duration")), 2),
                        "avg_he_damage": round(_safe_float(row.get("avg_he_damage")), 1),
                        "avg_utility_waste": round(_safe_float(row.get("avg_utility_waste")), 0),
                        "avg_accuracy_spotted": round(_safe_float(row.get("avg_accuracy_spotted")), 1),
                        "avg_accuracy_head": round(_safe_float(row.get("avg_accuracy_head")), 1),
                        "avg_survival_pct": round(_safe_float(row.get("avg_survival_pct")), 1),
                        "avg_flash_leading_to_kill": round(_safe_float(row.get("avg_flash_leading_to_kill")), 2),
                        "avg_flash_hit_foe": round(_safe_float(row.get("avg_flash_hit_foe")), 1),
                        "avg_flash_hit_friend": round(_safe_float(row.get("avg_flash_hit_friend")), 1),
                        "avg_he_friends_damage": round(_safe_float(row.get("avg_he_friends_damage")), 1),
                        "total_leetify_2k": _safe_int(row.get("total_leetify_2k")),
                        "total_leetify_3k": _safe_int(row.get("total_leetify_3k")),
                        "total_leetify_4k": _safe_int(row.get("total_leetify_4k")),
                        "total_leetify_5k": _safe_int(row.get("total_leetify_5k")),
                        "total_mvps": _safe_int(row.get("total_mvps")),
                        "banned_matches_count": _safe_int(row.get("banned_matches_count")),
                        "total_leetify_assists": _safe_int(row.get("total_leetify_assists")),
                        "total_shots_fired": _safe_int(row.get("total_shots_fired")),
                        "total_shots_hit_foe": _safe_int(row.get("total_shots_hit_foe")),
                        "total_shots_hit_foe_head": _safe_int(row.get("total_shots_hit_foe_head")),
                        "total_shots_hit_friend": _safe_int(row.get("total_shots_hit_friend")),
                        "total_shots_hit_friend_head": _safe_int(row.get("total_shots_hit_friend_head")),
                        "avg_shots_hit_friend": round(_safe_float(row.get("avg_shots_hit_friend")), 1),
                        "total_cs_shots_good": _safe_int(row.get("total_cs_shots_good")),
                        "total_cs_shots_bad": _safe_int(row.get("total_cs_shots_bad")),
                        "total_he_thrown": _safe_int(row.get("total_he_thrown")),
                        "total_molotov_thrown": _safe_int(row.get("total_molotov_thrown")),
                        "total_smoke_thrown": _safe_int(row.get("total_smoke_thrown")),
                        "total_flash_thrown": _safe_int(row.get("total_flash_thrown")),
                        "total_trade_kill_opps": _safe_int(row.get("total_trade_kill_opps")),
                        "total_trade_kills_succeed": _safe_int(row.get("total_trade_kills_succeed")),
                        "total_traded_death_opps": _safe_int(row.get("total_traded_death_opps")),
                        "total_traded_deaths_succeed": _safe_int(row.get("total_traded_deaths_succeed")),
                        "avg_trade_opp_per_round": round(_safe_float(row.get("avg_trade_opp_per_round")), 2),
                        "avg_trade_attempts_pct": round(_safe_float(row.get("avg_trade_attempts_pct")), 1),
                        "avg_traded_attempts_pct": round(_safe_float(row.get("avg_traded_attempts_pct")), 1),
                        "rating_aim": round(_safe_float(row.get("rating_aim")), 1),
                        "rating_positioning": round(_safe_float(row.get("rating_positioning")), 1),
                        "rating_utility": round(_safe_float(row.get("rating_utility")), 1),
                        "rating_clutch": round(_safe_float(row.get("rating_clutch")), 4),
                        "rating_opening": round(_safe_float(row.get("rating_opening")), 4),
                        "rank_premier": _safe_int(row.get("rank_premier")),
                        "rank_faceit": _safe_int(row.get("rank_faceit")),
                        "rank_faceit_elo": _safe_int(row.get("rank_faceit_elo")),
                        "rank_wingman": _safe_int(row.get("rank_wingman")),
                        "rank_leetify": round(_safe_float(row.get("rank_leetify")), 2),
                        "stat_ct_opening_duel": round(_safe_float(row.get("stat_ct_opening_duel")), 1),
                        "stat_t_opening_duel": round(_safe_float(row.get("stat_t_opening_duel")), 1),
                        "stat_ct_opening_aggression": round(_safe_float(row.get("stat_ct_opening_aggression")), 1),
                        "stat_t_opening_aggression": round(_safe_float(row.get("stat_t_opening_aggression")), 1),
                    }
                )
            )
        rows.sort(key=lambda item: item["avg_leetify_rating"], reverse=True)
        return rows

    for platform in PLATFORMS:
        try:
            months = list(get_all_months(platform=platform))
        except TypeError:
            months = list(get_all_months())
        months_by_platform[platform] = months
        slices[f"{platform}::ALL"] = _serialize_tel_df(get_telemetry_stats(month=None, platform=platform))
        for m in months:
            m_rows = _serialize_tel_df(get_telemetry_stats(month=m, platform=platform))
            if m_rows:
                slices[f"{platform}::{m}"] = m_rows

    def _safe_json_list(raw_val: Any) -> List[Any]:
        if isinstance(raw_val, list):
            return raw_val
        if isinstance(raw_val, str) and raw_val.strip():
            try:
                parsed = json.loads(raw_val)
                return parsed if isinstance(parsed, list) else []
            except (ValueError, TypeError):
                return []
        return []

    steam_to_nick: Dict[str, str] = {}
    try:
        all_p_df = get_all_players()
        if all_p_df is not None and not all_p_df.empty and "steam_id" in all_p_df.columns:
            for _, prow in all_p_df.iterrows():
                sid = str(prow.get("steam_id") or "").strip()
                if sid:
                    steam_to_nick[sid] = str(prow.get("nick") or "")
    except Exception:
        steam_to_nick = {}

    profiles_list: List[Dict[str, Any]] = []
    try:
        prof_df = get_leetify_profiles()
        if prof_df is not None and not prof_df.empty:
            for _, row in prof_df.iterrows():
                comp_raw = _safe_json_list(row.get("competitive_ranks_json"))
                comp_ranks = sorted(
                    [
                        {"map_name": str(r.get("map_name") or ""), "rank": _safe_int(r.get("rank"))}
                        for r in comp_raw
                        if isinstance(r, dict) and _safe_int(r.get("rank")) > 0
                    ],
                    key=lambda item: item["rank"],
                    reverse=True,
                )
                bans_list = _safe_json_list(row.get("bans_json"))
                tm_raw = _safe_json_list(row.get("recent_teammates_json"))
                teammates = [
                    {
                        "steam64_id": str(tm.get("steam64_id") or ""),
                        "nick": steam_to_nick.get(str(tm.get("steam64_id") or ""), ""),
                        "recent_matches_count": _safe_int(tm.get("recent_matches_count")),
                    }
                    for tm in tm_raw
                    if isinstance(tm, dict)
                ]
                rm_raw = _safe_json_list(row.get("recent_matches_json"))
                premier_history = sorted(
                    [
                        {
                            "date": str(rm.get("finished_at") or "")[:10],
                            "finished_at": str(rm.get("finished_at") or ""),
                            "rank": _safe_int(rm.get("rank")),
                            "map": str(rm.get("map_name") or ""),
                            "outcome": str(rm.get("outcome") or ""),
                        }
                        for rm in rm_raw
                        if isinstance(rm, dict)
                        and str(rm.get("rank_type") or "").lower() == "premier"
                        and _safe_int(rm.get("rank")) > 0
                    ],
                    key=lambda item: item["finished_at"],
                )
                profiles_list.append(
                    sanitize_for_json(
                        {
                            "nick": str(row.get("nick") or ""),
                            "player_id": _safe_int(row.get("player_id")),
                            "winrate": round(_safe_float(row.get("winrate")), 1),
                            "total_matches": _safe_int(row.get("total_matches")),
                            "rank_leetify": round(_safe_float(row.get("rank_leetify")), 2),
                            "rank_premier": _safe_int(row.get("rank_premier")),
                            "rank_faceit": _safe_int(row.get("rank_faceit")),
                            "rank_faceit_elo": _safe_int(row.get("rank_faceit_elo")),
                            "rank_wingman": _safe_int(row.get("rank_wingman")),
                            "competitive_ranks": comp_ranks,
                            "rating_aim": round(_safe_float(row.get("rating_aim")), 1),
                            "rating_positioning": round(_safe_float(row.get("rating_positioning")), 1),
                            "rating_utility": round(_safe_float(row.get("rating_utility")), 1),
                            "rating_clutch": round(_safe_float(row.get("rating_clutch")), 4),
                            "rating_opening": round(_safe_float(row.get("rating_opening")), 4),
                            "rating_ct_leetify": round(_safe_float(row.get("rating_ct_leetify")), 2),
                            "rating_t_leetify": round(_safe_float(row.get("rating_t_leetify")), 2),
                            "stat_ct_opening_duel": round(_safe_float(row.get("stat_ct_opening_duel")), 1),
                            "stat_t_opening_duel": round(_safe_float(row.get("stat_t_opening_duel")), 1),
                            "stat_ct_opening_aggression": round(_safe_float(row.get("stat_ct_opening_aggression")), 1),
                            "stat_t_opening_aggression": round(_safe_float(row.get("stat_t_opening_aggression")), 1),
                            "stat_accuracy_enemy_spotted": round(_safe_float(row.get("stat_accuracy_enemy_spotted")), 1),
                            "stat_reaction_time_ms": round(_safe_float(row.get("stat_reaction_time_ms")), 0),
                            "stat_counter_strafe": round(_safe_float(row.get("stat_counter_strafe")), 1),
                            "stat_preaim": round(_safe_float(row.get("stat_preaim")), 1),
                            "stat_spray_accuracy": round(_safe_float(row.get("stat_spray_accuracy")), 1),
                            "stat_trade_kills_pct": round(_safe_float(row.get("stat_trade_kills_pct")), 1),
                            "stat_traded_deaths_pct": round(_safe_float(row.get("stat_traded_deaths_pct")), 1),
                            "stat_flash_foe_avg_duration": round(_safe_float(row.get("stat_flash_foe_avg_duration")), 2),
                            "stat_flash_leading_to_kill": round(_safe_float(row.get("stat_flash_leading_to_kill")), 2),
                            "stat_he_foes_damage_avg": round(_safe_float(row.get("stat_he_foes_damage_avg")), 1),
                            "stat_he_friends_damage_avg": round(_safe_float(row.get("stat_he_friends_damage_avg")), 1),
                            "stat_utility_on_death_avg": round(_safe_float(row.get("stat_utility_on_death_avg")), 1),
                            "bans": bans_list,
                            "recent_teammates": teammates,
                            "premier_history": premier_history,
                        }
                    )
                )
    except Exception:
        profiles_list = []

    payload = sanitize_for_json(
        {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "platforms": list(PLATFORMS),
            "monthsByPlatform": months_by_platform,
            "slices": slices,
            "profiles": profiles_list,
        }
    )
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


def _serialize_gc_squad_player(base: Dict[str, Any], sb: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge a squad player row with optional GC detailed scoreboard fields."""
    if not sb:
        kills = _safe_int(base.get("kills"))
        deaths = _safe_int(base.get("deaths"))
        return {
            **base,
            "diff": kills - deaths,
            "round_swing": round(_safe_float(base.get("round_swing")), 4),
        }

    kills = _safe_int(sb.get("kills") or base.get("kills"))
    deaths = _safe_int(sb.get("deaths") or base.get("deaths"))
    rp_sb = _safe_int(sb.get("rating_points"))
    rp_base = _safe_int(base.get("rating_points"))
    rating_points = rp_sb if rp_sb != 0 else (rp_base if rp_base != 0 else _safe_int(round(_safe_float(base.get("rating_diff")))))
    return {
        "nick": str(base.get("nick") or sb.get("nick") or ""),
        "player_id": _safe_int(sb.get("player_id") or base.get("player_id")),
        "level": _safe_int(sb.get("level")),
        "avatar_url": str(sb.get("avatar_url") or ""),
        "team": str(sb.get("team") or ""),
        "kills": kills,
        "assists": _safe_int(sb.get("assists")),
        "deaths": deaths,
        "diff": kills - deaths,
        "adr": round(_safe_float(sb.get("adr") or base.get("adr")), 1),
        "kdr": round(_safe_float(sb.get("kdr")), 2),
        "kast": round(_safe_float(sb.get("kast")), 1),
        "hs_percent": round(_safe_float(sb.get("aim_hs_rate") or base.get("hs_percent")), 1),
        "gc_rating": round(_safe_float(sb.get("gc_rating") or base.get("gc_rating")), 2),
        "round_swing": round(_safe_float(sb.get("round_swing")), 4),
        "rating_points": rating_points,
        "has_win_streak": _safe_int(sb.get("has_win_streak")),
        "archetype_key": str(sb.get("archetype_key") or ""),
        "archetype_tier": str(sb.get("archetype_tier") or ""),
        "archetype_value": round(_safe_float(sb.get("archetype_value")), 2),
        "entry_duels": _safe_int(sb.get("entry_duels")),
        "entry_won": _safe_int(sb.get("entry_won")),
        "entry_lost": _safe_int(sb.get("entry_lost")),
        "entry_success_rate": round(_safe_float(sb.get("entry_success_rate")), 1),
        "entry_per_round": round(_safe_float(sb.get("entry_per_round")), 2),
        "entry_won_ct": _safe_int(sb.get("entry_won_ct")),
        "entry_total_ct": _safe_int(sb.get("entry_total_ct")),
        "entry_won_t": _safe_int(sb.get("entry_won_t")),
        "entry_total_t": _safe_int(sb.get("entry_total_t")),
        "rounds_won_after_opening": _safe_int(sb.get("rounds_won_after_opening")),
        "opening_deaths": _safe_int(sb.get("opening_deaths")),
        "trades_made": _safe_int(sb.get("trades_made")),
        "traded_deaths": _safe_int(sb.get("traded_deaths")),
        "trade_rate": round(_safe_float(sb.get("trade_rate")), 1),
        "trade_avg_time": round(_safe_float(sb.get("trade_avg_time")), 1),
        "untraded_deaths": _safe_int(sb.get("untraded_deaths")),
        "trades_ct": _safe_int(sb.get("trades_ct")),
        "trades_t": _safe_int(sb.get("trades_t")),
        "clutch_situations": _safe_int(sb.get("clutch_situations")),
        "clutch_won": _safe_int(sb.get("clutch_won")),
        "clutch_rate": round(_safe_float(sb.get("clutch_rate")), 1),
        "clutch_1v1_won": _safe_int(sb.get("clutch_1v1_won")),
        "clutch_1v1_total": _safe_int(sb.get("clutch_1v1_total")),
        "clutch_1vn_won": _safe_int(sb.get("clutch_1vn_won")),
        "clutch_1vn_total": _safe_int(sb.get("clutch_1vn_total")),
        "clutch_biggest": str(sb.get("clutch_biggest") or "-"),
        "clutch_details": sb.get("clutch_details") if isinstance(sb.get("clutch_details"), list) else [],
        "solo_isolated_t": round(_safe_float(sb.get("solo_isolated_t")), 1),
        "solo_isolated_ct": round(_safe_float(sb.get("solo_isolated_ct")), 1),
        "solo_kills": _safe_int(sb.get("solo_kills")),
        "solo_kills_per_round": round(_safe_float(sb.get("solo_kills_per_round")), 3),
        "utility_damage": _safe_int(sb.get("utility_damage")),
        "flash_assists": _safe_int(sb.get("flash_assists")),
        "enemies_flashed": _safe_int(sb.get("enemies_flashed")),
        "allies_flashed": _safe_int(sb.get("allies_flashed")),
        "grenades_thrown": _safe_int(sb.get("grenades_thrown")),
        "damage_per_grenade": round(_safe_float(sb.get("damage_per_grenade")), 1),
        "flashes_thrown": _safe_int(sb.get("flashes_thrown")),
        "smokes_thrown": _safe_int(sb.get("smokes_thrown")),
        "aim_accuracy": round(_safe_float(sb.get("aim_accuracy")), 1),
        "aim_hs_rate": round(_safe_float(sb.get("aim_hs_rate")), 1),
        "aim_head_acc": round(_safe_float(sb.get("aim_head_acc")), 1),
        "aim_kpr": round(_safe_float(sb.get("aim_kpr")), 2),
        "main_weapon": str(sb.get("main_weapon") or ""),
        "aim_shots": _safe_int(sb.get("aim_shots")),
        "hit_head": _safe_int(sb.get("hit_head")),
        "hit_chest": _safe_int(sb.get("hit_chest")),
        "hit_stomach": _safe_int(sb.get("hit_stomach")),
        "hit_arms": _safe_int(sb.get("hit_arms")),
        "hit_legs": _safe_int(sb.get("hit_legs")),
        "rounds_played": _safe_int(sb.get("rounds_played")),
        "rounds_survived": _safe_int(sb.get("rounds_survived")),
        "multi_2k": _safe_int(sb.get("multi_2k")),
        "multi_3k": _safe_int(sb.get("multi_3k")),
        "multi_4k": _safe_int(sb.get("multi_4k")),
        "multi_5k": _safe_int(sb.get("multi_5k")),
        "profile_opening": round(_safe_float(sb.get("profile_opening")), 2),
        "profile_trading": round(_safe_float(sb.get("profile_trading")), 2),
        "profile_closing": round(_safe_float(sb.get("profile_closing")), 2),
        "profile_sniping": round(_safe_float(sb.get("profile_sniping")), 2),
        "profile_utility": round(_safe_float(sb.get("profile_utility")), 2),
        "profile_fragging": round(_safe_float(sb.get("profile_fragging")), 2),
        "profile_solo": round(_safe_float(sb.get("profile_solo")), 2),
    }


def build_matches_list(
    matches_df: Optional[pd.DataFrame],
    limit: int = 150,
    insights_map: Optional[Dict[str, Dict[str, Any]]] = None,
    gc_scoreboards_map: Optional[Dict[str, List[Dict[str, Any]]]] = None,
) -> List[Dict[str, Any]]:
    """Group player-match rows by unique match_id into match cards with squad breakdown."""
    if matches_df is None or matches_df.empty:
        return []

    insights_lookup = insights_map or {}
    sb_lookup = gc_scoreboards_map or {}
    grouped: Dict[str, Dict[str, Any]] = {}
    ordered_ids: List[str] = []

    for _, row in matches_df.iterrows():
        mid = str(row.get("match_id") or "")
        if not mid:
            continue
        if mid not in grouped:
            if len(ordered_ids) >= limit:
                continue
            ordered_ids.append(mid)
            ins = insights_lookup.get(mid) or {}
            grouped[mid] = {
                "match_id": mid,
                "month": str(row.get("month") or ""),
                "map": str(row.get("map") or "Unknown"),
                "platform": str(row.get("platform") or "GC"),
                "team_name_a": str(row.get("team_name_a") or "Time A"),
                "team_name_b": str(row.get("team_name_b") or "Time B"),
                "score_a": _safe_int(row.get("score_a")),
                "score_b": _safe_int(row.get("score_b")),
                "win": _safe_int(row.get("win")),
                "rating_diff": round(_safe_float(row.get("rating_diff")), 2),
                "played_at": str(row.get("played_at") or ""),
                "updated_at": str(row.get("updated_at") or ""),
                "match_archetype": str(ins.get("match_archetype_key") or ""),
                "insights": ins.get("insights") if isinstance(ins.get("insights"), list) else [],
                "pistol_wins_a": _safe_int(ins.get("pistol_wins_a")),
                "pistol_wins_b": _safe_int(ins.get("pistol_wins_b")),
                "prob_win_a": round(_safe_float(ins.get("prob_win_a")), 1),
                "prob_win_b": round(_safe_float(ins.get("prob_win_b")), 1),
                "demo_url": str(ins.get("demo_url") or ""),
                "rounds": ins.get("rounds") if isinstance(ins.get("rounds"), list) else [],
                "has_banned_player": _safe_int(row.get("has_banned_player")),
                "has_gc_details": False,
                "squad": [],
            }
        if _safe_int(row.get("has_banned_player")) > 0:
            grouped[mid]["has_banned_player"] = 1
        nick = str(row.get("player_nick") or row.get("nick") or "")
        if nick:
            pid = _safe_int(row.get("player_id"))
            sb_rows = sb_lookup.get(mid) or []
            matched_sb = next(
                (s for s in sb_rows if (pid and _safe_int(s.get("player_id")) == pid) or str(s.get("nick") or "") == nick),
                None,
            )
            if matched_sb is not None:
                grouped[mid]["has_gc_details"] = True
            base_player = {
                "nick": nick,
                "kills": _safe_int(row.get("kills")),
                "assists": _safe_int(row.get("leetify_assists")),
                "deaths": _safe_int(row.get("deaths")),
                "adr": round(_safe_float(row.get("adr")), 1),
                "hs_percent": round(_safe_float(row.get("hs_percent")), 1),
                "gc_rating": round(_safe_float(row.get("gc_rating")), 2),
                "leetify_rating": round(_safe_float(row.get("leetify_rating")), 2),
                "reaction_time": round(_safe_float(row.get("reaction_time")), 0),
                "preaim": round(_safe_float(row.get("preaim")), 1),
                "counter_strafe_pct": round(_safe_float(row.get("counter_strafe_pct")), 1),
                "mvps": _safe_int(row.get("mvps")),
                "rating_diff": round(_safe_float(row.get("rating_diff")), 2),
                "rating_points": _safe_int(row.get("rating_points")),
            }
            grouped[mid]["squad"].append(_serialize_gc_squad_player(base_player, matched_sb))

    results = []
    for mid in ordered_ids:
        entry = grouped[mid]
        entry["squad"].sort(key=lambda p: (_safe_float(p.get("gc_rating")), _safe_float(p.get("adr")), _safe_int(p.get("kills"))), reverse=True)
        results.append(sanitize_for_json(entry))
    return results


def export_matches_data(output_path: str = "web/src/data/matches.json", limit: int = 150) -> Dict[str, Any]:
    """Export recent unique matches per platform with participating squad stats."""
    months_by_platform: Dict[str, List[str]] = {}
    matches_by_platform: Dict[str, List[Dict[str, Any]]] = {}

    try:
        insights_map = get_all_gc_match_insights()
    except Exception:
        insights_map = {}

    try:
        gc_scoreboards_map = get_gc_squad_scoreboards_map()
    except Exception:
        gc_scoreboards_map = {}

    for platform in PLATFORMS:
        try:
            months = list(get_all_months(platform=platform))
        except TypeError:
            months = list(get_all_months())
        months_by_platform[platform] = months
        try:
            df = get_matches_by_month(None, None, platform=platform)
        except TypeError:
            df = get_matches_by_month(None, None)
        matches_by_platform[platform] = build_matches_list(
            df,
            limit=limit,
            insights_map=insights_map,
            gc_scoreboards_map=gc_scoreboards_map,
        )

    payload = sanitize_for_json(
        {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "platforms": list(PLATFORMS),
            "corePlayers": list(CORE_PLAYERS),
            "monthsByPlatform": months_by_platform,
            "matchesByPlatform": matches_by_platform,
            "glossary": get_glossary_payload(),
        }
    )
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


def _resolve_snapshot_level(item: Dict[str, Any]) -> Tuple[int, str]:
    pts = _safe_int(item.get("current_points"))
    last_sb_raw = item.get("last_sb_level")
    last_sb_level = _safe_int(last_sb_raw) if last_sb_raw is not None and _safe_int(last_sb_raw) > 0 else None
    stored_raw = item.get("stored_level")
    stored_level = _safe_int(stored_raw) if stored_raw is not None and _safe_int(stored_raw) > 0 else None
    last_diff = _safe_int(item.get("last_match_diff"))

    if last_sb_level is not None and not bool(item.get("last_sb_is_latest")):
        bounds = GC_LEVEL_THRESHOLDS.get(last_sb_level)
        if bounds is not None:
            low, high = bounds
            if pts >= low and (high is None or pts < high):
                return (last_sb_level, "scoreboard")
        return (infer_level_from_points(pts), "estimated")

    return resolve_current_gc_level(pts, last_sb_level, last_diff, stored_level)


def build_gc_levels_payload(raw_players: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Build ranked GC levels and rating points payload without mutating raw_players."""
    enriched: List[Dict[str, Any]] = []
    for raw in raw_players or []:
        pts = _safe_int(raw.get("current_points"))
        level, level_source = _resolve_snapshot_level(raw)
        progress = compute_level_progress(level, pts)
        tier = get_gc_level_tier(level)
        recent_raw = raw.get("recent_matches") if isinstance(raw.get("recent_matches"), list) else []
        recent_clean = [
            {
                "match_id": str(rm.get("match_id") or ""),
                "map": str(rm.get("map") or ""),
                "win": _safe_int(rm.get("win")),
                "diff": _safe_int(rm.get("diff")),
                "points": _safe_int(rm.get("points")),
                "played_at": str(rm.get("played_at") or ""),
                "month": str(rm.get("month") or ""),
            }
            for rm in recent_raw
            if isinstance(rm, dict)
        ]
        enriched.append(
            sanitize_for_json(
                {
                    "nick": str(raw.get("nick") or ""),
                    "player_id": _safe_int(raw.get("player_id")),
                    "avatar_url": str(raw.get("avatar_url") or ""),
                    "level": level,
                    "level_source": level_source,
                    "tier": tier,
                    "current_points": pts,
                    "last_match_diff": _safe_int(raw.get("last_match_diff")),
                    "last_match_win": _safe_int(raw.get("last_match_win")),
                    "last_played_at": str(raw.get("last_played_at") or ""),
                    "last_month": str(raw.get("last_month") or ""),
                    "has_win_streak": _safe_int(raw.get("has_win_streak")),
                    "recent_matches": recent_clean,
                    "recent_5_delta": _safe_int(raw.get("recent_5_delta")),
                    "month_delta": _safe_int(raw.get("month_delta")),
                    "month_matches": _safe_int(raw.get("month_matches")),
                    "peak_points": _safe_int(raw.get("peak_points")),
                    "min_points": _safe_int(raw.get("min_points")),
                    "total_gc_matches": _safe_int(raw.get("total_gc_matches")),
                    "gc_wins": _safe_int(raw.get("gc_wins")),
                    "gc_win_rate": round(_safe_float(raw.get("gc_win_rate")), 1),
                    "is_active": bool(raw.get("is_active")),
                    "latest_month": str(raw.get("latest_month") or ""),
                    "progress": progress,
                }
            )
        )

    enriched.sort(
        key=lambda p: (-_safe_int(p["current_points"]), -_safe_int(p["level"]), str(p["nick"]).lower())
    )
    ranked = [{**p, "rank": idx} for idx, p in enumerate(enriched, 1)]

    active_players = [p for p in ranked if p["is_active"]]
    avg_pool = active_players if active_players else ranked
    latest_month = max((p["latest_month"] for p in ranked if p["latest_month"]), default="")

    highest = ranked[0] if ranked else None
    hottest = (
        max(active_players, key=lambda p: (_safe_int(p["recent_5_delta"]), _safe_int(p["current_points"])))
        if active_players
        else None
    )
    closest_candidates = [
        p
        for p in active_players
        if p["progress"]["range_aligned"]
        and not p["progress"]["is_max_level"]
        and _safe_int(p["progress"]["points_to_next"]) > 0
    ]
    closest = (
        min(closest_candidates, key=lambda p: (_safe_int(p["progress"]["points_to_next"]), -_safe_int(p["current_points"])))
        if closest_candidates
        else None
    )

    summary = {
        "active_count": len(active_players),
        "total_count": len(ranked),
        "latest_month": latest_month,
        "squad_avg_points": round(sum(_safe_int(p["current_points"]) for p in avg_pool) / len(avg_pool)) if avg_pool else 0,
        "squad_avg_level": round(sum(_safe_int(p["level"]) for p in avg_pool) / len(avg_pool), 1) if avg_pool else 0.0,
        "highest_player": (
            {"nick": highest["nick"], "level": highest["level"], "current_points": highest["current_points"]}
            if highest
            else None
        ),
        "hottest_player": (
            {
                "nick": hottest["nick"],
                "recent_5_delta": hottest["recent_5_delta"],
                "current_points": hottest["current_points"],
                "level": hottest["level"],
            }
            if hottest
            else None
        ),
        "closest_to_level_up": (
            {
                "nick": closest["nick"],
                "level": closest["level"],
                "next_level": closest["progress"]["next_level"],
                "points_to_next": closest["progress"]["points_to_next"],
                "progress_pct": closest["progress"]["progress_pct"],
                "current_points": closest["current_points"],
            }
            if closest
            else None
        ),
    }

    return sanitize_for_json(
        {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "summary": summary,
            "players": ranked,
        }
    )


def export_gc_levels_data(output_path: str = "web/src/data/gc-levels.json") -> Dict[str, Any]:
    """Export current GC levels and rating points ranking to a static JSON file."""
    raw_players = get_gc_levels_snapshot()
    payload = build_gc_levels_payload(raw_players)
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


def export_all_site_data(data_dir: str = "web/src/data") -> Dict[str, Any]:
    """Export all site JSON files into data_dir."""
    base = Path(data_dir)
    squad = export_poc_data(str(base / "squad-poc.json"))
    maps = export_maps_data(str(base / "maps.json"))
    profiles = export_profiles_data(str(base / "profiles.json"))
    gc_adv = export_gc_advanced_data(str(base / "gc-advanced.json"))
    gc_levels = export_gc_levels_data(str(base / "gc-levels.json"))
    leetify = export_leetify_data(str(base / "leetify.json"))
    matches = export_matches_data(str(base / "matches.json"))
    return {
        "squad": squad,
        "maps": maps,
        "profiles": profiles,
        "gcAdvanced": gc_adv,
        "gcLevels": gc_levels,
        "leetify": leetify,
        "matches": matches,
    }


if __name__ == "__main__":
    target_dir = os.environ.get("SITE_DATA_DIR", "web/src/data")
    export_all_site_data(target_dir)
    for fname in ("squad-poc.json", "maps.json", "profiles.json", "gc-advanced.json", "gc-levels.json", "leetify.json", "matches.json"):
        fpath = Path(target_dir) / fname
        raw_bytes = fpath.read_bytes()
        gz_bytes = gzip.compress(raw_bytes, compresslevel=9)
        print(f"{fname}: raw={len(raw_bytes) / 1024:.1f} KB | gzip={len(gz_bytes) / 1024:.1f} KB")
