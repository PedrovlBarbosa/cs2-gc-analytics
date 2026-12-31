"""Pure, immutable helpers for Gamers Club skill levels, rating ranges, and progress."""

from typing import Any, Dict, Optional, Tuple

# Calibrated from real GC scoreboard level transitions in gc_stats.db
# (e.g. 1829->11 / 1830->12, 2157->14 / 2158->15, 2279->15 / 2280->16, 2413->17).
# Each entry maps level -> (inclusive_min_points, exclusive_max_points_or_None).
GC_LEVEL_THRESHOLDS: Dict[int, Tuple[int, Optional[int]]] = {
    1: (0, 1000),
    2: (1000, 1100),
    3: (1100, 1180),
    4: (1180, 1235),
    5: (1235, 1305),
    6: (1305, 1380),
    7: (1380, 1460),
    8: (1460, 1545),
    9: (1545, 1635),
    10: (1635, 1730),
    11: (1730, 1830),
    12: (1830, 1935),
    13: (1935, 2044),
    14: (2044, 2158),
    15: (2158, 2280),
    16: (2280, 2410),
    17: (2410, 2550),
    18: (2550, 2700),
    19: (2700, 2860),
    20: (2860, 3050),
    21: (3050, None),
}

MAX_GC_LEVEL = 21


def infer_level_from_points(points: int) -> int:
    """Estimate the Gamers Club skill level (1-21) for a rating point total."""
    try:
        pts = int(points or 0)
    except (TypeError, ValueError):
        return 0
    if pts <= 0:
        return 0
    for level in range(1, MAX_GC_LEVEL + 1):
        low, high = GC_LEVEL_THRESHOLDS[level]
        if high is None or low <= pts < high:
            return level
    return MAX_GC_LEVEL


def resolve_current_gc_level(
    current_points: int,
    last_sb_level: Optional[int],
    last_rating_diff: int,
    stored_player_level: Optional[int],
) -> Tuple[int, str]:
    """
    Resolve a player's current GC level and its source label.

    Returns (level, source) where source is one of:
    'scoreboard', 'scoreboard_adjusted', 'player', 'estimated'.
    """
    pts = int(current_points or 0)
    diff = int(last_rating_diff or 0)

    if last_sb_level is not None and 1 <= int(last_sb_level) <= MAX_GC_LEVEL:
        lv = int(last_sb_level)
        low, high = GC_LEVEL_THRESHOLDS[lv]
        if diff > 0 and high is not None and pts >= high and lv < MAX_GC_LEVEL:
            return (lv + 1, "scoreboard_adjusted")
        if diff < 0 and pts < low and lv > 1:
            return (lv - 1, "scoreboard_adjusted")
        return (lv, "scoreboard")

    if stored_player_level is not None and 1 <= int(stored_player_level) <= MAX_GC_LEVEL:
        return (int(stored_player_level), "player")

    return (infer_level_from_points(pts), "estimated")


def compute_level_progress(level: int, current_points: int) -> Dict[str, Any]:
    """Compute progress metadata within a player's estimated GC level range."""
    try:
        lv = int(level or 0)
    except (TypeError, ValueError):
        lv = 0
    try:
        pts = int(current_points or 0)
    except (TypeError, ValueError):
        pts = 0

    if lv not in GC_LEVEL_THRESHOLDS:
        return {
            "min_points": 0,
            "max_points": None,
            "next_level": None,
            "points_above_floor": 0,
            "points_to_next": 0,
            "progress_pct": 0.0,
            "is_max_level": False,
            "range_aligned": False,
        }

    low, high = GC_LEVEL_THRESHOLDS[lv]
    if high is None:
        return {
            "min_points": low,
            "max_points": None,
            "next_level": None,
            "points_above_floor": max(0, pts - low),
            "points_to_next": 0,
            "progress_pct": 100.0,
            "is_max_level": True,
            "range_aligned": pts >= low,
        }

    range_aligned = low <= pts < high
    span = max(1, high - low)
    raw_pct = (pts - low) / span * 100.0
    progress_pct = round(max(0.0, min(100.0, raw_pct)), 1)

    return {
        "min_points": low,
        "max_points": high,
        "next_level": lv + 1,
        "points_above_floor": max(0, pts - low),
        "points_to_next": max(0, high - pts),
        "progress_pct": progress_pct,
        "is_max_level": False,
        "range_aligned": range_aligned,
    }


def get_gc_level_tier(level: int) -> Dict[str, str]:
    """Return tier identifier, PT-BR label, and accent color for a GC skill level."""
    try:
        lv = int(level or 0)
    except (TypeError, ValueError):
        lv = 0

    if lv >= 20:
        return {"tier": "pro", "label": "Elite / Pro", "color": "#f43f5e"}
    if lv >= 16:
        return {"tier": "elite", "label": "Especial", "color": "#facc15"}
    if lv >= 11:
        return {"tier": "advanced", "label": "Avançado", "color": "#38bdf8"}
    if lv >= 6:
        return {"tier": "intermediate", "label": "Intermediário", "color": "#10b981"}
    return {"tier": "beginner", "label": "Iniciante", "color": "#94a3b8"}
