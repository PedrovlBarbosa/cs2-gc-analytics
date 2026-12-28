"""Pure, immutable CS2 analytics calculations (GC + Leetify style)."""

import math
from typing import Any, Dict, Iterable, List, Optional, Tuple


def _safe_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        num = float(value)
        return default if math.isnan(num) or math.isinf(num) else num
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


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return round(max(low, min(high, value)), 1)


def compute_grade(score: float) -> str:
    """Map a 0-100 performance score to a GC/Leetify tier grade."""
    s = _safe_float(score)
    if s >= 92.0:
        return "S+"
    if s >= 84.0:
        return "S"
    if s >= 74.0:
        return "A"
    if s >= 62.0:
        return "B"
    if s >= 50.0:
        return "C"
    return "D"


def _infer_archetype(scores_by_key: Dict[str, float]) -> str:
    """Infer player tactical archetype from their 6-pillar profile."""
    if not scores_by_key:
        return "Balanced Impact"
    spread = max(scores_by_key.values()) - min(scores_by_key.values())
    if spread < 6.0:
        return "Balanced Impact"
    top_key = max(scores_by_key, key=lambda k: scores_by_key[k])
    mapping = {
        "Opening": "Entry Fragger",
        "Aim": "Sharpshooter",
        "Impact": "Star Rifler",
        "Trading": "Trade Specialist",
        "Clutch": "Clutch Specialist",
        "Utility": "Support / Utility",
    }
    return mapping.get(top_key, "Balanced Impact")


