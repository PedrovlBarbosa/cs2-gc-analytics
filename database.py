import json
import sqlite3
from datetime import datetime, timedelta, timezone
import pandas as pd
from typing import List, Dict, Any, Optional

DB_PATH = "gc_stats.db"
BRT_TZ = timezone(timedelta(hours=-3))


def normalize_iso_timestamp_to_utc(raw: Optional[str]) -> str:
    """Normalize an ISO-8601 timestamp string to UTC 'YYYY-MM-DDTHH:MM:SSZ'."""
    if not raw or not isinstance(raw, str):
        return ""
    text = raw.strip()
    if not text:
        return ""
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return ""


def parse_gc_timestamp_to_utc(lobby_data: Optional[Dict[str, Any]]) -> str:
    """Parse Gamers Club lobby timestamp (BRT, UTC-3) into UTC ISO-8601."""
    if not isinstance(lobby_data, dict):
        return ""

    jogos = lobby_data.get("jogos")
    if isinstance(jogos, dict):
        raw_updated = jogos.get("updated_at")
        if isinstance(raw_updated, str) and raw_updated.strip():
            try:
                dt = datetime.strptime(raw_updated.strip(), "%Y-%m-%d %H:%M:%S")
                return dt.replace(tzinfo=BRT_TZ).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                pass

    raw_data = lobby_data.get("data")
    if isinstance(raw_data, str) and raw_data.strip():
        for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
            try:
                dt = datetime.strptime(raw_data.strip(), fmt)
                return dt.replace(tzinfo=BRT_TZ).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                continue

    return ""


def checkpoint_db(db_path: str = DB_PATH) -> None:
    """Flush SQLite WAL changes back into the main database file."""
    conn = get_connection(db_path)
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        conn.commit()
    finally:
        conn.close()

CORE_PLAYERS = [
    'KrannDy', 'Aquarista', 'Art', 'Cherki', 'Death', 'Kinha', 'mch',
    'The merdas', 'Coquinha', 'Allan Daniel', 'Daniel'
]

def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA cache_size=-64000;")
    except Exception:
        pass
    return conn