def compute_performance_pillars(
    base_stats: Dict[str, Any],
    gc_adv: Optional[Dict[str, Any]] = None,
    telemetry: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Compute the 6 Leetify/GC performance pillars (Aim, Impact, Opening,
    Trading, Clutch, Utility), overall score (0-100), grade, and archetype.
    """
    gc_adv = gc_adv or {}
    telemetry = telemetry or {}

    matches = max(1, _safe_int(base_stats.get("matches"), 0))
    kdr = _safe_float(base_stats.get("kdr"))
    adr = _safe_float(base_stats.get("adr"))
    win_rate = _safe_float(base_stats.get("win_rate"))
    hs_pct = _safe_float(base_stats.get("hs_percent"))
    kast_pct = _safe_float(base_stats.get("kast_percent"))
    fk_per_match = _safe_float(base_stats.get("first_kills")) / matches
    mk_per_match = _safe_float(base_stats.get("multi_kills")) / matches

    # 1. Aim
    avg_aim = _safe_float(telemetry.get("avg_aim"))
    avg_cs = _safe_float(telemetry.get("avg_counter_strafe"))
    avg_preaim = _safe_float(telemetry.get("avg_preaim"))
    avg_head_acc = _safe_float(gc_adv.get("avg_head_acc"))
    if avg_aim > 0:
        aim_raw = 0.65 * avg_aim + 0.35 * min(100.0, hs_pct * 1.65)
        aim_detail = f"Aim {avg_aim:.0f} • HS {hs_pct:.0f}%"
    elif avg_cs > 0:
        preaim_score = max(0.0, min(100.0, 100.0 - (avg_preaim - 5.0) * 8.0)) if avg_preaim > 0 else 65.0
        aim_raw = 0.45 * avg_cs + 0.30 * preaim_score + 0.25 * min(100.0, hs_pct * 1.65)
        aim_detail = f"CS {avg_cs:.0f}% • HS {hs_pct:.0f}%"
    elif avg_head_acc > 0:
        aim_raw = 0.55 * min(100.0, avg_head_acc * 3.6) + 0.45 * min(100.0, hs_pct * 1.6)
        aim_detail = f"Head Acc {avg_head_acc:.1f}% • HS {hs_pct:.0f}%"
    else:
        aim_raw = min(100.0, hs_pct * 1.6 + kdr * 15.0)
        aim_detail = f"HS {hs_pct:.0f}% • K/D {kdr:.2f}"
    aim_score = _clamp(aim_raw)

    # 2. Impact
    impact_raw = (
        0.42 * min(100.0, (adr / 105.0) * 100.0)
        + 0.33 * min(100.0, (kdr / 1.45) * 100.0)
        + 0.25 * min(100.0, max(win_rate, mk_per_match * 32.0))
    )
    impact_score = _clamp(impact_raw)
    impact_detail = f"ADR {adr:.1f} • K/D {kdr:.2f}"

    # 3. Opening
    entry_wr = _safe_float(gc_adv.get("entry_success_rate")) or _safe_float(gc_adv.get("avg_entry_win_rate"))
    entries_pr = _safe_float(gc_adv.get("avg_entry_per_round"))
    entries_pm = _safe_float(gc_adv.get("avg_entries_per_match")) or (entries_pr * 18.0 if entries_pr > 0 else 0.0)
    if entry_wr > 0:
        opening_raw = 0.6 * entry_wr + 0.4 * min(100.0, entries_pm * 24.0)
        rate_str = f"{entries_pr:.2f}/r" if entries_pr > 0 else f"{entries_pm:.1f}/j"
        opening_detail = f"Entry {entry_wr:.0f}% • {rate_str}"
    else:
        opening_raw = min(100.0, fk_per_match * 28.0 + (kast_pct * 0.25))
        opening_detail = f"{fk_per_match:.2f} FK/j"
    opening_score = _clamp(opening_raw)

    # 4. Trading
    trade_rate = _safe_float(gc_adv.get("avg_trade_rate"))
    trades_pm = _safe_float(gc_adv.get("avg_trades_per_match"))
    if trade_rate > 0 or trades_pm > 0:
        trading_raw = 0.55 * min(100.0, trade_rate * 2.2) + 0.45 * min(100.0, trades_pm * 32.0)
        trading_detail = f"Trade {trade_rate:.0f}% • {trades_pm:.1f}/j"
    else:
        trading_raw = min(100.0, kast_pct * 0.95)
        trading_detail = f"KAST {kast_pct:.0f}%"
    trading_score = _clamp(trading_raw)

    # 5. Clutch
    clutch_wr = _safe_float(gc_adv.get("clutch_win_rate"))
    clutches_pm = _safe_float(gc_adv.get("avg_clutches_per_match"))
    if clutch_wr > 0 or clutches_pm > 0:
        clutch_raw = 0.65 * min(100.0, clutch_wr * 2.0) + 0.35 * min(100.0, clutches_pm * 85.0)
        clutch_detail = f"Clutch {clutch_wr:.0f}% • {clutches_pm:.2f}/j"
    else:
        clutch_raw = min(100.0, win_rate * 0.85 + mk_per_match * 12.0)
        clutch_detail = f"WR {win_rate:.0f}% • MK {mk_per_match:.1f}/j"
    clutch_score = _clamp(clutch_raw)

    # 6. Utility
    util_dmg = _safe_float(gc_adv.get("avg_util_damage"))
    flashes_pm = _safe_float(gc_adv.get("avg_enemies_flashed_per_match"))
    util_waste = _safe_float(telemetry.get("avg_utility_waste"))
    if util_dmg > 0 or flashes_pm > 0:
        utility_raw = 0.6 * min(100.0, (util_dmg / 250.0) * 100.0) + 0.4 * min(100.0, flashes_pm * 16.0)
        utility_detail = f"{util_dmg:.0f} dmg • {flashes_pm:.1f} flash/j"
    elif util_waste > 0:
        utility_raw = max(20.0, 100.0 - (util_waste / 4.5))
        utility_detail = f"Desperdício ${util_waste:.0f}"
    else:
        utility_raw = min(100.0, kast_pct * 0.85)
        utility_detail = f"KAST {kast_pct:.0f}%"
    utility_score = _clamp(utility_raw)

    pillars: List[Dict[str, Any]] = [
        {"key": "Aim", "label": "Mira & Precisão", "score": aim_score, "grade": compute_grade(aim_score), "detail": aim_detail},
        {"key": "Impact", "label": "Impacto & Dano", "score": impact_score, "grade": compute_grade(impact_score), "detail": impact_detail},
        {"key": "Opening", "label": "Aberturas (Entry)", "score": opening_score, "grade": compute_grade(opening_score), "detail": opening_detail},
        {"key": "Trading", "label": "Trocas (Trade)", "score": trading_score, "grade": compute_grade(trading_score), "detail": trading_detail},
        {"key": "Clutch", "label": "Clutch & Decisão", "score": clutch_score, "grade": compute_grade(clutch_score), "detail": clutch_detail},
        {"key": "Utility", "label": "Utilitárias", "score": utility_score, "grade": compute_grade(utility_score), "detail": utility_detail},
    ]

    overall_score = round(
        aim_score * 0.22
        + impact_score * 0.25
        + opening_score * 0.16
        + trading_score * 0.13
        + clutch_score * 0.12
        + utility_score * 0.12,
        1,
    )
    scores_map = {p["key"]: p["score"] for p in pillars}
    return {
        "pillars": pillars,
        "overall_score": overall_score,
        "overall_grade": compute_grade(overall_score),
        "archetype": _infer_archetype(scores_map),
    }


def compute_recent_form(wins_iterable: Iterable[Any], limit: int = 10) -> Dict[str, Any]:
    """Summarize recent W/L results (most recent first) and current streak."""
    results: List[str] = []
    for item in wins_iterable:
        if len(results) >= limit:
            break
        results.append("W" if _safe_int(item) == 1 else "L")

    if not results:
        return {
            "results": [],
            "wins": 0,
            "losses": 0,
            "win_rate": 0.0,
            "streak_type": None,
            "streak_count": 0,
            "streak_label": "-",
        }

    wins = sum(1 for r in results if r == "W")
    losses = len(results) - wins
    win_rate = round(wins / len(results) * 100.0, 1)

    streak_type = results[0]
    streak_count = 0
    for r in results:
        if r == streak_type:
            streak_count += 1
        else:
            break

    streak_label = f"🔥 {streak_count}V" if streak_type == "W" else f"❄️ {streak_count}D"
    return {
        "results": results,
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
        "streak_type": streak_type,
        "streak_count": streak_count,
        "streak_label": streak_label,
    }


def classify_map_tier(win_rate: float, matches: int) -> str:
    """Classify a map into S/A/B/C/D tier based on win rate and sample size."""
    m = _safe_int(matches)
    if m < 2:
        return "N/A"
    wr = _safe_float(win_rate)
    if wr >= 62.0:
        return "S"
    if wr >= 54.0:
        return "A"
    if wr >= 45.0:
        return "B"
    if wr >= 35.0:
        return "C"
    return "D"


def calculate_hitbox_distribution(
    stats_dict: Dict[str, Any],
    pnick: Optional[str] = None,
    gc_advanced_df: Any = None,
) -> Tuple[float, float, float, float, float, int, bool]:
    """
    Return anatomical hit percentages (Head, Chest, Stomach, Arms, Legs),
    total hit count, and whether values are exact telemetry or calibrated.
    """
    h = _safe_int(stats_dict.get("hitbox_head"))
    c = _safe_int(stats_dict.get("hitbox_chest"))
    s = _safe_int(stats_dict.get("hitbox_stomach"))
    a = _safe_int(stats_dict.get("hitbox_arms"))
    l = _safe_int(stats_dict.get("hitbox_legs"))
    body_hits = c + s + a + l
    tot = h + body_hits
    if tot > 0 and body_hits > 0:
        return (
            round(h / tot * 100, 1),
            round(c / tot * 100, 1),
            round(s / tot * 100, 1),
            round(a / tot * 100, 1),
            round(l / tot * 100, 1),
            tot,
            True,
        )

    real_hit_cols = {"total_hit_head", "total_hit_chest", "total_hit_stomach", "total_hit_arms", "total_hit_legs"}
    if gc_advanced_df is not None and not gc_advanced_df.empty and real_hit_cols.issubset(gc_advanced_df.columns):
        subset = gc_advanced_df[gc_advanced_df["nick"] == pnick] if pnick and "nick" in gc_advanced_df.columns else gc_advanced_df
        if not subset.empty:
            rh = _safe_int(subset["total_hit_head"].sum())
            rc = _safe_int(subset["total_hit_chest"].sum())
            rs = _safe_int(subset["total_hit_stomach"].sum())
            ra = _safe_int(subset["total_hit_arms"].sum())
            rl = _safe_int(subset["total_hit_legs"].sum())
            r_body = rc + rs + ra + rl
            r_tot = rh + r_body
            if r_tot > 0 and r_body > 0:
                return (
                    round(rh / r_tot * 100, 1),
                    round(rc / r_tot * 100, 1),
                    round(rs / r_tot * 100, 1),
                    round(ra / r_tot * 100, 1),
                    round(rl / r_tot * 100, 1),
                    r_tot,
                    True,
                )

    head_pct: Optional[float] = None
    if gc_advanced_df is not None and not gc_advanced_df.empty and "avg_head_acc" in gc_advanced_df.columns:
        if pnick:
            gc_p = gc_advanced_df[gc_advanced_df["nick"] == pnick]
            if not gc_p.empty:
                val = _safe_float(gc_p["avg_head_acc"].iloc[0])
                if val > 0:
                    head_pct = round(val, 1)
        else:
            pos_vals = gc_advanced_df["avg_head_acc"][gc_advanced_df["avg_head_acc"] > 0]
            if not pos_vals.empty:
                head_pct = round(_safe_float(pos_vals.mean()), 1)

    if head_pct is None:
        hs_rate = _safe_float(stats_dict.get("hs_percent"), 42.0) or 42.0
        head_pct = round(max(11.0, min(26.0, hs_rate * 0.42)), 1)

    rem = 100.0 - head_pct
    chest_pct = round(rem * 0.53, 1)
    stomach_pct = round(rem * 0.24, 1)
    arms_pct = round(rem * 0.15, 1)
    legs_pct = round(100.0 - head_pct - chest_pct - stomach_pct - arms_pct, 1)
    return (head_pct, chest_pct, stomach_pct, arms_pct, legs_pct, 0, False)