def init_db(db_path: str = DB_PATH):
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS players (
        player_id INTEGER PRIMARY KEY,
        nick TEXT NOT NULL,
        level INTEGER,
        is_main_user BOOLEAN DEFAULT 0,
        avatar_url TEXT,
        steam_id TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS monthly_stats (
        player_id INTEGER,
        month TEXT,
        platform TEXT DEFAULT 'GC',
        matches INTEGER DEFAULT 0,
        wins INTEGER DEFAULT 0,
        loss INTEGER DEFAULT 0,
        win_rate REAL DEFAULT 0,
        kdr REAL DEFAULT 0,
        adr REAL DEFAULT 0,
        kills INTEGER DEFAULT 0,
        deaths INTEGER DEFAULT 0,
        kast_percent REAL DEFAULT 0,
        multi_kills INTEGER DEFAULT 0,
        first_kills INTEGER DEFAULT 0,
        hs_percent REAL DEFAULT 0,
        bomb_plants INTEGER DEFAULT 0,
        bomb_defuses INTEGER DEFAULT 0,
        hitbox_head INTEGER DEFAULT 0,
        hitbox_chest INTEGER DEFAULT 0,
        hitbox_stomach INTEGER DEFAULT 0,
        hitbox_arms INTEGER DEFAULT 0,
        hitbox_legs INTEGER DEFAULT 0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (player_id, month, platform),
        FOREIGN KEY (player_id) REFERENCES players (player_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        match_id TEXT,
        player_id INTEGER,
        month TEXT,
        team_name_a TEXT,
        score_a INTEGER,
        team_name_b TEXT,
        score_b INTEGER,
        win INTEGER,
        rating_player INTEGER,
        rating_diff INTEGER,
        map TEXT,
        match_type TEXT,
        platform TEXT DEFAULT 'GC',
        kills INTEGER DEFAULT 0,
        deaths INTEGER DEFAULT 0,
        adr REAL DEFAULT 0.0,
        hs_percent REAL DEFAULT 0.0,
        leetify_rating REAL DEFAULT 0.0,
        ct_leetify_rating REAL DEFAULT 0.0,
        t_leetify_rating REAL DEFAULT 0.0,
        reaction_time REAL DEFAULT 0.0,
        preaim REAL DEFAULT 0.0,
        spray_accuracy REAL DEFAULT 0.0,
        counter_strafe_pct REAL DEFAULT 0.0,
        trade_kill_pct REAL DEFAULT 0.0,
        traded_death_pct REAL DEFAULT 0.0,
        flash_duration_avg REAL DEFAULT 0.0,
        he_damage_avg REAL DEFAULT 0.0,
        utility_on_death_avg REAL DEFAULT 0.0,
        played_at TEXT DEFAULT '',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (match_id, player_id),
        FOREIGN KEY (player_id) REFERENCES players (player_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gc_match_insights (
        match_id TEXT PRIMARY KEY,
        match_archetype_key TEXT DEFAULT '',
        match_archetype_params TEXT DEFAULT '{}',
        insights_json TEXT DEFAULT '[]',
        rounds_count INTEGER DEFAULT 0,
        pistol_wins_a INTEGER DEFAULT 0,
        pistol_wins_b INTEGER DEFAULT 0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS leetify_profiles (
        player_id INTEGER PRIMARY KEY,
        steam_id TEXT NOT NULL,
        privacy_mode TEXT DEFAULT '',
        winrate REAL DEFAULT 0.0,
        total_matches INTEGER DEFAULT 0,
        first_match_date TEXT DEFAULT '',
        rank_leetify REAL DEFAULT 0.0,
        rank_premier INTEGER DEFAULT 0,
        rank_faceit INTEGER DEFAULT 0,
        rank_faceit_elo INTEGER DEFAULT 0,
        rank_wingman INTEGER DEFAULT 0,
        rank_renown INTEGER DEFAULT 0,
        competitive_ranks_json TEXT DEFAULT '[]',
        rating_aim REAL DEFAULT 0.0,
        rating_positioning REAL DEFAULT 0.0,
        rating_utility REAL DEFAULT 0.0,
        rating_clutch REAL DEFAULT 0.0,
        rating_opening REAL DEFAULT 0.0,
        rating_ct_leetify REAL DEFAULT 0.0,
        rating_t_leetify REAL DEFAULT 0.0,
        stat_accuracy_enemy_spotted REAL DEFAULT 0.0,
        stat_accuracy_head REAL DEFAULT 0.0,
        stat_counter_strafe REAL DEFAULT 0.0,
        stat_ct_opening_aggression REAL DEFAULT 0.0,
        stat_ct_opening_duel REAL DEFAULT 0.0,
        stat_t_opening_aggression REAL DEFAULT 0.0,
        stat_t_opening_duel REAL DEFAULT 0.0,
        stat_flash_foe_avg_duration REAL DEFAULT 0.0,
        stat_flash_foe_per_flash REAL DEFAULT 0.0,
        stat_flash_friend_per_flash REAL DEFAULT 0.0,
        stat_flash_leading_to_kill REAL DEFAULT 0.0,
        stat_flash_thrown REAL DEFAULT 0.0,
        stat_he_foes_damage_avg REAL DEFAULT 0.0,
        stat_he_friends_damage_avg REAL DEFAULT 0.0,
        stat_preaim REAL DEFAULT 0.0,
        stat_reaction_time_ms REAL DEFAULT 0.0,
        stat_spray_accuracy REAL DEFAULT 0.0,
        stat_trade_kills_pct REAL DEFAULT 0.0,
        stat_traded_deaths_pct REAL DEFAULT 0.0,
        stat_trade_opp_per_round REAL DEFAULT 0.0,
        stat_utility_on_death_avg REAL DEFAULT 0.0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Migrações automáticas para bancos existentes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gc_match_scoreboard (
        match_id TEXT,
        player_id INTEGER,
        nick TEXT,
        level INTEGER,
        avatar_url TEXT,
        team TEXT,
        team_name TEXT,
        is_core_squad INTEGER DEFAULT 0,
        gc_rating REAL DEFAULT 0.0,
        round_swing REAL DEFAULT 0.0,
        kills INTEGER DEFAULT 0,
        assists INTEGER DEFAULT 0,
        deaths INTEGER DEFAULT 0,
        adr REAL DEFAULT 0.0,
        kdr REAL DEFAULT 0.0,
        kast REAL DEFAULT 0.0,
        entry_duels INTEGER DEFAULT 0,
        entry_won INTEGER DEFAULT 0,
        entry_lost INTEGER DEFAULT 0,
        entry_success_rate REAL DEFAULT 0.0,
        entry_per_round REAL DEFAULT 0.0,
        trades_made INTEGER DEFAULT 0,
        traded_deaths INTEGER DEFAULT 0,
        trade_rate REAL DEFAULT 0.0,
        trade_avg_time REAL DEFAULT 0.0,
        clutch_situations INTEGER DEFAULT 0,
        clutch_won INTEGER DEFAULT 0,
        clutch_rate REAL DEFAULT 0.0,
        clutch_1v1_won INTEGER DEFAULT 0,
        clutch_1v1_total INTEGER DEFAULT 0,
        clutch_1vn_won INTEGER DEFAULT 0,
        clutch_1vn_total INTEGER DEFAULT 0,
        clutch_biggest TEXT DEFAULT '-',
        utility_damage INTEGER DEFAULT 0,
        flash_assists INTEGER DEFAULT 0,
        enemies_flashed INTEGER DEFAULT 0,
        grenades_thrown INTEGER DEFAULT 0,
        damage_per_grenade REAL DEFAULT 0.0,
        aim_accuracy REAL DEFAULT 0.0,
        aim_hs_rate REAL DEFAULT 0.0,
        aim_head_acc REAL DEFAULT 0.0,
        aim_kpr REAL DEFAULT 0.0,
        main_weapon TEXT DEFAULT '',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (match_id, player_id)
    )
    """)

    new_gc_col_migrations = {
        "solo_isolated_t": "REAL DEFAULT 0.0",
        "solo_isolated_ct": "REAL DEFAULT 0.0",
        "solo_kills": "INTEGER DEFAULT 0",
        "solo_kills_per_round": "REAL DEFAULT 0.0",
        "profile_opening": "REAL DEFAULT 0.0",
        "profile_trading": "REAL DEFAULT 0.0",
        "profile_closing": "REAL DEFAULT 0.0",
        "profile_sniping": "REAL DEFAULT 0.0",
        "profile_utility": "REAL DEFAULT 0.0",
        "profile_fragging": "REAL DEFAULT 0.0",
        "profile_solo": "REAL DEFAULT 0.0",
        "archetype_key": "TEXT DEFAULT ''",
        "archetype_tier": "TEXT DEFAULT ''",
        "archetype_value": "REAL DEFAULT 0.0",
        "entry_won_ct": "INTEGER DEFAULT 0",
        "entry_total_ct": "INTEGER DEFAULT 0",
        "entry_won_t": "INTEGER DEFAULT 0",
        "entry_total_t": "INTEGER DEFAULT 0",
        "rounds_won_after_opening": "INTEGER DEFAULT 0",
        "opening_deaths": "INTEGER DEFAULT 0",
        "untraded_deaths": "INTEGER DEFAULT 0",
        "trades_ct": "INTEGER DEFAULT 0",
        "trades_t": "INTEGER DEFAULT 0",
        "allies_flashed": "INTEGER DEFAULT 0",
        "flashes_thrown": "INTEGER DEFAULT 0",
        "smokes_thrown": "INTEGER DEFAULT 0",
        "aim_shots": "INTEGER DEFAULT 0",
        "hit_head": "INTEGER DEFAULT 0",
        "hit_chest": "INTEGER DEFAULT 0",
        "hit_stomach": "INTEGER DEFAULT 0",
        "hit_arms": "INTEGER DEFAULT 0",
        "hit_legs": "INTEGER DEFAULT 0",
        "rounds_played": "INTEGER DEFAULT 0",
        "rounds_survived": "INTEGER DEFAULT 0",
        "multi_2k": "INTEGER DEFAULT 0",
        "multi_3k": "INTEGER DEFAULT 0",
        "multi_4k": "INTEGER DEFAULT 0",
        "multi_5k": "INTEGER DEFAULT 0",
        "rating_points": "INTEGER DEFAULT 0",
        "has_win_streak": "INTEGER DEFAULT 0",
        "clutch_details_json": "TEXT DEFAULT '[]'",
    }
    cursor.execute("PRAGMA table_info(gc_match_scoreboard)")
    existing_sb_cols = {row[1] for row in cursor.fetchall()}
    for col, c_type in new_gc_col_migrations.items():
        if col not in existing_sb_cols:
            cursor.execute(f"ALTER TABLE gc_match_scoreboard ADD COLUMN {col} {c_type}")

    insight_col_migrations = {
        "prob_win_a": "REAL DEFAULT 0.0",
        "prob_win_b": "REAL DEFAULT 0.0",
        "demo_url": "TEXT DEFAULT ''",
        "rounds_json": "TEXT DEFAULT '[]'",
    }
    cursor.execute("PRAGMA table_info(gc_match_insights)")
    existing_ins_cols = {row[1] for row in cursor.fetchall()}
    for col, c_type in insight_col_migrations.items():
        if col not in existing_ins_cols:
            cursor.execute(f"ALTER TABLE gc_match_insights ADD COLUMN {col} {c_type}")

    cursor.execute("PRAGMA table_info(matches)")
    existing_match_cols = {row[1] for row in cursor.fetchall()}
    match_migrations = {
        "leetify_rating": "REAL DEFAULT 0.0",
        "ct_leetify_rating": "REAL DEFAULT 0.0",
        "t_leetify_rating": "REAL DEFAULT 0.0",
        "reaction_time": "REAL DEFAULT 0.0",
        "preaim": "REAL DEFAULT 0.0",
        "spray_accuracy": "REAL DEFAULT 0.0",
        "counter_strafe_pct": "REAL DEFAULT 0.0",
        "trade_kill_pct": "REAL DEFAULT 0.0",
        "traded_death_pct": "REAL DEFAULT 0.0",
        "flash_duration_avg": "REAL DEFAULT 0.0",
        "he_damage_avg": "REAL DEFAULT 0.0",
        "utility_on_death_avg": "REAL DEFAULT 0.0",
        # Novas estatísticas nativas da Gamers Club
        "entry_duels": "INTEGER DEFAULT 0",
        "entry_won": "INTEGER DEFAULT 0",
        "entry_lost": "INTEGER DEFAULT 0",
        "entry_success_rate": "REAL DEFAULT 0.0",
        "entry_per_round": "REAL DEFAULT 0.0",
        "trades_made": "INTEGER DEFAULT 0",
        "traded_deaths": "INTEGER DEFAULT 0",
        "trade_rate": "REAL DEFAULT 0.0",
        "trade_avg_time": "REAL DEFAULT 0.0",
        "clutch_situations": "INTEGER DEFAULT 0",
        "clutch_won": "INTEGER DEFAULT 0",
        "clutch_rate": "REAL DEFAULT 0.0",
        "clutch_1v1_won": "INTEGER DEFAULT 0",
        "clutch_1v1_total": "INTEGER DEFAULT 0",
        "clutch_1vn_won": "INTEGER DEFAULT 0",
        "clutch_1vn_total": "INTEGER DEFAULT 0",
        "clutch_biggest": "TEXT DEFAULT '-'",
        "utility_damage": "INTEGER DEFAULT 0",
        "flash_assists": "INTEGER DEFAULT 0",
        "enemies_flashed": "INTEGER DEFAULT 0",
        "grenades_thrown": "INTEGER DEFAULT 0",
        "damage_per_grenade": "REAL DEFAULT 0.0",
        "aim_accuracy": "REAL DEFAULT 0.0",
        "aim_hs_rate": "REAL DEFAULT 0.0",
        "aim_head_acc": "REAL DEFAULT 0.0",
        "aim_kpr": "REAL DEFAULT 0.0",
        "main_weapon": "TEXT DEFAULT ''",
        "gc_rating": "REAL DEFAULT 0.0",
        "round_swing": "REAL DEFAULT 0.0",
        "played_at": "TEXT DEFAULT ''",
        # Campos expandidos da GC (solo, perfil 7 pilares, arquétipos, hitboxes reais, multi-kills)
        **new_gc_col_migrations,
        # Campos expandidos do Leetify PlayerStats
        "accuracy_enemy_spotted": "REAL DEFAULT 0.0",
        "accuracy_head": "REAL DEFAULT 0.0",
        "accuracy_general": "REAL DEFAULT 0.0",
        "flash_leading_to_kill": "INTEGER DEFAULT 0",
        "flash_hit_foe": "INTEGER DEFAULT 0",
        "flash_hit_friend": "INTEGER DEFAULT 0",
        "flash_thrown_leetify": "INTEGER DEFAULT 0",
        "flash_assist_leetify": "INTEGER DEFAULT 0",
        "he_friends_damage_avg": "REAL DEFAULT 0.0",
        "he_thrown_leetify": "INTEGER DEFAULT 0",
        "molotov_thrown_leetify": "INTEGER DEFAULT 0",
        "smoke_thrown_leetify": "INTEGER DEFAULT 0",
        "rounds_survived_pct": "REAL DEFAULT 0.0",
        "trade_kill_opp_per_round": "REAL DEFAULT 0.0",
        "trade_kill_attempts_pct": "REAL DEFAULT 0.0",
        "traded_death_attempts_pct": "REAL DEFAULT 0.0",
        "mvps": "INTEGER DEFAULT 0",
        "leetify_2k": "INTEGER DEFAULT 0",
        "leetify_3k": "INTEGER DEFAULT 0",
        "leetify_4k": "INTEGER DEFAULT 0",
        "leetify_5k": "INTEGER DEFAULT 0",
        # Campos expandidos v2/v3 do Leetify (bans, friendly fire, contagens brutas)
        "has_banned_player": "INTEGER DEFAULT 0",
        "leetify_assists": "INTEGER DEFAULT 0",
        "leetify_damage": "INTEGER DEFAULT 0",
        "leetify_rounds_count": "INTEGER DEFAULT 0",
        "leetify_rounds_won": "INTEGER DEFAULT 0",
        "leetify_rounds_lost": "INTEGER DEFAULT 0",
        "leetify_rounds_survived": "INTEGER DEFAULT 0",
        "shots_fired_leetify": "INTEGER DEFAULT 0",
        "shots_fired_enemy_spotted": "INTEGER DEFAULT 0",
        "shots_hit_foe": "INTEGER DEFAULT 0",
        "shots_hit_foe_head": "INTEGER DEFAULT 0",
        "shots_hit_friend": "INTEGER DEFAULT 0",
        "shots_hit_friend_head": "INTEGER DEFAULT 0",
        "cs_shots_good": "INTEGER DEFAULT 0",
        "cs_shots_bad": "INTEGER DEFAULT 0",
        "trade_kill_opps": "INTEGER DEFAULT 0",
        "trade_kill_attempts_cnt": "INTEGER DEFAULT 0",
        "trade_kills_succeed": "INTEGER DEFAULT 0",
        "traded_death_opps": "INTEGER DEFAULT 0",
        "traded_death_attempts_cnt": "INTEGER DEFAULT 0",
        "traded_deaths_succeed": "INTEGER DEFAULT 0",
    }
    for col, c_type in match_migrations.items():
        if col not in existing_match_cols:
            cursor.execute(f"ALTER TABLE matches ADD COLUMN {col} {c_type}")

    lp_col_migrations = {
        "bans_json": "TEXT DEFAULT '[]'",
        "recent_teammates_json": "TEXT DEFAULT '[]'",
        "recent_matches_json": "TEXT DEFAULT '[]'",
    }
    cursor.execute("PRAGMA table_info(leetify_profiles)")
    existing_lp_cols = {row[1] for row in cursor.fetchall()}
    for col, c_type in lp_col_migrations.items():
        if col not in existing_lp_cols:
            cursor.execute(f"ALTER TABLE leetify_profiles ADD COLUMN {col} {c_type}")

    cursor.execute("PRAGMA table_info(monthly_stats)")
    existing_m_cols = {row[1] for row in cursor.fetchall()}
    monthly_migrations = {
        "leetify_rating": "REAL DEFAULT 0.0",
        "reaction_time": "REAL DEFAULT 0.0",
        "preaim": "REAL DEFAULT 0.0",
        "spray_accuracy": "REAL DEFAULT 0.0",
        "counter_strafe_pct": "REAL DEFAULT 0.0",
        "trade_kill_pct": "REAL DEFAULT 0.0",
        "flash_duration_avg": "REAL DEFAULT 0.0",
        "utility_on_death_avg": "REAL DEFAULT 0.0"
    }
    for col, c_type in monthly_migrations.items():
        if col not in existing_m_cols:
            cursor.execute(f"ALTER TABLE monthly_stats ADD COLUMN {col} {c_type}")

    # Índices para acelerar drasticamente consultas e filtros
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_matches_player_month_plat ON matches(player_id, month, platform);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_matches_match_id ON matches(match_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_matches_platform ON matches(platform);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_monthly_stats_plat_month ON monthly_stats(platform, month);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_gc_scoreboard_mid ON gc_match_scoreboard(match_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_matches_month_played_at ON matches(month, played_at);")

    conn.commit()
    conn.close()

def get_known_match_ids(player_id: int, month = None, db_path: str = DB_PATH) -> set:
    """Retorna o conjunto de IDs de partidas já salvas no banco para o jogador."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    if month:
        cursor.execute("SELECT match_id FROM matches WHERE player_id = ? AND month = ?", (player_id, month))
    else:
        cursor.execute("SELECT match_id FROM matches WHERE player_id = ?", (player_id,))
    rows = cursor.fetchall()
    conn.close()
    result = set()
    for row in rows:
        val = row[0]
        result.add(val)
        result.add(str(val))
        try:
            result.add(int(val))
        except (ValueError, TypeError):
            pass
    return result

def save_player(player: Dict[str, Any], db_path: str = DB_PATH):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO players (player_id, nick, level, is_main_user, avatar_url, steam_id, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(player_id) DO UPDATE SET
        nick = excluded.nick,
        level = COALESCE(excluded.level, players.level),
        is_main_user = excluded.is_main_user,
        avatar_url = excluded.avatar_url,
        steam_id = COALESCE(excluded.steam_id, players.steam_id),
        updated_at = CURRENT_TIMESTAMP
    """, (
        player["player_id"],
        player["nick"],
        player.get("level"),
        player.get("is_main_user", 0),
        player.get("avatar_url", ""),
        player.get("steam_id")
    ))
    conn.commit()
    conn.close()

def save_monthly_stats(stats: Dict[str, Any], db_path: str = DB_PATH):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO monthly_stats (
        player_id, month, platform, matches, wins, loss, win_rate, kdr, adr,
        kills, deaths, kast_percent, multi_kills, first_kills, hs_percent,
        bomb_plants, bomb_defuses, hitbox_head, hitbox_chest, hitbox_stomach,
        hitbox_arms, hitbox_legs, updated_at
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(player_id, month, platform) DO UPDATE SET
        matches = excluded.matches,
        wins = excluded.wins,
        loss = excluded.loss,
        win_rate = excluded.win_rate,
        kdr = excluded.kdr,
        adr = excluded.adr,
        kills = excluded.kills,
        deaths = excluded.deaths,
        kast_percent = excluded.kast_percent,
        multi_kills = excluded.multi_kills,
        first_kills = excluded.first_kills,
        hs_percent = excluded.hs_percent,
        bomb_plants = excluded.bomb_plants,
        bomb_defuses = excluded.bomb_defuses,
        hitbox_head = excluded.hitbox_head,
        hitbox_chest = excluded.hitbox_chest,
        hitbox_stomach = excluded.hitbox_stomach,
        hitbox_arms = excluded.hitbox_arms,
        hitbox_legs = excluded.hitbox_legs,
        updated_at = CURRENT_TIMESTAMP
    """, (
        stats["player_id"],
        stats["month"],
        stats.get("platform", "GC"),
        stats.get("matches", 0),
        stats.get("wins", 0),
        stats.get("loss", 0),
        stats.get("win_rate", 0.0),
        stats.get("kdr", 0.0),
        stats.get("adr", 0.0),
        stats.get("kills", 0),
        stats.get("deaths", 0),
        stats.get("kast_percent", 0.0),
        stats.get("multi_kills", 0),
        stats.get("first_kills", 0),
        stats.get("hs_percent", 0.0),
        stats.get("bomb_plants", 0),
        stats.get("bomb_defuses", 0),
        stats.get("hitbox_head", 0),
        stats.get("hitbox_chest", 0),
        stats.get("hitbox_stomach", 0),
        stats.get("hitbox_arms", 0),
        stats.get("hitbox_legs", 0)
    ))
    conn.commit()
    conn.close()

def save_matches(matches_list: List[Dict[str, Any]], db_path: str = DB_PATH):
    if not matches_list:
        return
    valid_matches = [
        m for m in matches_list
        if m.get("match_id") is not None and str(m.get("match_id")).strip() not in ("", "None")
    ]
    if not valid_matches:
        return
    conn = get_connection(db_path)
    cursor = conn.cursor()
    for m in valid_matches:
        played_at = normalize_iso_timestamp_to_utc(m.get("played_at", ""))
        cursor.execute("""
        INSERT INTO matches (
            match_id, player_id, month, team_name_a, score_a,
            team_name_b, score_b, win, rating_player, rating_diff,
            map, match_type, platform, kills, deaths, adr, hs_percent,
            leetify_rating, ct_leetify_rating, t_leetify_rating,
            reaction_time, preaim, spray_accuracy, counter_strafe_pct,
            trade_kill_pct, traded_death_pct, flash_duration_avg,
            he_damage_avg, utility_on_death_avg,
            accuracy_enemy_spotted, accuracy_head, accuracy_general,
            flash_leading_to_kill, flash_hit_foe, flash_hit_friend,
            flash_thrown_leetify, flash_assist_leetify,
            he_friends_damage_avg, he_thrown_leetify, molotov_thrown_leetify, smoke_thrown_leetify,
            rounds_survived_pct, trade_kill_opp_per_round, trade_kill_attempts_pct, traded_death_attempts_pct,
            mvps, leetify_2k, leetify_3k, leetify_4k, leetify_5k,
            has_banned_player, leetify_assists, leetify_damage,
            leetify_rounds_count, leetify_rounds_won, leetify_rounds_lost, leetify_rounds_survived,
            shots_fired_leetify, shots_fired_enemy_spotted,
            shots_hit_foe, shots_hit_foe_head, shots_hit_friend, shots_hit_friend_head,
            cs_shots_good, cs_shots_bad,
            trade_kill_opps, trade_kill_attempts_cnt, trade_kills_succeed,
            traded_death_opps, traded_death_attempts_cnt, traded_deaths_succeed,
            played_at, updated_at
        )
        VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, CURRENT_TIMESTAMP
        )
        ON CONFLICT(match_id, player_id) DO UPDATE SET
            month = excluded.month,
            team_name_a = excluded.team_name_a,
            score_a = excluded.score_a,
            team_name_b = excluded.team_name_b,
            score_b = excluded.score_b,
            win = excluded.win,
            rating_player = excluded.rating_player,
            rating_diff = excluded.rating_diff,
            map = excluded.map,
            match_type = excluded.match_type,
            platform = excluded.platform,
            kills = CASE WHEN excluded.kills > 0 THEN excluded.kills ELSE matches.kills END,
            deaths = CASE WHEN excluded.deaths > 0 THEN excluded.deaths ELSE matches.deaths END,
            adr = CASE WHEN excluded.adr > 0.0 THEN excluded.adr ELSE matches.adr END,
            hs_percent = CASE WHEN excluded.hs_percent > 0.0 THEN excluded.hs_percent ELSE matches.hs_percent END,
            leetify_rating = CASE WHEN excluded.leetify_rating != 0.0 THEN excluded.leetify_rating ELSE matches.leetify_rating END,
            ct_leetify_rating = CASE WHEN excluded.ct_leetify_rating != 0.0 THEN excluded.ct_leetify_rating ELSE matches.ct_leetify_rating END,
            t_leetify_rating = CASE WHEN excluded.t_leetify_rating != 0.0 THEN excluded.t_leetify_rating ELSE matches.t_leetify_rating END,
            reaction_time = CASE WHEN excluded.reaction_time > 0.0 THEN excluded.reaction_time ELSE matches.reaction_time END,
            preaim = CASE WHEN excluded.preaim > 0.0 THEN excluded.preaim ELSE matches.preaim END,
            spray_accuracy = CASE WHEN excluded.spray_accuracy > 0.0 THEN excluded.spray_accuracy ELSE matches.spray_accuracy END,
            counter_strafe_pct = CASE WHEN excluded.counter_strafe_pct > 0.0 THEN excluded.counter_strafe_pct ELSE matches.counter_strafe_pct END,
            trade_kill_pct = CASE WHEN excluded.trade_kill_pct > 0.0 THEN excluded.trade_kill_pct ELSE matches.trade_kill_pct END,
            traded_death_pct = CASE WHEN excluded.traded_death_pct > 0.0 THEN excluded.traded_death_pct ELSE matches.traded_death_pct END,
            flash_duration_avg = CASE WHEN excluded.flash_duration_avg > 0.0 THEN excluded.flash_duration_avg ELSE matches.flash_duration_avg END,
            he_damage_avg = CASE WHEN excluded.he_damage_avg > 0.0 THEN excluded.he_damage_avg ELSE matches.he_damage_avg END,
            utility_on_death_avg = CASE WHEN excluded.utility_on_death_avg > 0.0 THEN excluded.utility_on_death_avg ELSE matches.utility_on_death_avg END,
            accuracy_enemy_spotted = CASE WHEN excluded.accuracy_enemy_spotted > 0.0 THEN excluded.accuracy_enemy_spotted ELSE matches.accuracy_enemy_spotted END,
            accuracy_head = CASE WHEN excluded.accuracy_head > 0.0 THEN excluded.accuracy_head ELSE matches.accuracy_head END,
            accuracy_general = CASE WHEN excluded.accuracy_general > 0.0 THEN excluded.accuracy_general ELSE matches.accuracy_general END,
            flash_leading_to_kill = CASE WHEN excluded.flash_leading_to_kill > 0 THEN excluded.flash_leading_to_kill ELSE matches.flash_leading_to_kill END,
            flash_hit_foe = CASE WHEN excluded.flash_hit_foe > 0 THEN excluded.flash_hit_foe ELSE matches.flash_hit_foe END,
            flash_hit_friend = CASE WHEN excluded.flash_hit_friend > 0 THEN excluded.flash_hit_friend ELSE matches.flash_hit_friend END,
            flash_thrown_leetify = CASE WHEN excluded.flash_thrown_leetify > 0 THEN excluded.flash_thrown_leetify ELSE matches.flash_thrown_leetify END,
            flash_assist_leetify = CASE WHEN excluded.flash_assist_leetify > 0 THEN excluded.flash_assist_leetify ELSE matches.flash_assist_leetify END,
            he_friends_damage_avg = CASE WHEN excluded.he_friends_damage_avg > 0.0 THEN excluded.he_friends_damage_avg ELSE matches.he_friends_damage_avg END,
            he_thrown_leetify = CASE WHEN excluded.he_thrown_leetify > 0 THEN excluded.he_thrown_leetify ELSE matches.he_thrown_leetify END,
            molotov_thrown_leetify = CASE WHEN excluded.molotov_thrown_leetify > 0 THEN excluded.molotov_thrown_leetify ELSE matches.molotov_thrown_leetify END,
            smoke_thrown_leetify = CASE WHEN excluded.smoke_thrown_leetify > 0 THEN excluded.smoke_thrown_leetify ELSE matches.smoke_thrown_leetify END,
            rounds_survived_pct = CASE WHEN excluded.rounds_survived_pct > 0.0 THEN excluded.rounds_survived_pct ELSE matches.rounds_survived_pct END,
            trade_kill_opp_per_round = CASE WHEN excluded.trade_kill_opp_per_round > 0.0 THEN excluded.trade_kill_opp_per_round ELSE matches.trade_kill_opp_per_round END,
            trade_kill_attempts_pct = CASE WHEN excluded.trade_kill_attempts_pct > 0.0 THEN excluded.trade_kill_attempts_pct ELSE matches.trade_kill_attempts_pct END,
            traded_death_attempts_pct = CASE WHEN excluded.traded_death_attempts_pct > 0.0 THEN excluded.traded_death_attempts_pct ELSE matches.traded_death_attempts_pct END,
            mvps = CASE WHEN excluded.mvps > 0 THEN excluded.mvps ELSE matches.mvps END,
            leetify_2k = CASE WHEN excluded.leetify_2k > 0 THEN excluded.leetify_2k ELSE matches.leetify_2k END,
            leetify_3k = CASE WHEN excluded.leetify_3k > 0 THEN excluded.leetify_3k ELSE matches.leetify_3k END,
            leetify_4k = CASE WHEN excluded.leetify_4k > 0 THEN excluded.leetify_4k ELSE matches.leetify_4k END,
            leetify_5k = CASE WHEN excluded.leetify_5k > 0 THEN excluded.leetify_5k ELSE matches.leetify_5k END,
            has_banned_player = CASE WHEN excluded.has_banned_player > 0 THEN excluded.has_banned_player ELSE matches.has_banned_player END,
            leetify_assists = CASE WHEN excluded.leetify_assists > 0 THEN excluded.leetify_assists ELSE matches.leetify_assists END,
            leetify_damage = CASE WHEN excluded.leetify_damage > 0 THEN excluded.leetify_damage ELSE matches.leetify_damage END,
            leetify_rounds_count = CASE WHEN excluded.leetify_rounds_count > 0 THEN excluded.leetify_rounds_count ELSE matches.leetify_rounds_count END,
            leetify_rounds_won = CASE WHEN excluded.leetify_rounds_won > 0 THEN excluded.leetify_rounds_won ELSE matches.leetify_rounds_won END,
            leetify_rounds_lost = CASE WHEN excluded.leetify_rounds_lost > 0 THEN excluded.leetify_rounds_lost ELSE matches.leetify_rounds_lost END,
            leetify_rounds_survived = CASE WHEN excluded.leetify_rounds_survived > 0 THEN excluded.leetify_rounds_survived ELSE matches.leetify_rounds_survived END,
            shots_fired_leetify = CASE WHEN excluded.shots_fired_leetify > 0 THEN excluded.shots_fired_leetify ELSE matches.shots_fired_leetify END,
            shots_fired_enemy_spotted = CASE WHEN excluded.shots_fired_enemy_spotted > 0 THEN excluded.shots_fired_enemy_spotted ELSE matches.shots_fired_enemy_spotted END,
            shots_hit_foe = CASE WHEN excluded.shots_hit_foe > 0 THEN excluded.shots_hit_foe ELSE matches.shots_hit_foe END,
            shots_hit_foe_head = CASE WHEN excluded.shots_hit_foe_head > 0 THEN excluded.shots_hit_foe_head ELSE matches.shots_hit_foe_head END,
            shots_hit_friend = CASE WHEN excluded.shots_hit_friend > 0 THEN excluded.shots_hit_friend ELSE matches.shots_hit_friend END,
            shots_hit_friend_head = CASE WHEN excluded.shots_hit_friend_head > 0 THEN excluded.shots_hit_friend_head ELSE matches.shots_hit_friend_head END,
            cs_shots_good = CASE WHEN excluded.cs_shots_good > 0 THEN excluded.cs_shots_good ELSE matches.cs_shots_good END,
            cs_shots_bad = CASE WHEN excluded.cs_shots_bad > 0 THEN excluded.cs_shots_bad ELSE matches.cs_shots_bad END,
            trade_kill_opps = CASE WHEN excluded.trade_kill_opps > 0 THEN excluded.trade_kill_opps ELSE matches.trade_kill_opps END,
            trade_kill_attempts_cnt = CASE WHEN excluded.trade_kill_attempts_cnt > 0 THEN excluded.trade_kill_attempts_cnt ELSE matches.trade_kill_attempts_cnt END,
            trade_kills_succeed = CASE WHEN excluded.trade_kills_succeed > 0 THEN excluded.trade_kills_succeed ELSE matches.trade_kills_succeed END,
            traded_death_opps = CASE WHEN excluded.traded_death_opps > 0 THEN excluded.traded_death_opps ELSE matches.traded_death_opps END,
            traded_death_attempts_cnt = CASE WHEN excluded.traded_death_attempts_cnt > 0 THEN excluded.traded_death_attempts_cnt ELSE matches.traded_death_attempts_cnt END,
            traded_deaths_succeed = CASE WHEN excluded.traded_deaths_succeed > 0 THEN excluded.traded_deaths_succeed ELSE matches.traded_deaths_succeed END,
            played_at = CASE WHEN excluded.played_at != '' THEN excluded.played_at ELSE matches.played_at END,
            updated_at = CURRENT_TIMESTAMP
        """, (
            str(m["match_id"]),
            m["player_id"],
            m["month"],
            m.get("team_name_a", ""),
            m.get("score_a", 0),
            m.get("team_name_b", ""),
            m.get("score_b", 0),
            m.get("win", 0),
            m.get("rating_player", 0),
            m.get("rating_diff", 0),
            m.get("map", ""),
            m.get("match_type", "lobby"),
            m.get("platform", "GC"),
            m.get("kills", 0),
            m.get("deaths", 0),
            m.get("adr", 0.0),
            m.get("hs_percent", 0.0),
            m.get("leetify_rating", 0.0),
            m.get("ct_leetify_rating", 0.0),
            m.get("t_leetify_rating", 0.0),
            m.get("reaction_time", 0.0),
            m.get("preaim", 0.0),
            m.get("spray_accuracy", 0.0),
            m.get("counter_strafe_pct", 0.0),
            m.get("trade_kill_pct", 0.0),
            m.get("traded_death_pct", 0.0),
            m.get("flash_duration_avg", 0.0),
            m.get("he_damage_avg", 0.0),
            m.get("utility_on_death_avg", 0.0),
            m.get("accuracy_enemy_spotted", 0.0),
            m.get("accuracy_head", 0.0),
            m.get("accuracy_general", 0.0),
            m.get("flash_leading_to_kill", 0),
            m.get("flash_hit_foe", 0),
            m.get("flash_hit_friend", 0),
            m.get("flash_thrown_leetify", 0),
            m.get("flash_assist_leetify", 0),
            m.get("he_friends_damage_avg", 0.0),
            m.get("he_thrown_leetify", 0),
            m.get("molotov_thrown_leetify", 0),
            m.get("smoke_thrown_leetify", 0),
            m.get("rounds_survived_pct", 0.0),
            m.get("trade_kill_opp_per_round", 0.0),
            m.get("trade_kill_attempts_pct", 0.0),
            m.get("traded_death_attempts_pct", 0.0),
            m.get("mvps", 0),
            m.get("leetify_2k", 0),
            m.get("leetify_3k", 0),
            m.get("leetify_4k", 0),
            m.get("leetify_5k", 0),
            m.get("has_banned_player", 0),
            m.get("leetify_assists", 0),
            m.get("leetify_damage", 0),
            m.get("leetify_rounds_count", 0),
            m.get("leetify_rounds_won", 0),
            m.get("leetify_rounds_lost", 0),
            m.get("leetify_rounds_survived", 0),
            m.get("shots_fired_leetify", 0),
            m.get("shots_fired_enemy_spotted", 0),
            m.get("shots_hit_foe", 0),
            m.get("shots_hit_foe_head", 0),
            m.get("shots_hit_friend", 0),
            m.get("shots_hit_friend_head", 0),
            m.get("cs_shots_good", 0),
            m.get("cs_shots_bad", 0),
            m.get("trade_kill_opps", 0),
            m.get("trade_kill_attempts_cnt", 0),
            m.get("trade_kills_succeed", 0),
            m.get("traded_death_opps", 0),
            m.get("traded_death_attempts_cnt", 0),
            m.get("traded_deaths_succeed", 0),
            played_at
        ))
    conn.commit()
    conn.close()


def backfill_match_played_at(match_id: str, played_at: str, db_path: str = DB_PATH) -> bool:
    """Populate played_at for rows of match_id that do not have a timestamp yet."""
    normalized = normalize_iso_timestamp_to_utc(played_at)
    if not normalized or not match_id:
        return False
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE matches SET played_at = ? WHERE match_id = ? AND (played_at IS NULL OR played_at = '')",
            (normalized, str(match_id)),
        )
        changed = cursor.rowcount > 0
        conn.commit()
        return changed
    finally:
        conn.close()


def enrich_gc_match_telemetry(match_id: str, player_id: int, telemetry: Dict[str, Any], db_path: str = DB_PATH) -> bool:
    """
    Enriquece com segurança uma partida da Gamers Club apenas com as métricas telemétricas da Leetify,
    sem alterar o placar original (score_a/score_b), vitória/derrota (win), ratings da GC ou updated_at.
    Retorna True somente se alguma linha do banco foi efetivamente atualizada.
    """
    played_at = normalize_iso_timestamp_to_utc(telemetry.get("played_at", ""))
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT reaction_time, leetify_rating, counter_strafe_pct, played_at, accuracy_enemy_spotted,
                   shots_fired_leetify, has_banned_player
            FROM matches
            WHERE match_id = ? AND player_id = ?
            """,
            (str(match_id), player_id),
        )
        existing = cursor.fetchone()
        if existing is None:
            return False

        has_telemetry = (
            float(existing[0] or 0.0) > 0.0
            or float(existing[1] or 0.0) != 0.0
            or float(existing[2] or 0.0) > 0.0
        )
        has_new_telemetry = float(existing[4] or 0.0) > 0.0
        incoming_has_new = float(telemetry.get("accuracy_enemy_spotted", 0.0) or 0.0) > 0.0
        has_extended = int(existing[5] or 0) > 0
        incoming_has_extended = int(telemetry.get("shots_fired_leetify", 0) or 0) > 0
        existing_banned = int(existing[6] or 0)
        incoming_banned = int(telemetry.get("has_banned_player", 0) or 0)
        existing_played_at = (existing[3] or "").strip()
        needs_played_at = bool(played_at and not existing_played_at)

        updated = False
        if (
            not has_telemetry
            or needs_played_at
            or (incoming_has_new and not has_new_telemetry)
            or (incoming_has_extended and not has_extended)
            or (incoming_banned > 0 and existing_banned == 0)
        ):
            cursor.execute("""
            UPDATE matches SET
                kills = CASE WHEN ? > 0 THEN ? ELSE kills END,
                deaths = CASE WHEN ? > 0 THEN ? ELSE deaths END,
                adr = CASE WHEN ? > 0.0 THEN ? ELSE adr END,
                hs_percent = CASE WHEN ? > 0.0 THEN ? ELSE hs_percent END,
                leetify_rating = CASE WHEN ? != 0.0 THEN ? ELSE leetify_rating END,
                ct_leetify_rating = CASE WHEN ? != 0.0 THEN ? ELSE ct_leetify_rating END,
                t_leetify_rating = CASE WHEN ? != 0.0 THEN ? ELSE t_leetify_rating END,
                reaction_time = CASE WHEN ? > 0.0 THEN ? ELSE reaction_time END,
                preaim = CASE WHEN ? > 0.0 THEN ? ELSE preaim END,
                spray_accuracy = CASE WHEN ? > 0.0 THEN ? ELSE spray_accuracy END,
                counter_strafe_pct = CASE WHEN ? > 0.0 THEN ? ELSE counter_strafe_pct END,
                trade_kill_pct = CASE WHEN ? > 0.0 THEN ? ELSE trade_kill_pct END,
                traded_death_pct = CASE WHEN ? > 0.0 THEN ? ELSE traded_death_pct END,
                flash_duration_avg = CASE WHEN ? > 0.0 THEN ? ELSE flash_duration_avg END,
                he_damage_avg = CASE WHEN ? > 0.0 THEN ? ELSE he_damage_avg END,
                utility_on_death_avg = CASE WHEN ? > 0.0 THEN ? ELSE utility_on_death_avg END,
                accuracy_enemy_spotted = CASE WHEN ? > 0.0 THEN ? ELSE accuracy_enemy_spotted END,
                accuracy_head = CASE WHEN ? > 0.0 THEN ? ELSE accuracy_head END,
                accuracy_general = CASE WHEN ? > 0.0 THEN ? ELSE accuracy_general END,
                flash_leading_to_kill = CASE WHEN ? > 0 THEN ? ELSE flash_leading_to_kill END,
                flash_hit_foe = CASE WHEN ? > 0 THEN ? ELSE flash_hit_foe END,
                flash_hit_friend = CASE WHEN ? > 0 THEN ? ELSE flash_hit_friend END,
                flash_thrown_leetify = CASE WHEN ? > 0 THEN ? ELSE flash_thrown_leetify END,
                flash_assist_leetify = CASE WHEN ? > 0 THEN ? ELSE flash_assist_leetify END,
                he_friends_damage_avg = CASE WHEN ? > 0.0 THEN ? ELSE he_friends_damage_avg END,
                he_thrown_leetify = CASE WHEN ? > 0 THEN ? ELSE he_thrown_leetify END,
                molotov_thrown_leetify = CASE WHEN ? > 0 THEN ? ELSE molotov_thrown_leetify END,
                smoke_thrown_leetify = CASE WHEN ? > 0 THEN ? ELSE smoke_thrown_leetify END,
                rounds_survived_pct = CASE WHEN ? > 0.0 THEN ? ELSE rounds_survived_pct END,
                trade_kill_opp_per_round = CASE WHEN ? > 0.0 THEN ? ELSE trade_kill_opp_per_round END,
                trade_kill_attempts_pct = CASE WHEN ? > 0.0 THEN ? ELSE trade_kill_attempts_pct END,
                traded_death_attempts_pct = CASE WHEN ? > 0.0 THEN ? ELSE traded_death_attempts_pct END,
                mvps = CASE WHEN ? > 0 THEN ? ELSE mvps END,
                leetify_2k = CASE WHEN ? > 0 THEN ? ELSE leetify_2k END,
                leetify_3k = CASE WHEN ? > 0 THEN ? ELSE leetify_3k END,
                leetify_4k = CASE WHEN ? > 0 THEN ? ELSE leetify_4k END,
                leetify_5k = CASE WHEN ? > 0 THEN ? ELSE leetify_5k END,
                has_banned_player = CASE WHEN ? > 0 THEN ? ELSE has_banned_player END,
                leetify_assists = CASE WHEN ? > 0 THEN ? ELSE leetify_assists END,
                leetify_damage = CASE WHEN ? > 0 THEN ? ELSE leetify_damage END,
                leetify_rounds_count = CASE WHEN ? > 0 THEN ? ELSE leetify_rounds_count END,
                leetify_rounds_won = CASE WHEN ? > 0 THEN ? ELSE leetify_rounds_won END,
                leetify_rounds_lost = CASE WHEN ? > 0 THEN ? ELSE leetify_rounds_lost END,
                leetify_rounds_survived = CASE WHEN ? > 0 THEN ? ELSE leetify_rounds_survived END,
                shots_fired_leetify = CASE WHEN ? > 0 THEN ? ELSE shots_fired_leetify END,
                shots_fired_enemy_spotted = CASE WHEN ? > 0 THEN ? ELSE shots_fired_enemy_spotted END,
                shots_hit_foe = CASE WHEN ? > 0 THEN ? ELSE shots_hit_foe END,
                shots_hit_foe_head = CASE WHEN ? > 0 THEN ? ELSE shots_hit_foe_head END,
                shots_hit_friend = CASE WHEN ? > 0 THEN ? ELSE shots_hit_friend END,
                shots_hit_friend_head = CASE WHEN ? > 0 THEN ? ELSE shots_hit_friend_head END,
                cs_shots_good = CASE WHEN ? > 0 THEN ? ELSE cs_shots_good END,
                cs_shots_bad = CASE WHEN ? > 0 THEN ? ELSE cs_shots_bad END,
                trade_kill_opps = CASE WHEN ? > 0 THEN ? ELSE trade_kill_opps END,
                trade_kill_attempts_cnt = CASE WHEN ? > 0 THEN ? ELSE trade_kill_attempts_cnt END,
                trade_kills_succeed = CASE WHEN ? > 0 THEN ? ELSE trade_kills_succeed END,
                traded_death_opps = CASE WHEN ? > 0 THEN ? ELSE traded_death_opps END,
                traded_death_attempts_cnt = CASE WHEN ? > 0 THEN ? ELSE traded_death_attempts_cnt END,
                traded_deaths_succeed = CASE WHEN ? > 0 THEN ? ELSE traded_deaths_succeed END,
                played_at = CASE WHEN (played_at IS NULL OR played_at = '') AND ? != '' THEN ? ELSE played_at END
            WHERE match_id = ? AND player_id = ?
            """, (
                telemetry.get("kills", 0), telemetry.get("kills", 0),
                telemetry.get("deaths", 0), telemetry.get("deaths", 0),
                telemetry.get("adr", 0.0), telemetry.get("adr", 0.0),
                telemetry.get("hs_percent", 0.0), telemetry.get("hs_percent", 0.0),
                telemetry.get("leetify_rating", 0.0), telemetry.get("leetify_rating", 0.0),
                telemetry.get("ct_leetify_rating", 0.0), telemetry.get("ct_leetify_rating", 0.0),
                telemetry.get("t_leetify_rating", 0.0), telemetry.get("t_leetify_rating", 0.0),
                telemetry.get("reaction_time", 0.0), telemetry.get("reaction_time", 0.0),
                telemetry.get("preaim", 0.0), telemetry.get("preaim", 0.0),
                telemetry.get("spray_accuracy", 0.0), telemetry.get("spray_accuracy", 0.0),
                telemetry.get("counter_strafe_pct", 0.0), telemetry.get("counter_strafe_pct", 0.0),
                telemetry.get("trade_kill_pct", 0.0), telemetry.get("trade_kill_pct", 0.0),
                telemetry.get("traded_death_pct", 0.0), telemetry.get("traded_death_pct", 0.0),
                telemetry.get("flash_duration_avg", 0.0), telemetry.get("flash_duration_avg", 0.0),
                telemetry.get("he_damage_avg", 0.0), telemetry.get("he_damage_avg", 0.0),
                telemetry.get("utility_on_death_avg", 0.0), telemetry.get("utility_on_death_avg", 0.0),
                telemetry.get("accuracy_enemy_spotted", 0.0), telemetry.get("accuracy_enemy_spotted", 0.0),
                telemetry.get("accuracy_head", 0.0), telemetry.get("accuracy_head", 0.0),
                telemetry.get("accuracy_general", 0.0), telemetry.get("accuracy_general", 0.0),
                telemetry.get("flash_leading_to_kill", 0), telemetry.get("flash_leading_to_kill", 0),
                telemetry.get("flash_hit_foe", 0), telemetry.get("flash_hit_foe", 0),
                telemetry.get("flash_hit_friend", 0), telemetry.get("flash_hit_friend", 0),
                telemetry.get("flash_thrown_leetify", 0), telemetry.get("flash_thrown_leetify", 0),
                telemetry.get("flash_assist_leetify", 0), telemetry.get("flash_assist_leetify", 0),
                telemetry.get("he_friends_damage_avg", 0.0), telemetry.get("he_friends_damage_avg", 0.0),
                telemetry.get("he_thrown_leetify", 0), telemetry.get("he_thrown_leetify", 0),
                telemetry.get("molotov_thrown_leetify", 0), telemetry.get("molotov_thrown_leetify", 0),
                telemetry.get("smoke_thrown_leetify", 0), telemetry.get("smoke_thrown_leetify", 0),
                telemetry.get("rounds_survived_pct", 0.0), telemetry.get("rounds_survived_pct", 0.0),
                telemetry.get("trade_kill_opp_per_round", 0.0), telemetry.get("trade_kill_opp_per_round", 0.0),
                telemetry.get("trade_kill_attempts_pct", 0.0), telemetry.get("trade_kill_attempts_pct", 0.0),
                telemetry.get("traded_death_attempts_pct", 0.0), telemetry.get("traded_death_attempts_pct", 0.0),
                telemetry.get("mvps", 0), telemetry.get("mvps", 0),
                telemetry.get("leetify_2k", 0), telemetry.get("leetify_2k", 0),
                telemetry.get("leetify_3k", 0), telemetry.get("leetify_3k", 0),
                telemetry.get("leetify_4k", 0), telemetry.get("leetify_4k", 0),
                telemetry.get("leetify_5k", 0), telemetry.get("leetify_5k", 0),
                telemetry.get("has_banned_player", 0), telemetry.get("has_banned_player", 0),
                telemetry.get("leetify_assists", 0), telemetry.get("leetify_assists", 0),
                telemetry.get("leetify_damage", 0), telemetry.get("leetify_damage", 0),
                telemetry.get("leetify_rounds_count", 0), telemetry.get("leetify_rounds_count", 0),
                telemetry.get("leetify_rounds_won", 0), telemetry.get("leetify_rounds_won", 0),
                telemetry.get("leetify_rounds_lost", 0), telemetry.get("leetify_rounds_lost", 0),
                telemetry.get("leetify_rounds_survived", 0), telemetry.get("leetify_rounds_survived", 0),
                telemetry.get("shots_fired_leetify", 0), telemetry.get("shots_fired_leetify", 0),
                telemetry.get("shots_fired_enemy_spotted", 0), telemetry.get("shots_fired_enemy_spotted", 0),
                telemetry.get("shots_hit_foe", 0), telemetry.get("shots_hit_foe", 0),
                telemetry.get("shots_hit_foe_head", 0), telemetry.get("shots_hit_foe_head", 0),
                telemetry.get("shots_hit_friend", 0), telemetry.get("shots_hit_friend", 0),
                telemetry.get("shots_hit_friend_head", 0), telemetry.get("shots_hit_friend_head", 0),
                telemetry.get("cs_shots_good", 0), telemetry.get("cs_shots_good", 0),
                telemetry.get("cs_shots_bad", 0), telemetry.get("cs_shots_bad", 0),
                telemetry.get("trade_kill_opps", 0), telemetry.get("trade_kill_opps", 0),
                telemetry.get("trade_kill_attempts_cnt", 0), telemetry.get("trade_kill_attempts_cnt", 0),
                telemetry.get("trade_kills_succeed", 0), telemetry.get("trade_kills_succeed", 0),
                telemetry.get("traded_death_opps", 0), telemetry.get("traded_death_opps", 0),
                telemetry.get("traded_death_attempts_cnt", 0), telemetry.get("traded_death_attempts_cnt", 0),
                telemetry.get("traded_deaths_succeed", 0), telemetry.get("traded_deaths_succeed", 0),
                played_at, played_at,
                str(match_id), player_id
            ))
            updated = cursor.rowcount > 0

        if played_at:
            cursor.execute(
                "UPDATE matches SET played_at = ? WHERE match_id = ? AND (played_at IS NULL OR played_at = '')",
                (played_at, str(match_id)),
            )
            if cursor.rowcount > 0:
                updated = True

        if updated:
            conn.commit()
        return updated
    finally:
        conn.close()

def get_all_players(db_path: str = DB_PATH) -> pd.DataFrame:
    conn = get_connection(db_path)
    df = pd.read_sql_query("SELECT * FROM players ORDER BY is_main_user DESC, nick ASC", conn)
    conn.close()
    return df

def get_all_months(*args, **kwargs) -> List[str]:
    """Retorna lista de meses distintos. Suporta db_path e platform em qualquer ordem."""
    platform = kwargs.get("platform", "TODOS")
    db_path = kwargs.get("db_path", DB_PATH)
    if args:
        if isinstance(args[0], str) and (args[0].endswith(".db") or "/" in args[0] or "\\" in args[0]):
            db_path = args[0]
            if len(args) > 1:
                platform = args[1]
        else:
            platform = args[0]
            if len(args) > 1:
                db_path = args[1]
                
    conn = get_connection(db_path)
    cursor = conn.cursor()
    if platform and platform.upper() != "TODOS":
        cursor.execute("SELECT DISTINCT month FROM monthly_stats WHERE platform = ? ORDER BY month DESC", (platform.upper(),))
    else:
        cursor.execute("SELECT DISTINCT month FROM monthly_stats ORDER BY month DESC")
    rows = cursor.fetchall()
    conn.close()
    return [r[0] for r in rows]

def get_core_players_stats(month: Optional[str] = None, platform: str = "TODOS", db_path: str = DB_PATH, **kwargs) -> pd.DataFrame:
    """
    Retorna as estatísticas consolidadas dos 7 jogadores principais.
    Suporta filtro por mês e por plataforma ('TODOS', 'GC', 'STEAM').
    """
    conn = get_connection(db_path)
    placeholders = ",".join(["?" for _ in CORE_PLAYERS])
    
    conditions = [f"p.nick IN ({placeholders})", "s.matches > 0"]
    params = list(CORE_PLAYERS)
    
    if month and month != "Todos":
        conditions.append("s.month = ?")
        params.append(month)
        
    if platform and platform.upper() != "TODOS":
        conditions.append("s.platform = ?")
        params.append(platform.upper())
        
    where_clause = " AND ".join(conditions)
    
    query = f"""
    SELECT 
        p.nick,
        p.player_id,
        p.level,
        p.is_main_user,
        p.steam_id,
        SUM(s.matches) as matches,
        SUM(s.wins) as wins,
        SUM(s.loss) as loss,
        ROUND(CAST(SUM(s.wins) AS FLOAT) / NULLIF(SUM(s.matches), 0) * 100, 1) as win_rate,
        SUM(s.kills) as kills,
        SUM(s.deaths) as deaths,
        ROUND(CAST(SUM(s.kills) AS FLOAT) / NULLIF(SUM(s.deaths), 0), 2) as kdr,
        ROUND(SUM(s.adr * s.matches) / NULLIF(SUM(s.matches), 0), 1) as adr,
        ROUND(SUM(s.kast_percent * s.matches) / NULLIF(SUM(s.matches), 0), 1) as kast_percent,
        ROUND(SUM(s.hs_percent * s.matches) / NULLIF(SUM(s.matches), 0), 1) as hs_percent,
        SUM(s.first_kills) as first_kills,
        SUM(s.multi_kills) as multi_kills,
        SUM(s.bomb_plants) as bomb_plants,
        SUM(s.bomb_defuses) as bomb_defuses,
        SUM(s.hitbox_head) as hitbox_head,
        SUM(s.hitbox_chest) as hitbox_chest,
        SUM(s.hitbox_stomach) as hitbox_stomach,
        SUM(s.hitbox_arms) as hitbox_arms,
        SUM(s.hitbox_legs) as hitbox_legs
    FROM players p
    JOIN monthly_stats s ON p.player_id = s.player_id
    WHERE {where_clause}
    GROUP BY p.nick, p.player_id, p.level, p.is_main_user
    ORDER BY kdr DESC, adr DESC, matches DESC
    """
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def get_core_squad_totals(month: Optional[str] = None, platform: str = "TODOS", db_path: str = DB_PATH, **kwargs) -> Dict[str, Any]:
    """Calcula os totais e médias somadas do conjunto dos 7 jogadores."""
    default_empty = {
        "players_count": 0,
        "unique_matches": 0,
        "unique_wins": 0,
        "unique_loss": 0,
        "unique_win_rate": 0.0,
        "total_matches": 0,
        "total_wins": 0,
        "total_loss": 0,
        "win_rate": 0.0,
        "total_participations": 0,
        "total_kills": 0,
        "total_deaths": 0,
        "kdr": 0.0,
        "adr": 0.0,
        "first_kills": 0,
        "multi_kills": 0,
        "bomb_plants": 0,
        "bomb_defuses": 0,
        "hitbox_head": 0,
        "hitbox_chest": 0,
        "hitbox_stomach": 0,
        "hitbox_arms": 0,
        "hitbox_legs": 0
    }

    df = get_core_players_stats(month=month, platform=platform, db_path=db_path)
    if df.empty:
        return default_empty

    conn = get_connection(db_path)
    conds = []
    params = []
    if month and month != "Todos":
        conds.append("month = ?")
        params.append(month)
    if platform and platform.upper() != "TODOS":
        conds.append("platform = ?")
        params.append(platform.upper())
    where_c = " WHERE " + " AND ".join(conds) if conds else ""
    q = f"SELECT match_id, MAX(win) as win FROM matches {where_c} GROUP BY match_id"
    u_df = pd.read_sql_query(q, conn, params=params)
    conn.close()

    total_matches_participations = int(df["matches"].sum())
    unique_matches = len(u_df) if not u_df.empty else total_matches_participations
    unique_wins = int(u_df["win"].sum()) if not u_df.empty else int(df["wins"].sum())
    unique_loss = unique_matches - unique_wins
    unique_win_rate = round((unique_wins / unique_matches * 100), 1) if unique_matches > 0 else 0.0

    total_kills = int(df["kills"].sum())
    total_deaths = int(df["deaths"].sum())
    kdr = round(total_kills / total_deaths, 2) if total_deaths > 0 else 0.0

    # ADR ponderado do squad
    adr = round((df["adr"] * df["matches"]).sum() / total_matches_participations, 1) if total_matches_participations > 0 else 0.0

    return {
        "players_count": len(df),
        "unique_matches": unique_matches,
        "unique_wins": unique_wins,
        "unique_loss": unique_loss,
        "unique_win_rate": unique_win_rate,
        "total_matches": unique_matches,
        "total_wins": unique_wins,
        "total_loss": unique_loss,
        "win_rate": unique_win_rate,
        "total_participations": total_matches_participations,
        "total_kills": total_kills,
        "total_deaths": total_deaths,
        "kdr": kdr,
        "adr": adr,
        "first_kills": int(df["first_kills"].sum()),
        "multi_kills": int(df["multi_kills"].sum()),
        "bomb_plants": int(df["bomb_plants"].sum()),
        "bomb_defuses": int(df["bomb_defuses"].sum()),
        "hitbox_head": int(df["hitbox_head"].sum()),
        "hitbox_chest": int(df["hitbox_chest"].sum()),
        "hitbox_stomach": int(df["hitbox_stomach"].sum()),
        "hitbox_arms": int(df["hitbox_arms"].sum()),
        "hitbox_legs": int(df["hitbox_legs"].sum())
    }

def get_player_history(player_id: int, platform: str = "TODOS", db_path: str = DB_PATH, **kwargs) -> pd.DataFrame:
    conn = get_connection(db_path)
    conds = ["player_id = ?", "matches > 0"]
    params = [player_id]
    if platform and platform.upper() != "TODOS":
        conds.append("platform = ?")
        params.append(platform.upper())
    where_c = " AND ".join(conds)
    query = f"""
    SELECT 
        player_id, month,
        SUM(matches) as matches,
        SUM(wins) as wins,
        SUM(loss) as loss,
        ROUND(CAST(SUM(wins) AS FLOAT) / NULLIF(SUM(matches), 0) * 100, 1) as win_rate,
        ROUND(CAST(SUM(kills) AS FLOAT) / NULLIF(SUM(deaths), 0), 2) as kdr,
        ROUND(SUM(adr * matches) / NULLIF(SUM(matches), 0), 1) as adr,
        SUM(kills) as kills,
        SUM(deaths) as deaths,
        ROUND(SUM(kast_percent * matches) / NULLIF(SUM(matches), 0), 1) as kast_percent,
        ROUND(SUM(hs_percent * matches) / NULLIF(SUM(matches), 0), 1) as hs_percent
    FROM monthly_stats
    WHERE {where_c}
    GROUP BY player_id, month
    ORDER BY month ASC
    """
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def get_matches_by_month(month: Optional[str] = None, player_id: Optional[int] = None, platform: str = "TODOS", db_path: str = DB_PATH, **kwargs) -> pd.DataFrame:
    conn = get_connection(db_path)
    conditions = ["m.match_id IS NOT NULL", "TRIM(CAST(m.match_id AS TEXT)) NOT IN ('', 'None')"]
    params = []
    if month and month != "Todos":
        conditions.append("m.month = ?")
        params.append(month)
    if player_id:
        conditions.append("m.player_id = ?")
        params.append(player_id)
    if platform and platform.upper() != "TODOS":
        conditions.append("m.platform = ?")
        params.append(platform.upper())

    where_clause = " WHERE " + " AND ".join(conditions)
    cols = {row[1] for row in conn.execute("PRAGMA table_info(matches)").fetchall()}
    played_at_expr = (
        """
        COALESCE(
            NULLIF(m.played_at, ''),
            CASE
                WHEN substr(COALESCE(m.updated_at, ''), 1, 7) = m.month
                THEN replace(m.updated_at, ' ', 'T') || 'Z'
                ELSE m.month || '-01T00:00:00Z'
            END
        )
        """
        if "played_at" in cols
        else """
        CASE
            WHEN substr(COALESCE(m.updated_at, ''), 1, 7) = m.month
            THEN replace(m.updated_at, ' ', 'T') || 'Z'
            ELSE m.month || '-01T00:00:00Z'
        END
        """
    )
    query = f"""
    SELECT m.*, p.nick as player_nick
    FROM matches m
    LEFT JOIN players p ON m.player_id = p.player_id
    {where_clause}
    ORDER BY
        m.month DESC,
        {played_at_expr} DESC,
        CASE WHEN m.platform = 'GC' THEN CAST(m.match_id AS INTEGER) ELSE 0 END DESC,
        m.match_id DESC,
        m.player_id ASC
    """
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def get_map_stats_by_player(
    month: Optional[str] = None,
    player_id: Optional[int] = None,
    platform: str = "TODOS",
    db_path: str = DB_PATH,
    **kwargs
) -> pd.DataFrame:
    """
    Retorna as estatísticas detalhadas por mapa para um ou todos os jogadores do Core Squad.
    Calcula: partidas, vitórias, derrotas, win_rate, kills, deaths, kdr, adr, kills_per_match e hs_percent.
    """
    conn = get_connection(db_path)
    conditions = ["m.map IS NOT NULL", "m.map != ''"]
    params = []
    
    if player_id:
        conditions.append("m.player_id = ?")
        params.append(player_id)
    else:
        placeholders = ",".join(["?" for _ in CORE_PLAYERS])
        conditions.append(f"p.nick IN ({placeholders})")
        params.extend(list(CORE_PLAYERS))
        
    if month and month != "Todos":
        conditions.append("m.month = ?")
        params.append(month)
        
    if platform and platform.upper() != "TODOS":
        conditions.append("m.platform = ?")
        params.append(platform.upper())
        
    where_c = " AND ".join(conditions)
    
    query = f"""
    SELECT 
        p.nick,
        p.player_id,
        m.map,
        COUNT(m.match_id) as matches,
        SUM(m.win) as wins,
        COUNT(m.match_id) - SUM(m.win) as losses,
        ROUND(CAST(SUM(m.win) AS FLOAT) / COUNT(m.match_id) * 100, 1) as win_rate,
        SUM(m.kills) as kills,
        SUM(m.deaths) as deaths,
        ROUND(CAST(SUM(m.kills) AS FLOAT) / NULLIF(SUM(m.deaths), 0), 2) as kdr,
        ROUND(AVG(NULLIF(m.adr, 0)), 1) as adr,
        ROUND(CAST(SUM(m.kills) AS FLOAT) / NULLIF(COUNT(CASE WHEN m.kills > 0 THEN 1 END), 0), 1) as kills_per_match,
        ROUND(AVG(NULLIF(m.hs_percent, 0)), 1) as hs_percent
    FROM matches m
    JOIN players p ON m.player_id = p.player_id
    WHERE {where_c}
    GROUP BY p.nick, p.player_id, m.map
    ORDER BY matches DESC
    """
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def get_squad_map_stats(
    month: Optional[str] = None,
    platform: str = "TODOS",
    db_path: str = DB_PATH,
    **kwargs
) -> pd.DataFrame:
    """
    Retorna as estatísticas consolidadas e deduplicadas por mapa para o Squad como um todo.
    """
    conn = get_connection(db_path)
    conditions = ["m.map IS NOT NULL", "m.map != ''"]
    params = []
    
    placeholders = ",".join(["?" for _ in CORE_PLAYERS])
    conditions.append(f"p.nick IN ({placeholders})")
    params.extend(list(CORE_PLAYERS))
        
    if month and month != "Todos":
        conditions.append("m.month = ?")
        params.append(month)
        
    if platform and platform.upper() != "TODOS":
        conditions.append("m.platform = ?")
        params.append(platform.upper())
        
    where_c = " AND ".join(conditions)
    
    query = f"""
    WITH unique_matches AS (
        SELECT 
            m.match_id,
            m.map,
            MAX(m.win) as win,
            SUM(m.kills) as team_kills,
            SUM(m.deaths) as team_deaths,
            AVG(NULLIF(m.adr, 0)) as team_adr
        FROM matches m
        JOIN players p ON m.player_id = p.player_id
        WHERE {where_c}
        GROUP BY m.match_id, m.map
    )
    SELECT 
        map,
        COUNT(match_id) as matches,
        SUM(win) as wins,
        COUNT(match_id) - SUM(win) as losses,
        ROUND(CAST(SUM(win) AS FLOAT) / COUNT(match_id) * 100, 1) as win_rate,
        SUM(team_kills) as kills,
        SUM(team_deaths) as deaths,
        ROUND(CAST(SUM(team_kills) AS FLOAT) / NULLIF(SUM(team_deaths), 0), 2) as kdr,
        ROUND(AVG(NULLIF(team_adr, 0)), 1) as adr
    FROM unique_matches
    GROUP BY map
    ORDER BY matches DESC
    """
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def get_telemetry_stats(month: Optional[str] = None, platform: str = "TODOS", db_path: str = DB_PATH, **kwargs) -> pd.DataFrame:
    """
    Retorna estatísticas médias de telemetria avançada (Leetify) para os jogadores do Core Squad.
    Inclui métricas expandidas de partida e dados oficiais de perfil (/v3/profile) via LEFT JOIN.
    """
    conn = get_connection(db_path)
    placeholders = ",".join(["?" for _ in CORE_PLAYERS])
    conditions = [
        f"p.nick IN ({placeholders})",
        "(m.reaction_time > 0 OR m.leetify_rating != 0 OR m.counter_strafe_pct > 0)"
    ]
    params = list(CORE_PLAYERS)
    
    if month and month != "Todos":
        conditions.append("m.month = ?")
        params.append(month)
        
    if platform and platform.upper() != "TODOS":
        conditions.append("m.platform = ?")
        params.append(platform.upper())
        
    where_clause = " WHERE " + " AND ".join(conditions)
    
    query = f"""
    SELECT 
        p.nick,
        p.player_id,
        p.level,
        COUNT(m.match_id) as analyzed_matches,
        ROUND(AVG(NULLIF(m.leetify_rating, 0.0)), 2) as avg_leetify_rating,
        ROUND(AVG(NULLIF(m.ct_leetify_rating, 0.0)), 2) as avg_ct_rating,
        ROUND(AVG(NULLIF(m.t_leetify_rating, 0.0)), 2) as avg_t_rating,
        ROUND(AVG(NULLIF(m.reaction_time, 0.0)), 0) as avg_reaction_time,
        ROUND(AVG(NULLIF(m.preaim, 0.0)), 1) as avg_preaim,
        ROUND(AVG(NULLIF(m.spray_accuracy, 0.0)), 1) as avg_spray_accuracy,
        ROUND(AVG(NULLIF(m.counter_strafe_pct, 0.0)), 1) as avg_counter_strafe,
        ROUND(AVG(NULLIF(m.trade_kill_pct, 0.0)), 1) as avg_trade_kills,
        ROUND(AVG(NULLIF(m.traded_death_pct, 0.0)), 1) as avg_traded_deaths,
        ROUND(AVG(NULLIF(m.flash_duration_avg, 0.0)), 2) as avg_flash_duration,
        ROUND(AVG(NULLIF(m.he_damage_avg, 0.0)), 1) as avg_he_damage,
        ROUND(AVG(NULLIF(m.utility_on_death_avg, 0.0)), 0) as avg_utility_waste,
        ROUND(AVG(NULLIF(m.adr, 0.0)), 1) as avg_adr,
        ROUND(AVG(NULLIF(m.hs_percent, 0.0)), 1) as avg_hs_percent,
        ROUND(AVG(NULLIF(m.accuracy_enemy_spotted, 0.0)), 1) as avg_accuracy_spotted,
        ROUND(AVG(NULLIF(m.accuracy_head, 0.0)), 1) as avg_accuracy_head,
        ROUND(AVG(NULLIF(m.accuracy_general, 0.0)), 1) as avg_accuracy_general,
        ROUND(AVG(NULLIF(m.rounds_survived_pct, 0.0)), 1) as avg_survival_pct,
        ROUND(AVG(NULLIF(m.flash_leading_to_kill, 0)), 2) as avg_flash_leading_to_kill,
        ROUND(AVG(NULLIF(m.flash_hit_foe, 0)), 1) as avg_flash_hit_foe,
        ROUND(AVG(NULLIF(m.flash_hit_friend, 0)), 1) as avg_flash_hit_friend,
        ROUND(AVG(NULLIF(m.he_friends_damage_avg, 0.0)), 1) as avg_he_friends_damage,
        ROUND(AVG(NULLIF(m.trade_kill_opp_per_round, 0.0)), 2) as avg_trade_opp_per_round,
        ROUND(AVG(NULLIF(m.trade_kill_attempts_pct, 0.0)), 1) as avg_trade_attempts_pct,
        ROUND(AVG(NULLIF(m.traded_death_attempts_pct, 0.0)), 1) as avg_traded_attempts_pct,
        COALESCE(SUM(m.leetify_2k), 0) as total_leetify_2k,
        COALESCE(SUM(m.leetify_3k), 0) as total_leetify_3k,
        COALESCE(SUM(m.leetify_4k), 0) as total_leetify_4k,
        COALESCE(SUM(m.leetify_5k), 0) as total_leetify_5k,
        COALESCE(SUM(m.mvps), 0) as total_mvps,
        COALESCE(SUM(m.has_banned_player), 0) as banned_matches_count,
        COALESCE(SUM(m.leetify_assists), 0) as total_leetify_assists,
        COALESCE(SUM(m.shots_fired_leetify), 0) as total_shots_fired,
        COALESCE(SUM(m.shots_hit_foe), 0) as total_shots_hit_foe,
        COALESCE(SUM(m.shots_hit_foe_head), 0) as total_shots_hit_foe_head,
        COALESCE(SUM(m.shots_hit_friend), 0) as total_shots_hit_friend,
        COALESCE(SUM(m.shots_hit_friend_head), 0) as total_shots_hit_friend_head,
        ROUND(AVG(NULLIF(m.shots_hit_friend, 0)), 1) as avg_shots_hit_friend,
        COALESCE(SUM(m.cs_shots_good), 0) as total_cs_shots_good,
        COALESCE(SUM(m.cs_shots_bad), 0) as total_cs_shots_bad,
        COALESCE(SUM(m.he_thrown_leetify), 0) as total_he_thrown,
        COALESCE(SUM(m.molotov_thrown_leetify), 0) as total_molotov_thrown,
        COALESCE(SUM(m.smoke_thrown_leetify), 0) as total_smoke_thrown,
        COALESCE(SUM(m.flash_thrown_leetify), 0) as total_flash_thrown,
        COALESCE(SUM(m.trade_kill_opps), 0) as total_trade_kill_opps,
        COALESCE(SUM(m.trade_kills_succeed), 0) as total_trade_kills_succeed,
        COALESCE(SUM(m.traded_death_opps), 0) as total_traded_death_opps,
        COALESCE(SUM(m.traded_deaths_succeed), 0) as total_traded_deaths_succeed,
        COALESCE(lp.rating_aim, 0.0) as avg_aim,
        COALESCE(lp.rating_aim, 0.0) as rating_aim,
        COALESCE(lp.rating_positioning, 0.0) as rating_positioning,
        COALESCE(lp.rating_utility, 0.0) as rating_utility,
        COALESCE(lp.rating_clutch, 0.0) as rating_clutch,
        COALESCE(lp.rating_opening, 0.0) as rating_opening,
        COALESCE(lp.rank_premier, 0) as rank_premier,
        COALESCE(lp.rank_faceit, 0) as rank_faceit,
        COALESCE(lp.rank_faceit_elo, 0) as rank_faceit_elo,
        COALESCE(lp.rank_wingman, 0) as rank_wingman,
        COALESCE(lp.rank_leetify, 0.0) as rank_leetify,
        COALESCE(lp.stat_ct_opening_duel, 0.0) as stat_ct_opening_duel,
        COALESCE(lp.stat_t_opening_duel, 0.0) as stat_t_opening_duel,
        COALESCE(lp.stat_ct_opening_aggression, 0.0) as stat_ct_opening_aggression,
        COALESCE(lp.stat_t_opening_aggression, 0.0) as stat_t_opening_aggression
    FROM players p
    JOIN matches m ON p.player_id = m.player_id
    LEFT JOIN leetify_profiles lp ON p.player_id = lp.player_id
    {where_clause}
    GROUP BY p.nick, p.player_id, p.level
    ORDER BY avg_leetify_rating DESC, analyzed_matches DESC
    """
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def save_leetify_profile(player_id: int, steam_id: str, profile: Dict[str, Any], db_path: str = DB_PATH) -> None:
    """Upsert official Leetify /v3/profile snapshot for a player."""
    if not isinstance(profile, dict):
        return
    comp_ranks = profile.get("competitive_ranks") or []
    comp_json = json.dumps(comp_ranks, ensure_ascii=False) if not isinstance(comp_ranks, str) else comp_ranks
    bans_val = profile.get("bans") or []
    bans_json = json.dumps(bans_val, ensure_ascii=False) if not isinstance(bans_val, str) else bans_val
    teammates_val = profile.get("recent_teammates") or []
    teammates_json = json.dumps(teammates_val, ensure_ascii=False) if not isinstance(teammates_val, str) else teammates_val
    recent_matches_val = profile.get("recent_matches") or []
    recent_matches_json = json.dumps(recent_matches_val, ensure_ascii=False) if not isinstance(recent_matches_val, str) else recent_matches_val
    conn = get_connection(db_path)
    try:
        conn.execute("""
        INSERT INTO leetify_profiles (
            player_id, steam_id, privacy_mode, winrate, total_matches, first_match_date,
            rank_leetify, rank_premier, rank_faceit, rank_faceit_elo, rank_wingman, rank_renown,
            competitive_ranks_json,
            rating_aim, rating_positioning, rating_utility, rating_clutch, rating_opening,
            rating_ct_leetify, rating_t_leetify,
            stat_accuracy_enemy_spotted, stat_accuracy_head, stat_counter_strafe,
            stat_ct_opening_aggression, stat_ct_opening_duel,
            stat_t_opening_aggression, stat_t_opening_duel,
            stat_flash_foe_avg_duration, stat_flash_foe_per_flash, stat_flash_friend_per_flash,
            stat_flash_leading_to_kill, stat_flash_thrown,
            stat_he_foes_damage_avg, stat_he_friends_damage_avg,
            stat_preaim, stat_reaction_time_ms, stat_spray_accuracy,
            stat_trade_kills_pct, stat_traded_deaths_pct, stat_trade_opp_per_round,
            stat_utility_on_death_avg,
            bans_json, recent_teammates_json, recent_matches_json,
            updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?,
            ?,
            ?, ?, ?, ?, ?,
            ?, ?,
            ?, ?, ?,
            ?, ?,
            ?, ?,
            ?, ?, ?,
            ?, ?,
            ?, ?,
            ?, ?, ?,
            ?, ?, ?,
            ?,
            ?, ?, ?,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT(player_id) DO UPDATE SET
            steam_id = excluded.steam_id,
            privacy_mode = excluded.privacy_mode,
            winrate = excluded.winrate,
            total_matches = excluded.total_matches,
            first_match_date = excluded.first_match_date,
            rank_leetify = excluded.rank_leetify,
            rank_premier = excluded.rank_premier,
            rank_faceit = excluded.rank_faceit,
            rank_faceit_elo = excluded.rank_faceit_elo,
            rank_wingman = excluded.rank_wingman,
            rank_renown = excluded.rank_renown,
            competitive_ranks_json = excluded.competitive_ranks_json,
            rating_aim = excluded.rating_aim,
            rating_positioning = excluded.rating_positioning,
            rating_utility = excluded.rating_utility,
            rating_clutch = excluded.rating_clutch,
            rating_opening = excluded.rating_opening,
            rating_ct_leetify = excluded.rating_ct_leetify,
            rating_t_leetify = excluded.rating_t_leetify,
            stat_accuracy_enemy_spotted = excluded.stat_accuracy_enemy_spotted,
            stat_accuracy_head = excluded.stat_accuracy_head,
            stat_counter_strafe = excluded.stat_counter_strafe,
            stat_ct_opening_aggression = excluded.stat_ct_opening_aggression,
            stat_ct_opening_duel = excluded.stat_ct_opening_duel,
            stat_t_opening_aggression = excluded.stat_t_opening_aggression,
            stat_t_opening_duel = excluded.stat_t_opening_duel,
            stat_flash_foe_avg_duration = excluded.stat_flash_foe_avg_duration,
            stat_flash_foe_per_flash = excluded.stat_flash_foe_per_flash,
            stat_flash_friend_per_flash = excluded.stat_flash_friend_per_flash,
            stat_flash_leading_to_kill = excluded.stat_flash_leading_to_kill,
            stat_flash_thrown = excluded.stat_flash_thrown,
            stat_he_foes_damage_avg = excluded.stat_he_foes_damage_avg,
            stat_he_friends_damage_avg = excluded.stat_he_friends_damage_avg,
            stat_preaim = excluded.stat_preaim,
            stat_reaction_time_ms = excluded.stat_reaction_time_ms,
            stat_spray_accuracy = excluded.stat_spray_accuracy,
            stat_trade_kills_pct = excluded.stat_trade_kills_pct,
            stat_traded_deaths_pct = excluded.stat_traded_deaths_pct,
            stat_trade_opp_per_round = excluded.stat_trade_opp_per_round,
            stat_utility_on_death_avg = excluded.stat_utility_on_death_avg,
            bans_json = excluded.bans_json,
            recent_teammates_json = excluded.recent_teammates_json,
            recent_matches_json = excluded.recent_matches_json,
            updated_at = CURRENT_TIMESTAMP
        """, (
            int(player_id),
            str(steam_id or ""),
            str(profile.get("privacy_mode", "") or ""),
            float(profile.get("winrate", 0.0) or 0.0),
            int(profile.get("total_matches", 0) or 0),
            str(profile.get("first_match_date", "") or ""),
            float(profile.get("rank_leetify", 0.0) or 0.0),
            int(profile.get("rank_premier", 0) or 0),
            int(profile.get("rank_faceit", 0) or 0),
            int(profile.get("rank_faceit_elo", 0) or 0),
            int(profile.get("rank_wingman", 0) or 0),
            int(profile.get("rank_renown", 0) or 0),
            comp_json,
            float(profile.get("rating_aim", 0.0) or 0.0),
            float(profile.get("rating_positioning", 0.0) or 0.0),
            float(profile.get("rating_utility", 0.0) or 0.0),
            float(profile.get("rating_clutch", 0.0) or 0.0),
            float(profile.get("rating_opening", 0.0) or 0.0),
            float(profile.get("rating_ct_leetify", 0.0) or 0.0),
            float(profile.get("rating_t_leetify", 0.0) or 0.0),
            float(profile.get("stat_accuracy_enemy_spotted", 0.0) or 0.0),
            float(profile.get("stat_accuracy_head", 0.0) or 0.0),
            float(profile.get("stat_counter_strafe", 0.0) or 0.0),
            float(profile.get("stat_ct_opening_aggression", 0.0) or 0.0),
            float(profile.get("stat_ct_opening_duel", 0.0) or 0.0),
            float(profile.get("stat_t_opening_aggression", 0.0) or 0.0),
            float(profile.get("stat_t_opening_duel", 0.0) or 0.0),
            float(profile.get("stat_flash_foe_avg_duration", 0.0) or 0.0),
            float(profile.get("stat_flash_foe_per_flash", 0.0) or 0.0),
            float(profile.get("stat_flash_friend_per_flash", 0.0) or 0.0),
            float(profile.get("stat_flash_leading_to_kill", 0.0) or 0.0),
            float(profile.get("stat_flash_thrown", 0.0) or 0.0),
            float(profile.get("stat_he_foes_damage_avg", 0.0) or 0.0),
            float(profile.get("stat_he_friends_damage_avg", 0.0) or 0.0),
            float(profile.get("stat_preaim", 0.0) or 0.0),
            float(profile.get("stat_reaction_time_ms", 0.0) or 0.0),
            float(profile.get("stat_spray_accuracy", 0.0) or 0.0),
            float(profile.get("stat_trade_kills_pct", 0.0) or 0.0),
            float(profile.get("stat_traded_deaths_pct", 0.0) or 0.0),
            float(profile.get("stat_trade_opp_per_round", 0.0) or 0.0),
            float(profile.get("stat_utility_on_death_avg", 0.0) or 0.0),
            bans_json,
            teammates_json,
            recent_matches_json,
        ))
        conn.commit()
    finally:
        conn.close()


def get_leetify_profiles(db_path: str = DB_PATH) -> pd.DataFrame:
    """Return official Leetify /v3/profile snapshots joined with player nicks."""
    conn = get_connection(db_path)
    try:
        placeholders = ",".join(["?" for _ in CORE_PLAYERS])
        q = f"""
        SELECT p.nick, p.level, lp.*
        FROM leetify_profiles lp
        JOIN players p ON lp.player_id = p.player_id
        WHERE p.nick IN ({placeholders})
        ORDER BY lp.rating_aim DESC, lp.rank_premier DESC
        """
        return pd.read_sql_query(q, conn, params=list(CORE_PLAYERS))
    finally:
        conn.close()

def find_matching_gc_match(player_id: int, month: str, map_name: str, score_a: int, score_b: int, db_path: str = DB_PATH) -> Optional[str]:
    """
    Encontra um match_id existente da Gamers Club no banco com base no mapa e placar.
    Como na GC o placar pode estar invertido dependendo de qual time começou,
    verifica ambas as orientações (score_a==sa e score_b==sb OU score_a==sb e score_b==sa).
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT match_id, score_a, score_b 
        FROM matches 
        WHERE player_id = ? AND month = ? AND map = ? AND platform = 'GC'
    """, (player_id, month, map_name))
    rows = cursor.fetchall()
    conn.close()
    
    for r in rows:
        mid, sa, sb = r[0], r[1], r[2]
        if (sa == score_a and sb == score_b) or (sa == score_b and sb == score_a):
            return str(mid)
    return None


def normalize_gc_avatar_url(raw: Any) -> str:
    """Normalize a Gamers Club player avatar URL without double-prefixing full URLs."""
    text = str(raw or "").strip()
    if not text:
        return ""
    lower = text.lower()
    if lower.startswith("http://") or lower.startswith("https://"):
        if lower.endswith((".jpg", ".jpeg", ".png", ".webp")):
            return text
        return f"{text}_medium.jpg"
    return f"https://static.gamersclub.com.br/{text.lstrip('/')}_medium.jpg"


def _normalize_gc_team(raw_team: Any) -> str:
    s = str(raw_team or "").strip().upper()
    if s in ("TEAM_A", "A"):
        return "A"
    if s in ("TEAM_B", "B"):
        return "B"
    return s or "A"


def _compact_gc_rounds(rounds_list: Any) -> List[Dict[str, Any]]:
    """Build a compact round-by-round summary with economy and win probability curve."""
    if not isinstance(rounds_list, list):
        return []
    compact: List[Dict[str, Any]] = []
    for rd in rounds_list:
        if not isinstance(rd, dict):
            continue
        econ = rd.get("economy") or {}
        eq_a = econ.get("A") if isinstance(econ, dict) else {}
        eq_b = econ.get("B") if isinstance(econ, dict) else {}
        events = rd.get("events") or []
        wp_start = 0.5
        wp_end = 0.5
        if isinstance(events, list) and events:
            first_ev = events[0] if isinstance(events[0], dict) else {}
            last_ev = events[-1] if isinstance(events[-1], dict) else {}
            try:
                wp_start = round(float(first_ev.get("winProbABefore", 0.5)), 3)
            except (TypeError, ValueError):
                wp_start = 0.5
            try:
                wp_end = round(float(last_ev.get("winProbAAfter", wp_start)), 3)
            except (TypeError, ValueError):
                wp_end = wp_start
        compact.append({
            "r": int(rd.get("round", 0) or 0),
            "w": str(rd.get("winnerTeam", "") or "").upper(),
            "sa": int(rd.get("scoreA", 0) or 0),
            "sb": int(rd.get("scoreB", 0) or 0),
            "sideA": str(rd.get("teamASide", "") or "").upper(),
            "end": str(rd.get("endReason", "") or ""),
            "eqA": str((eq_a or {}).get("type", "") or ""),
            "valA": int((eq_a or {}).get("value", 0) or 0),
            "eqB": str((eq_b or {}).get("type", "") or ""),
            "valB": int((eq_b or {}).get("value", 0) or 0),
            "wpStart": wp_start,
            "wpEnd": wp_end,
        })
    return compact


def save_gc_match_details(match_id: str, stats_data: Dict[str, Any], lobby_data: Optional[Dict[str, Any]] = None, db_path: str = DB_PATH):
    """
    Salva e enriquece todos os dados detalhados da Gamers Club (Geral, Entries, Trades, Clutch, Utilitárias, Mira)
    para todos os 10 jogadores na tabela gc_match_scoreboard e atualiza a tabela matches para os jogadores monitorados.
    """
    if not stats_data or not isinstance(stats_data, dict):
        return
        
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    # Mapeia metadados dos jogadores do lobby se fornecido
    player_meta = {}
    team_a_name = "Time A"
    team_b_name = "Time B"
    prob_win_a = 0.0
    prob_win_b = 0.0
    demo_url = ""
    if lobby_data and isinstance(lobby_data, dict):
        team_a_name = lobby_data.get("time_a") or "Time A"
        team_b_name = lobby_data.get("time_b") or "Time B"
        try:
            prob_win_a = round(float(lobby_data.get("prob_win_a") or 0.0), 2)
        except (TypeError, ValueError):
            prob_win_a = 0.0
        try:
            prob_win_b = round(float(lobby_data.get("prob_win_b") or 0.0), 2)
        except (TypeError, ValueError):
            prob_win_b = 0.0
        jogos_obj = lobby_data.get("jogos") or {}
        if isinstance(jogos_obj, dict):
            demo_url = str(jogos_obj.get("demo") or "").strip()
        jogos_players = jogos_obj.get("players", {}) if isinstance(jogos_obj, dict) else {}
        if isinstance(jogos_players, dict):
            for room, plist in jogos_players.items():
                if isinstance(plist, list):
                    for pl in plist:
                        pid_str = str(pl.get("idplayer"))
                        p_info = pl.get("player", {}) or {}
                        avatar_url = normalize_gc_avatar_url(pl.get("plAvatar"))
                        nick = p_info.get("nick") or f"Player {pid_str}"
                        level = pl.get("level") or p_info.get("level")
                        try:
                            rp_val = int(float(pl.get("rating_points") or 0))
                        except (TypeError, ValueError):
                            rp_val = 0
                        player_meta[pid_str] = {
                            "nick": nick,
                            "level": int(level) if level else None,
                            "avatar_url": avatar_url,
                            "team": _normalize_gc_team(pl.get("player_room", room)),
                            "rating_points": rp_val,
                            "has_win_streak": 1 if pl.get("hasWinStreak") else 0,
                        }
                        
    players_stats = stats_data.get("players", {})
    scoreboard = stats_data.get("scoreboard", {})
    
    # Também busca nicks conhecidos da tabela players
    cursor.execute("SELECT player_id, nick, level, avatar_url FROM players")
    known_db_players = {str(row[0]): {"nick": row[1], "level": row[2], "avatar_url": row[3]} for row in cursor.fetchall()}
    
    for pid_str, pdata in players_stats.items():
        try:
            pid = int(pid_str)
        except (ValueError, TypeError):
            continue
            
        meta = player_meta.get(pid_str, known_db_players.get(pid_str, {}))
        nick = meta.get("nick") or f"Jogador {pid_str}"
        level = meta.get("level")
        avatar_url = meta.get("avatar_url", "")
        team = _normalize_gc_team(pdata.get("team") or meta.get("team", "A"))
        team_name = team_a_name if team == "A" else team_b_name
        is_core = 1 if nick in CORE_PLAYERS else 0
        rating_points = int(meta.get("rating_points", 0) or 0)
        has_win_streak = int(meta.get("has_win_streak", 0) or 0)
        
        row = pdata.get("row", {})
        sb = scoreboard.get(pid_str, {})
        
        gen = row.get("general", {}) or {}
        ent = row.get("entries", {}) or {}
        trd = row.get("trades", {}) or {}
        clt = row.get("clutch", {}) or {}
        solo = row.get("solo", {}) or {}
        utl = row.get("utility", {}) or {}
        aim = row.get("aim", {}) or {}
        det = pdata.get("details", {}) or {}
        det_ent = det.get("entries", {}) or {}
        det_trd = det.get("trades", {}) or {}
        det_utl = det.get("utility", {}) or {}
        det_aim = det.get("aim", {}) or {}
        det_hits = det_aim.get("hits", {}) or {}
        prof = pdata.get("profile", {}) or {}
        arch = pdata.get("archetype", {}) or {}

        gc_rating = round(float(gen.get("rating", 0.0) or 0.0), 2)
        round_swing = round(float(gen.get("roundSwing", 0.0) or 0.0), 4)
        
        kills = int(sb.get("kills", 0) or 0)
        assists = int(sb.get("assists", 0) or 0)
        deaths = int(sb.get("deaths", 0) or 0)
        adr = round(float(sb.get("adr", 0.0) or 0.0), 1)
        kdr = round(float(sb.get("kdr", 0.0) or 0.0), 2)
        kast = round(float(sb.get("kast", 0.0) or 0.0), 1)
        rounds_played = int(sb.get("roundsPlayed", 0) or 0)
        rounds_survived = int(sb.get("survived", 0) or 0)
        rwk = sb.get("roundsWithKills", []) or []
        multi_2k = int(rwk[1] or 0) if len(rwk) > 1 else 0
        multi_3k = int(rwk[2] or 0) if len(rwk) > 2 else 0
        multi_4k = int(rwk[3] or 0) if len(rwk) > 3 else 0
        multi_5k = int(rwk[4] or 0) if len(rwk) > 4 else 0
        
        entry_duels = int(ent.get("duels", 0) or 0)
        entry_won = int(ent.get("won", 0) or 0)
        entry_lost = int(ent.get("lost", 0) or 0)
        entry_succ = round(float(ent.get("successRate", 0.0) or 0.0), 1)
        entry_pr = round(float(ent.get("perRound", 0.0) or 0.0), 2)
        entry_won_ct = int(det_ent.get("wonCt", 0) or 0)
        entry_total_ct = int(det_ent.get("totalCt", 0) or 0)
        entry_won_t = int(det_ent.get("wonT", 0) or 0)
        entry_total_t = int(det_ent.get("totalT", 0) or 0)
        rounds_won_after_opening = int(det_ent.get("roundsWonAfterOpening", 0) or 0)
        opening_deaths = int(det_ent.get("openingDeaths", 0) or 0)
        
        tr_made = int(trd.get("made", 0) or 0)
        tr_deaths = int(trd.get("tradedDeaths", 0) or 0)
        tr_rate = round(float(trd.get("tradedRate", 0.0) or 0.0), 1)
        tr_time = round(float(trd.get("avgTime", 0.0) or 0.0), 1)
        untraded_deaths = int(det_trd.get("untradedDeaths", 0) or 0)
        trades_ct = int(det_trd.get("tradesCt", 0) or 0)
        trades_t = int(det_trd.get("tradesT", 0) or 0)
        
        cl_sit = int(clt.get("situations", 0) or 0)
        cl_won = int(clt.get("won", 0) or 0)
        cl_rate = round(float(clt.get("rate", 0.0) or 0.0), 1)
        cl_1v1_w = int(clt.get("oneVsOneWon", 0) or 0)
        cl_1v1_t = int(clt.get("oneVsOneTotal", 0) or 0)
        cl_1vn_w = int(clt.get("oneVsManyWon", 0) or 0)
        cl_1vn_t = int(clt.get("oneVsManyTotal", 0) or 0)
        cl_biggest_raw = clt.get("biggestComeback")
        cl_biggest = f"1v{cl_biggest_raw}" if cl_biggest_raw else "-"
        clutch_details_raw = det.get("clutch")
        clutch_details_json = json.dumps(
            clutch_details_raw if isinstance(clutch_details_raw, list) else [],
            ensure_ascii=False,
        )

        solo_iso_t = round(float(solo.get("isolatedT", 0.0) or 0.0), 1)
        solo_iso_ct = round(float(solo.get("isolatedCt", 0.0) or 0.0), 1)
        solo_kills = int(solo.get("kills", 0) or 0)
        solo_kpr = round(float(solo.get("killsPerRound", 0.0) or 0.0), 3)

        prof_opening = round(float(prof.get("opening", 0.0) or 0.0), 3)
        prof_trading = round(float(prof.get("trading", 0.0) or 0.0), 3)
        prof_closing = round(float(prof.get("closing", 0.0) or 0.0), 3)
        prof_sniping = round(float(prof.get("sniping", 0.0) or 0.0), 3)
        prof_utility = round(float(prof.get("utility", 0.0) or 0.0), 3)
        prof_fragging = round(float(prof.get("fragging", 0.0) or 0.0), 3)
        prof_solo = round(float(prof.get("solo", 0.0) or 0.0), 3)

        arch_key = str(arch.get("key", "") or "")
        arch_tier = str(arch.get("tier", "") or "")
        try:
            arch_val = float(arch.get("value", 0.0) or 0.0)
        except (TypeError, ValueError):
            arch_val = 0.0
        
        ut_dmg = int(utl.get("damage", 0) or 0)
        ut_fa = int(utl.get("flashAssists", 0) or 0)
        ut_ef = int(utl.get("enemiesFlashed", 0) or 0)
        ut_af = int(utl.get("alliesFlashed", 0) or 0)
        ut_gr = int(utl.get("grenades", 0) or 0)
        ut_dpg = round(float(utl.get("damagePerGrenade", 0.0) or 0.0), 1)
        flashes_thrown = int(det_utl.get("flashes", 0) or 0)
        smokes_thrown = int(det_utl.get("smokes", 0) or 0)
        
        aim_acc = round(float(aim.get("accuracy", 0.0) or 0.0), 1)
        aim_hs = round(float(aim.get("headshotRate", 0.0) or 0.0), 1)
        aim_head_acc = round(float(aim.get("headAccuracy", 0.0) or 0.0), 1)
        aim_kpr = round(float(aim.get("killsPerRound", 0.0) or 0.0), 2)
        aim_weapon = str(aim.get("mainWeapon", "") or "")
        aim_shots = int(det_aim.get("shots", 0) or 0)
        hit_head = int(det_hits.get("head", 0) or 0)
        hit_chest = int(det_hits.get("chest", 0) or 0)
        hit_stomach = int(det_hits.get("stomach", 0) or 0)
        hit_arms = int(det_hits.get("arms", 0) or 0)
        hit_legs = int(det_hits.get("legs", 0) or 0)
        
        # Salva na tabela dedicada do scoreboard
        cursor.execute("""
        INSERT INTO gc_match_scoreboard (
            match_id, player_id, nick, level, avatar_url, team, team_name, is_core_squad,
            gc_rating, round_swing, kills, assists, deaths, adr, kdr, kast,
            entry_duels, entry_won, entry_lost, entry_success_rate, entry_per_round,
            entry_won_ct, entry_total_ct, entry_won_t, entry_total_t, rounds_won_after_opening, opening_deaths,
            trades_made, traded_deaths, trade_rate, trade_avg_time,
            untraded_deaths, trades_ct, trades_t,
            clutch_situations, clutch_won, clutch_rate, clutch_1v1_won, clutch_1v1_total,
            clutch_1vn_won, clutch_1vn_total, clutch_biggest,
            solo_isolated_t, solo_isolated_ct, solo_kills, solo_kills_per_round,
            profile_opening, profile_trading, profile_closing, profile_sniping,
            profile_utility, profile_fragging, profile_solo,
            archetype_key, archetype_tier, archetype_value,
            utility_damage, flash_assists, enemies_flashed, allies_flashed,
            grenades_thrown, damage_per_grenade, flashes_thrown, smokes_thrown,
            aim_accuracy, aim_hs_rate, aim_head_acc, aim_kpr, main_weapon,
            aim_shots, hit_head, hit_chest, hit_stomach, hit_arms, hit_legs,
            rounds_played, rounds_survived, multi_2k, multi_3k, multi_4k, multi_5k,
            rating_points, has_win_streak, clutch_details_json,
            updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?,
            ?, ?, ?,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT(match_id, player_id) DO UPDATE SET
            nick = excluded.nick,
            level = COALESCE(excluded.level, gc_match_scoreboard.level),
            avatar_url = CASE WHEN excluded.avatar_url != '' THEN excluded.avatar_url ELSE gc_match_scoreboard.avatar_url END,
            team = excluded.team,
            team_name = excluded.team_name,
            is_core_squad = excluded.is_core_squad,
            gc_rating = excluded.gc_rating,
            round_swing = excluded.round_swing,
            kills = excluded.kills,
            assists = excluded.assists,
            deaths = excluded.deaths,
            adr = excluded.adr,
            kdr = excluded.kdr,
            kast = excluded.kast,
            entry_duels = excluded.entry_duels,
            entry_won = excluded.entry_won,
            entry_lost = excluded.entry_lost,
            entry_success_rate = excluded.entry_success_rate,
            entry_per_round = excluded.entry_per_round,
            entry_won_ct = excluded.entry_won_ct,
            entry_total_ct = excluded.entry_total_ct,
            entry_won_t = excluded.entry_won_t,
            entry_total_t = excluded.entry_total_t,
            rounds_won_after_opening = excluded.rounds_won_after_opening,
            opening_deaths = excluded.opening_deaths,
            trades_made = excluded.trades_made,
            traded_deaths = excluded.traded_deaths,
            trade_rate = excluded.trade_rate,
            trade_avg_time = excluded.trade_avg_time,
            untraded_deaths = excluded.untraded_deaths,
            trades_ct = excluded.trades_ct,
            trades_t = excluded.trades_t,
            clutch_situations = excluded.clutch_situations,
            clutch_won = excluded.clutch_won,
            clutch_rate = excluded.clutch_rate,
            clutch_1v1_won = excluded.clutch_1v1_won,
            clutch_1v1_total = excluded.clutch_1v1_total,
            clutch_1vn_won = excluded.clutch_1vn_won,
            clutch_1vn_total = excluded.clutch_1vn_total,
            clutch_biggest = excluded.clutch_biggest,
            solo_isolated_t = excluded.solo_isolated_t,
            solo_isolated_ct = excluded.solo_isolated_ct,
            solo_kills = excluded.solo_kills,
            solo_kills_per_round = excluded.solo_kills_per_round,
            profile_opening = excluded.profile_opening,
            profile_trading = excluded.profile_trading,
            profile_closing = excluded.profile_closing,
            profile_sniping = excluded.profile_sniping,
            profile_utility = excluded.profile_utility,
            profile_fragging = excluded.profile_fragging,
            profile_solo = excluded.profile_solo,
            archetype_key = excluded.archetype_key,
            archetype_tier = excluded.archetype_tier,
            archetype_value = excluded.archetype_value,
            utility_damage = excluded.utility_damage,
            flash_assists = excluded.flash_assists,
            enemies_flashed = excluded.enemies_flashed,
            allies_flashed = excluded.allies_flashed,
            grenades_thrown = excluded.grenades_thrown,
            damage_per_grenade = excluded.damage_per_grenade,
            flashes_thrown = excluded.flashes_thrown,
            smokes_thrown = excluded.smokes_thrown,
            aim_accuracy = excluded.aim_accuracy,
            aim_hs_rate = excluded.aim_hs_rate,
            aim_head_acc = excluded.aim_head_acc,
            aim_kpr = excluded.aim_kpr,
            main_weapon = excluded.main_weapon,
            aim_shots = excluded.aim_shots,
            hit_head = excluded.hit_head,
            hit_chest = excluded.hit_chest,
            hit_stomach = excluded.hit_stomach,
            hit_arms = excluded.hit_arms,
            hit_legs = excluded.hit_legs,
            rounds_played = excluded.rounds_played,
            rounds_survived = excluded.rounds_survived,
            multi_2k = excluded.multi_2k,
            multi_3k = excluded.multi_3k,
            multi_4k = excluded.multi_4k,
            multi_5k = excluded.multi_5k,
            rating_points = CASE WHEN excluded.rating_points != 0 THEN excluded.rating_points ELSE gc_match_scoreboard.rating_points END,
            has_win_streak = CASE WHEN excluded.rating_points != 0 OR excluded.has_win_streak != 0 THEN excluded.has_win_streak ELSE gc_match_scoreboard.has_win_streak END,
            clutch_details_json = excluded.clutch_details_json,
            updated_at = CURRENT_TIMESTAMP
        """, (
            str(match_id), pid, nick, level, avatar_url, team, team_name, is_core,
            gc_rating, round_swing, kills, assists, deaths, adr, kdr, kast,
            entry_duels, entry_won, entry_lost, entry_succ, entry_pr,
            entry_won_ct, entry_total_ct, entry_won_t, entry_total_t, rounds_won_after_opening, opening_deaths,
            tr_made, tr_deaths, tr_rate, tr_time,
            untraded_deaths, trades_ct, trades_t,
            cl_sit, cl_won, cl_rate, cl_1v1_w, cl_1v1_t,
            cl_1vn_w, cl_1vn_t, cl_biggest,
            solo_iso_t, solo_iso_ct, solo_kills, solo_kpr,
            prof_opening, prof_trading, prof_closing, prof_sniping,
            prof_utility, prof_fragging, prof_solo,
            arch_key, arch_tier, arch_val,
            ut_dmg, ut_fa, ut_ef, ut_af,
            ut_gr, ut_dpg, flashes_thrown, smokes_thrown,
            aim_acc, aim_hs, aim_head_acc, aim_kpr, aim_weapon,
            aim_shots, hit_head, hit_chest, hit_stomach, hit_arms, hit_legs,
            rounds_played, rounds_survived, multi_2k, multi_3k, multi_4k, multi_5k,
            rating_points, has_win_streak, clutch_details_json
        ))
        
        # Atualiza a tabela matches se o jogador já estiver registrado nessa partida
        cursor.execute("""
        UPDATE matches SET
            kills = CASE WHEN ? > 0 THEN ? ELSE kills END,
            deaths = CASE WHEN ? > 0 THEN ? ELSE deaths END,
            adr = CASE WHEN ? > 0.0 THEN ? ELSE adr END,
            hs_percent = CASE WHEN ? > 0.0 THEN ? ELSE hs_percent END,
            gc_rating = ?,
            round_swing = ?,
            entry_duels = ?,
            entry_won = ?,
            entry_lost = ?,
            entry_success_rate = ?,
            entry_per_round = ?,
            entry_won_ct = ?,
            entry_total_ct = ?,
            entry_won_t = ?,
            entry_total_t = ?,
            rounds_won_after_opening = ?,
            opening_deaths = ?,
            trades_made = ?,
            traded_deaths = ?,
            trade_rate = ?,
            trade_avg_time = ?,
            untraded_deaths = ?,
            trades_ct = ?,
            trades_t = ?,
            clutch_situations = ?,
            clutch_won = ?,
            clutch_rate = ?,
            clutch_1v1_won = ?,
            clutch_1v1_total = ?,
            clutch_1vn_won = ?,
            clutch_1vn_total = ?,
            clutch_biggest = ?,
            solo_isolated_t = ?,
            solo_isolated_ct = ?,
            solo_kills = ?,
            solo_kills_per_round = ?,
            profile_opening = ?,
            profile_trading = ?,
            profile_closing = ?,
            profile_sniping = ?,
            profile_utility = ?,
            profile_fragging = ?,
            profile_solo = ?,
            archetype_key = ?,
            archetype_tier = ?,
            archetype_value = ?,
            utility_damage = ?,
            flash_assists = ?,
            enemies_flashed = ?,
            allies_flashed = ?,
            grenades_thrown = ?,
            damage_per_grenade = ?,
            flashes_thrown = ?,
            smokes_thrown = ?,
            aim_accuracy = ?,
            aim_hs_rate = ?,
            aim_head_acc = ?,
            aim_kpr = ?,
            main_weapon = ?,
            aim_shots = ?,
            hit_head = ?,
            hit_chest = ?,
            hit_stomach = ?,
            hit_arms = ?,
            hit_legs = ?,
            rounds_played = ?,
            rounds_survived = ?,
            multi_2k = ?,
            multi_3k = ?,
            multi_4k = ?,
            multi_5k = ?,
            rating_points = CASE WHEN ? != 0 THEN ? ELSE rating_points END,
            has_win_streak = CASE WHEN ? != 0 OR ? != 0 THEN ? ELSE has_win_streak END,
            clutch_details_json = ?
        WHERE match_id = ? AND player_id = ?
        """, (
            kills, kills,
            deaths, deaths,
            adr, adr,
            aim_hs, aim_hs,
            gc_rating, round_swing,
            entry_duels, entry_won, entry_lost, entry_succ, entry_pr,
            entry_won_ct, entry_total_ct, entry_won_t, entry_total_t, rounds_won_after_opening, opening_deaths,
            tr_made, tr_deaths, tr_rate, tr_time,
            untraded_deaths, trades_ct, trades_t,
            cl_sit, cl_won, cl_rate, cl_1v1_w, cl_1v1_t,
            cl_1vn_w, cl_1vn_t, cl_biggest,
            solo_iso_t, solo_iso_ct, solo_kills, solo_kpr,
            prof_opening, prof_trading, prof_closing, prof_sniping,
            prof_utility, prof_fragging, prof_solo,
            arch_key, arch_tier, arch_val,
            ut_dmg, ut_fa, ut_ef, ut_af,
            ut_gr, ut_dpg, flashes_thrown, smokes_thrown,
            aim_acc, aim_hs, aim_head_acc, aim_kpr, aim_weapon,
            aim_shots, hit_head, hit_chest, hit_stomach, hit_arms, hit_legs,
            rounds_played, rounds_survived, multi_2k, multi_3k, multi_4k, multi_5k,
            rating_points, rating_points,
            rating_points, has_win_streak, has_win_streak,
            clutch_details_json,
            str(match_id), pid
        ))

    match_arch = stats_data.get("archetype") or {}
    match_arch_key = str(match_arch.get("key", "") or "") if isinstance(match_arch, dict) else ""
    match_arch_params = match_arch.get("params", {}) if isinstance(match_arch, dict) else {}
    insights_list = stats_data.get("insights") or []
    rounds_list = stats_data.get("rounds") or []
    compact_rounds = _compact_gc_rounds(rounds_list)
    pistol_wins_a = 0
    pistol_wins_b = 0
    if isinstance(rounds_list, list):
        for rd in rounds_list:
            if not isinstance(rd, dict):
                continue
            econ = rd.get("economy") or {}
            econ_a = (econ.get("A") or {}).get("type", "") if isinstance(econ, dict) else ""
            econ_b = (econ.get("B") or {}).get("type", "") if isinstance(econ, dict) else ""
            if econ_a == "pistol" or econ_b == "pistol":
                wt = str(rd.get("winnerTeam", "") or "").upper()
                if wt == "A":
                    pistol_wins_a += 1
                elif wt == "B":
                    pistol_wins_b += 1

    cursor.execute("""
    INSERT INTO gc_match_insights (
        match_id, match_archetype_key, match_archetype_params, insights_json,
        rounds_count, pistol_wins_a, pistol_wins_b,
        prob_win_a, prob_win_b, demo_url, rounds_json, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(match_id) DO UPDATE SET
        match_archetype_key = excluded.match_archetype_key,
        match_archetype_params = excluded.match_archetype_params,
        insights_json = excluded.insights_json,
        rounds_count = excluded.rounds_count,
        pistol_wins_a = excluded.pistol_wins_a,
        pistol_wins_b = excluded.pistol_wins_b,
        prob_win_a = CASE WHEN excluded.prob_win_a > 0 THEN excluded.prob_win_a ELSE gc_match_insights.prob_win_a END,
        prob_win_b = CASE WHEN excluded.prob_win_b > 0 THEN excluded.prob_win_b ELSE gc_match_insights.prob_win_b END,
        demo_url = CASE WHEN excluded.demo_url != '' THEN excluded.demo_url ELSE gc_match_insights.demo_url END,
        rounds_json = CASE WHEN excluded.rounds_json != '[]' THEN excluded.rounds_json ELSE gc_match_insights.rounds_json END,
        updated_at = CURRENT_TIMESTAMP
    """, (
        str(match_id),
        match_arch_key,
        json.dumps(match_arch_params, ensure_ascii=False),
        json.dumps(insights_list if isinstance(insights_list, list) else [], ensure_ascii=False),
        len(rounds_list) if isinstance(rounds_list, list) else 0,
        pistol_wins_a,
        pistol_wins_b,
        prob_win_a,
        prob_win_b,
        demo_url,
        json.dumps(compact_rounds, ensure_ascii=False),
    ))

    played_at = parse_gc_timestamp_to_utc(lobby_data)
    if played_at:
        cursor.execute(
            "UPDATE matches SET played_at = ? WHERE match_id = ? AND (played_at IS NULL OR played_at = '')",
            (played_at, str(match_id)),
        )

    conn.commit()
    conn.close()


def _decode_insight_row(row: sqlite3.Row) -> Dict[str, Any]:
    keys = set(row.keys())
    try:
        params = json.loads(row["match_archetype_params"] or "{}")
    except (ValueError, TypeError):
        params = {}
    try:
        insights = json.loads(row["insights_json"] or "[]")
    except (ValueError, TypeError):
        insights = []
    try:
        rounds = json.loads(row["rounds_json"] or "[]") if "rounds_json" in keys else []
    except (ValueError, TypeError):
        rounds = []
    return {
        "match_id": str(row["match_id"]),
        "match_archetype_key": str(row["match_archetype_key"] or ""),
        "match_archetype_params": params if isinstance(params, dict) else {},
        "insights": insights if isinstance(insights, list) else [],
        "rounds_count": int(row["rounds_count"] or 0),
        "pistol_wins_a": int(row["pistol_wins_a"] or 0),
        "pistol_wins_b": int(row["pistol_wins_b"] or 0),
        "prob_win_a": float(row["prob_win_a"] or 0.0) if "prob_win_a" in keys else 0.0,
        "prob_win_b": float(row["prob_win_b"] or 0.0) if "prob_win_b" in keys else 0.0,
        "demo_url": str(row["demo_url"] or "") if "demo_url" in keys else "",
        "rounds": rounds if isinstance(rounds, list) else [],
    }


def get_gc_match_insights(match_id: str, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    """Return decoded GC match archetype, insights, and pistol counts for one match."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM gc_match_insights WHERE match_id = ?",
            (str(match_id),),
        ).fetchone()
        return _decode_insight_row(row) if row is not None else None
    finally:
        conn.close()


def get_all_gc_match_insights(db_path: str = DB_PATH) -> Dict[str, Dict[str, Any]]:
    """Bulk-load all GC match insights keyed by match_id."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM gc_match_insights").fetchall()
        return {str(r["match_id"]): _decode_insight_row(r) for r in rows}
    finally:
        conn.close()

def get_gc_match_scoreboard(match_id: str, db_path: str = DB_PATH) -> pd.DataFrame:
    """Retorna o scoreboard completo dos 10 jogadores de uma partida da GC."""
    conn = get_connection(db_path)
    q = """
    SELECT * FROM gc_match_scoreboard
    WHERE match_id = ?
    ORDER BY team ASC, gc_rating DESC, kills DESC
    """
    df = pd.read_sql_query(q, conn, params=[str(match_id)])
    conn.close()
    return df


def get_gc_squad_scoreboards_map(db_path: str = DB_PATH) -> Dict[str, List[Dict[str, Any]]]:
    """Bulk-load GC scoreboard rows restricted ONLY to known squad players, keyed by match_id."""
    conn = get_connection(db_path)
    try:
        placeholders = ",".join(["?" for _ in CORE_PLAYERS])
        rows = conn.execute(
            f"""
            SELECT * FROM gc_match_scoreboard
            WHERE is_core_squad = 1 OR nick IN ({placeholders})
            ORDER BY match_id ASC, gc_rating DESC, kills DESC
            """,
            list(CORE_PLAYERS),
        ).fetchall()
        result: Dict[str, List[Dict[str, Any]]] = {}
        for r in rows:
            item = dict(r)
            mid = str(item.get("match_id") or "")
            if not mid:
                continue
            try:
                clutch_raw = json.loads(item.get("clutch_details_json") or "[]")
            except (ValueError, TypeError):
                clutch_raw = []
            item["clutch_details"] = clutch_raw if isinstance(clutch_raw, list) else []
            item["diff"] = int(item.get("kills") or 0) - int(item.get("deaths") or 0)
            result.setdefault(mid, []).append(item)
        return result
    finally:
        conn.close()

def get_gc_advanced_squad_stats(month: Optional[str] = None, db_path: str = DB_PATH) -> pd.DataFrame:
    """
    Calcula médias e totais consolidados das novas estatísticas da GC (Entries, Trades, Clutch,
    Solo/Lurk, Perfil 7 Pilares, Arquétipos, Utilitárias, Mira, Hitboxes reais e Multi-Kills).
    """
    conn = get_connection(db_path)
    placeholders = ",".join(["?" for _ in CORE_PLAYERS])
    conditions = [
        f"p.nick IN ({placeholders})",
        "m.platform = 'GC'",
        "(m.aim_accuracy > 0 OR m.entry_duels > 0 OR m.trades_made > 0 OR m.utility_damage > 0)"
    ]
    params = list(CORE_PLAYERS)
    if month and month != "Todos":
        conditions.append("m.month = ?")
        params.append(month)
    where_c = " AND ".join(conditions)
    
    query = f"""
    SELECT 
        p.nick,
        p.player_id,
        p.level,
        COUNT(m.match_id) as analyzed_matches,
        -- Geral & Impacto
        SUM(COALESCE(sb.kills, m.kills, 0)) as total_kills,
        SUM(COALESCE(sb.assists, 0)) as total_assists,
        SUM(COALESCE(sb.deaths, m.deaths, 0)) as total_deaths,
        ROUND(AVG(NULLIF(COALESCE(sb.adr, m.adr), 0.0)), 1) as avg_adr,
        ROUND(AVG(NULLIF(sb.kdr, 0.0)), 2) as avg_kdr,
        ROUND(AVG(NULLIF(sb.kast, 0.0)), 1) as avg_kast,
        ROUND(AVG(CASE WHEN COALESCE(sb.rating_points, m.rating_points, 0) != 0 THEN COALESCE(sb.rating_points, m.rating_points) ELSE COALESCE(m.rating_diff, 0) END), 1) as avg_rating_points,
        SUM(CASE WHEN COALESCE(sb.rating_points, m.rating_points, 0) != 0 THEN COALESCE(sb.rating_points, m.rating_points) ELSE COALESCE(m.rating_diff, 0) END) as total_rating_points,
        ROUND(AVG(NULLIF(m.gc_rating, 0.0)), 2) as avg_gc_rating,
        ROUND(AVG(m.round_swing), 4) as avg_round_swing,
        ROUND(SUM(m.round_swing), 3) as total_round_swing,
        -- Entries
        SUM(m.entry_duels) as total_entry_duels,
        SUM(m.entry_won) as total_entry_won,
        SUM(m.entry_lost) as total_entry_lost,
        SUM(COALESCE(m.opening_deaths, 0)) as total_opening_deaths,
        ROUND(CAST(SUM(m.entry_won) AS FLOAT) / NULLIF(SUM(m.entry_duels), 0) * 100, 1) as entry_success_rate,
        ROUND(AVG(NULLIF(m.entry_per_round, 0.0)), 2) as avg_entry_per_round,
        SUM(m.entry_won_ct) as total_entry_won_ct,
        SUM(m.entry_total_ct) as total_entry_total_ct,
        ROUND(CAST(SUM(m.entry_won_ct) AS FLOAT) / NULLIF(SUM(m.entry_total_ct), 0) * 100, 1) as entry_ct_rate,
        SUM(m.entry_won_t) as total_entry_won_t,
        SUM(m.entry_total_t) as total_entry_total_t,
        ROUND(CAST(SUM(m.entry_won_t) AS FLOAT) / NULLIF(SUM(m.entry_total_t), 0) * 100, 1) as entry_t_rate,
        SUM(m.rounds_won_after_opening) as total_rounds_won_after_opening,
        ROUND(CAST(SUM(m.rounds_won_after_opening) AS FLOAT) / NULLIF(SUM(m.entry_won), 0) * 100, 1) as opening_conversion_rate,
        -- Trades
        SUM(m.trades_made) as total_trades_made,
        ROUND(CAST(SUM(m.trades_made) AS FLOAT) / COUNT(m.match_id), 1) as avg_trades_per_match,
        SUM(m.traded_deaths) as total_traded_deaths,
        ROUND(AVG(NULLIF(m.trade_rate, 0.0)), 1) as avg_trade_rate,
        ROUND(AVG(NULLIF(m.trade_avg_time, 0.0)), 1) as avg_trade_time,
        SUM(m.untraded_deaths) as total_untraded_deaths,
        SUM(m.trades_ct) as total_trades_ct,
        SUM(m.trades_t) as total_trades_t,
        -- Clutch
        SUM(m.clutch_situations) as total_clutches,
        SUM(m.clutch_won) as total_clutches_won,
        ROUND(CAST(SUM(m.clutch_won) AS FLOAT) / COUNT(m.match_id), 2) as avg_clutches_per_match,
        ROUND(CAST(SUM(m.clutch_won) AS FLOAT) / NULLIF(SUM(m.clutch_situations), 0) * 100, 1) as clutch_win_rate,
        SUM(m.clutch_1v1_won) as total_1v1_won,
        SUM(m.clutch_1v1_total) as total_1v1_played,
        SUM(m.clutch_1vn_won) as total_1vn_won,
        SUM(m.clutch_1vn_total) as total_1vn_played,
        -- Solo / Lurk
        ROUND(AVG(NULLIF(m.solo_isolated_t, 0.0)), 1) as avg_solo_isolated_t,
        ROUND(AVG(NULLIF(m.solo_isolated_ct, 0.0)), 1) as avg_solo_isolated_ct,
        SUM(m.solo_kills) as total_solo_kills,
        ROUND(AVG(NULLIF(m.solo_kills_per_round, 0.0)), 3) as avg_solo_kpr,
        -- Perfil Oficial GC (7 Pilares)
        ROUND(AVG(NULLIF(m.profile_opening, 0.0)), 2) as avg_profile_opening,
        ROUND(AVG(NULLIF(m.profile_trading, 0.0)), 2) as avg_profile_trading,
        ROUND(AVG(NULLIF(m.profile_closing, 0.0)), 2) as avg_profile_closing,
        ROUND(AVG(NULLIF(m.profile_sniping, 0.0)), 2) as avg_profile_sniping,
        ROUND(AVG(NULLIF(m.profile_utility, 0.0)), 2) as avg_profile_utility,
        ROUND(AVG(NULLIF(m.profile_fragging, 0.0)), 2) as avg_profile_fragging,
        ROUND(AVG(NULLIF(m.profile_solo, 0.0)), 2) as avg_profile_solo,
        -- Utilitárias
        SUM(m.utility_damage) as total_util_damage,
        ROUND(AVG(NULLIF(m.utility_damage, 0)), 1) as avg_util_damage,
        SUM(m.flash_assists) as total_flash_assists,
        ROUND(CAST(SUM(m.flash_assists) AS FLOAT) / COUNT(m.match_id), 2) as avg_flash_assists_per_match,
        SUM(m.enemies_flashed) as total_enemies_flashed,
        ROUND(CAST(SUM(m.enemies_flashed) AS FLOAT) / COUNT(m.match_id), 1) as avg_enemies_flashed_per_match,
        SUM(m.allies_flashed) as total_allies_flashed,
        ROUND(CAST(SUM(m.allies_flashed) AS FLOAT) / COUNT(m.match_id), 1) as avg_allies_flashed_per_match,
        SUM(m.grenades_thrown) as total_grenades,
        ROUND(CAST(SUM(m.grenades_thrown) AS FLOAT) / COUNT(m.match_id), 1) as avg_grenades_per_match,
        SUM(m.flashes_thrown) as total_flashes_thrown,
        SUM(m.smokes_thrown) as total_smokes_thrown,
        ROUND(AVG(NULLIF(m.damage_per_grenade, 0.0)), 1) as avg_damage_per_grenade,
        -- Mira & Hitboxes Reais
        ROUND(AVG(NULLIF(m.aim_accuracy, 0.0)), 1) as avg_accuracy,
        ROUND(AVG(NULLIF(m.aim_hs_rate, 0.0)), 1) as avg_hs_rate,
        ROUND(AVG(NULLIF(m.aim_head_acc, 0.0)), 1) as avg_head_acc,
        ROUND(AVG(NULLIF(m.aim_kpr, 0.0)), 2) as avg_kpr,
        SUM(m.aim_shots) as total_aim_shots,
        SUM(m.hit_head) as total_hit_head,
        SUM(m.hit_chest) as total_hit_chest,
        SUM(m.hit_stomach) as total_hit_stomach,
        SUM(m.hit_arms) as total_hit_arms,
        SUM(m.hit_legs) as total_hit_legs,
        -- Multi-Kills & Sobrevivência
        SUM(m.multi_2k) as total_2k,
        SUM(m.multi_3k) as total_3k,
        SUM(m.multi_4k) as total_4k,
        SUM(m.multi_5k) as total_5k,
        ROUND(CAST(SUM(m.rounds_survived) AS FLOAT) / NULLIF(SUM(m.rounds_played), 0) * 100, 1) as avg_survival_rate
    FROM players p
    JOIN matches m ON p.player_id = m.player_id
    LEFT JOIN gc_match_scoreboard sb ON sb.match_id = m.match_id AND sb.player_id = m.player_id
    WHERE {where_c}
    GROUP BY p.nick, p.player_id, p.level
    ORDER BY avg_gc_rating DESC, analyzed_matches DESC
    """
    df = pd.read_sql_query(query, conn, params=params)
    if not df.empty:
        arch_rows = conn.execute(
            f"""
            SELECT m.player_id, m.archetype_key, COUNT(*) as cnt
            FROM players p
            JOIN matches m ON p.player_id = m.player_id
            WHERE {where_c} AND m.archetype_key IS NOT NULL AND m.archetype_key != ''
            GROUP BY m.player_id, m.archetype_key
            ORDER BY m.player_id ASC, cnt DESC
            """,
            params,
        ).fetchall()
        top_arch: Dict[int, str] = {}
        for r in arch_rows:
            pid_val = int(r[0])
            if pid_val not in top_arch:
                top_arch[pid_val] = str(r[1])
        df["top_archetype_key"] = df["player_id"].map(lambda x: top_arch.get(int(x), ""))

        weapon_rows = conn.execute(
            f"""
            SELECT m.player_id, m.main_weapon, COUNT(*) as cnt
            FROM players p
            JOIN matches m ON p.player_id = m.player_id
            WHERE {where_c} AND m.main_weapon IS NOT NULL AND m.main_weapon != ''
            GROUP BY m.player_id, m.main_weapon
            ORDER BY m.player_id ASC, cnt DESC
            """,
            params,
        ).fetchall()
        top_weapon: Dict[int, str] = {}
        for r in weapon_rows:
            pid_val = int(r[0])
            if pid_val not in top_weapon:
                top_weapon[pid_val] = str(r[1])
        df["top_weapon"] = df["player_id"].map(lambda x: top_weapon.get(int(x), ""))
    conn.close()
    return df


def _previous_month_str(month_str: str) -> str:
    """Return the 'YYYY-MM' string immediately before month_str, or '' if invalid."""
    try:
        parts = str(month_str).split("-")
        year, month = int(parts[0]), int(parts[1])
        if month <= 1:
            return f"{year - 1:04d}-12"
        return f"{year:04d}-{month - 1:02d}"
    except (ValueError, IndexError, TypeError):
        return ""


def get_gc_levels_snapshot(db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    """Return raw per-player GC rating points, recent deltas, and scoreboard levels for CORE_PLAYERS."""
    conn = get_connection(db_path)
    try:
        placeholders = ",".join(["?" for _ in CORE_PLAYERS])
        rows = conn.execute(
            f"""
            SELECT
                p.player_id,
                p.nick,
                p.level AS stored_level,
                p.avatar_url AS player_avatar_url,
                m.match_id,
                m.month,
                m.map,
                m.win,
                m.rating_player,
                m.rating_diff,
                m.rating_points AS m_rating_points,
                m.played_at,
                s.level AS sb_level,
                s.avatar_url AS sb_avatar_url,
                s.rating_points AS sb_rating_points,
                s.has_win_streak AS sb_has_win_streak
            FROM players p
            JOIN matches m ON p.player_id = m.player_id
            LEFT JOIN gc_match_scoreboard s
                ON m.match_id = s.match_id AND m.player_id = s.player_id
            WHERE p.nick IN ({placeholders})
              AND m.platform = 'GC'
              AND m.rating_player > 0
            ORDER BY
                p.nick ASC,
                m.month DESC,
                COALESCE(NULLIF(m.played_at, ''), m.month || '-01T00:00:00Z') DESC,
                CAST(m.match_id AS INTEGER) DESC
            """,
            list(CORE_PLAYERS),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return []

    latest_month = max((str(r["month"] or "") for r in rows), default="")
    active_months = {m for m in (latest_month, _previous_month_str(latest_month)) if m}

    grouped: Dict[str, List[sqlite3.Row]] = {}
    for r in rows:
        grouped.setdefault(str(r["nick"]), []).append(r)

    def _effective_diff(row: sqlite3.Row) -> int:
        sb_rp = row["sb_rating_points"]
        if sb_rp is not None and int(sb_rp or 0) != 0:
            return int(sb_rp)
        m_rp = row["m_rating_points"]
        if m_rp is not None and int(m_rp or 0) != 0:
            return int(m_rp)
        m_rd = row["rating_diff"]
        return int(m_rd or 0) if m_rd is not None else 0

    snapshots: List[Dict[str, Any]] = []
    for nick, prows in grouped.items():
        latest = prows[0]
        last_sb_level: Optional[int] = None
        last_sb_is_latest = False
        avatar_url = str(latest["player_avatar_url"] or "").strip()

        for idx, r in enumerate(prows):
            sb_lv = r["sb_level"]
            if last_sb_level is None and sb_lv is not None and int(sb_lv or 0) > 0:
                last_sb_level = int(sb_lv)
                last_sb_is_latest = idx == 0
            sb_av = str(r["sb_avatar_url"] or "").strip()
            if sb_av and (not avatar_url or avatar_url == str(latest["player_avatar_url"] or "").strip()):
                avatar_url = sb_av
                if last_sb_level is not None:
                    break
            elif last_sb_level is not None and avatar_url:
                break

        recent_matches = [
            {
                "match_id": str(r["match_id"]),
                "map": str(r["map"] or ""),
                "win": int(r["win"] or 0),
                "diff": _effective_diff(r),
                "points": int(r["rating_player"] or 0),
                "played_at": str(r["played_at"] or ""),
                "month": str(r["month"] or ""),
            }
            for r in prows[:5]
        ]

        points_list = [int(r["rating_player"] or 0) for r in prows]
        total_matches = len(prows)
        gc_wins = sum(1 for r in prows if int(r["win"] or 0) > 0)
        month_rows = [r for r in prows if str(r["month"] or "") == latest_month]

        last_month = str(latest["month"] or "")
        stored_lv_raw = latest["stored_level"]
        stored_level = int(stored_lv_raw) if stored_lv_raw is not None and int(stored_lv_raw or 0) > 0 else None
        has_win_streak = int(latest["sb_has_win_streak"] or 0) if latest["sb_level"] is not None else 0

        snapshots.append(
            {
                "nick": nick,
                "player_id": int(latest["player_id"]),
                "avatar_url": avatar_url,
                "stored_level": stored_level,
                "current_points": int(latest["rating_player"] or 0),
                "last_match_diff": _effective_diff(latest),
                "last_match_win": int(latest["win"] or 0),
                "last_played_at": str(latest["played_at"] or ""),
                "last_month": last_month,
                "last_sb_level": last_sb_level,
                "last_sb_is_latest": last_sb_is_latest,
                "has_win_streak": has_win_streak,
                "recent_matches": recent_matches,
                "recent_5_delta": sum(item["diff"] for item in recent_matches),
                "month_delta": sum(_effective_diff(r) for r in month_rows),
                "month_matches": len(month_rows),
                "peak_points": max(points_list),
                "min_points": min(points_list),
                "total_gc_matches": total_matches,
                "gc_wins": gc_wins,
                "gc_win_rate": round(gc_wins / total_matches * 100.0, 1) if total_matches > 0 else 0.0,
                "is_active": last_month in active_months,
                "latest_month": latest_month,
            }
        )

    return snapshots
