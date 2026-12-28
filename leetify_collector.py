import os
import sys
import time
import requests
from collections import defaultdict
from typing import Dict, List, Any, Optional
from database import (
    get_connection,
    DB_PATH,
    get_known_match_ids,
    save_matches,
    save_monthly_stats,
    save_leetify_profile,
    find_matching_gc_match,
    enrich_gc_match_telemetry,
    backfill_match_played_at,
)

# Garante suporte a UTF-8 no terminal Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

SQUAD_PLAYERS = {
    'KrannDy':      {'player_id': 108698,  'steam_id': '76561198063961202'},
    'Aquarista':    {'player_id': 87484,   'steam_id': '76561198189457421'},
    'Art':          {'player_id': 108939,  'steam_id': '76561198063957152'},
    'Cherki':       {'player_id': 540777,  'steam_id': '76561198142174476'},
    'Death':        {'player_id': 318687,  'steam_id': '76561198228725928'},
    'Kinha':        {'player_id': 108940,  'steam_id': '76561198135651044'},
    'mch':          {'player_id': 89302,   'steam_id': '76561198212784573'},
    'The merdas':   {'player_id': 2502581, 'steam_id': '76561199051796322'},
    'Coquinha':     {'player_id': 2492447, 'steam_id': '76561199516992485'},
    'Allan Daniel': {'player_id': 2650509, 'steam_id': '76561199238615143'},
    'Daniel':       {'player_id': 2734005, 'steam_id': '76561198993159598'}
}

def get_leetify_headers() -> Dict[str, str]:
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    api_key = os.environ.get("LEETIFY_API_KEY", "").strip()
    if not api_key:
        try:
            from collector import load_config
            cfg = load_config()
            api_key = str(cfg.get("leetify_api_key", "")).strip()
        except Exception:
            api_key = ""
    if api_key:
        headers['Authorization'] = f"Bearer {api_key}"
        headers['_leetify_key'] = api_key
    return headers

def fetch_player_steam_matches(steam_id: str) -> List[Dict[str, Any]]:
    """Busca as partidas do jogador no Leetify (Matchmaking, Premier e Gamers Club)."""
    url = f"https://api-public.cs-prod.leetify.com/v3/profile/matches?steam64_id={steam_id}"
    headers = get_leetify_headers()
    
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=headers, timeout=25)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    return data
            elif resp.status_code == 429:
                time.sleep(5 * (attempt + 1))
            else:
                break
        except Exception:
            time.sleep(1)
    return []

def _ratio_to_pct(val: Any, digits: int = 1) -> float:
    """Normalize a 0..1 ratio or 0..100 percentage safely to percentage scale."""
    if val is None:
        return 0.0
    try:
        num = float(val)
    except (TypeError, ValueError):
        return 0.0
    if num == 0.0:
        return 0.0
    return round(num * 100, digits) if -1.0 <= num <= 1.0 else round(num, digits)


def _safe_float_field(val: Any, digits: int = 2) -> float:
    if val is None:
        return 0.0
    try:
        return round(float(val), digits)
    except (TypeError, ValueError):
        return 0.0


def _safe_int_field(val: Any) -> int:
    if val is None:
        return 0
    try:
        return int(val)
    except (TypeError, ValueError):
        return 0


def fetch_player_leetify_profile(steam_id: str) -> Optional[Dict[str, Any]]:
    """Fetch official player profile (ranks, 0-100 ratings, lifetime stats) from Leetify /v3/profile."""
    headers = get_leetify_headers()
    if "Authorization" not in headers:
        return None
    url = f"https://api-public.cs-prod.leetify.com/v3/profile?steam64_id={steam_id}"
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=headers, timeout=25)
            if resp.status_code == 200:
                data = resp.json()
                return data if isinstance(data, dict) else None
            if resp.status_code == 429:
                time.sleep(5 * (attempt + 1))
            else:
                return None
        except Exception:
            time.sleep(1)
    return None


def parse_leetify_profile(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Parse a Leetify ProfileResponse payload into flat DB-ready columns."""
    if not isinstance(raw, dict):
        return {}
    ranks = raw.get("ranks") or {}
    rating = raw.get("rating") or {}
    stats = raw.get("stats") or {}

    raw_ct_lr = rating.get("ct_leetify")
    raw_t_lr = rating.get("t_leetify")
    ct_lr = round(float(raw_ct_lr) * 100, 2) if raw_ct_lr is not None and abs(float(raw_ct_lr)) <= 0.5 else _safe_float_field(raw_ct_lr, 2)
    t_lr = round(float(raw_t_lr) * 100, 2) if raw_t_lr is not None and abs(float(raw_t_lr)) <= 0.5 else _safe_float_field(raw_t_lr, 2)

    return {
        "privacy_mode": str(raw.get("privacy_mode") or ""),
        "winrate": _ratio_to_pct(raw.get("winrate"), 1),
        "total_matches": _safe_int_field(raw.get("total_matches")),
        "first_match_date": str(raw.get("first_match_date") or ""),
        "rank_leetify": _safe_float_field(ranks.get("leetify"), 2),
        "rank_premier": _safe_int_field(ranks.get("premier")),
        "rank_faceit": _safe_int_field(ranks.get("faceit")),
        "rank_faceit_elo": _safe_int_field(ranks.get("faceit_elo")),
        "rank_wingman": _safe_int_field(ranks.get("wingman")),
        "rank_renown": _safe_int_field(ranks.get("renown")),
        "competitive_ranks": ranks.get("competitive") if isinstance(ranks.get("competitive"), list) else [],
        "rating_aim": _safe_float_field(rating.get("aim"), 1),
        "rating_positioning": _safe_float_field(rating.get("positioning"), 1),
        "rating_utility": _safe_float_field(rating.get("utility"), 1),
        "rating_clutch": _safe_float_field(rating.get("clutch"), 4),
        "rating_opening": _safe_float_field(rating.get("opening"), 4),
        "rating_ct_leetify": ct_lr,
        "rating_t_leetify": t_lr,
        "stat_accuracy_enemy_spotted": _ratio_to_pct(stats.get("accuracy_enemy_spotted"), 1),
        "stat_accuracy_head": _ratio_to_pct(stats.get("accuracy_head"), 1),
        "stat_counter_strafe": _ratio_to_pct(stats.get("counter_strafing_good_shots_ratio"), 1),
        "stat_ct_opening_aggression": _ratio_to_pct(stats.get("ct_opening_aggression_success_rate"), 1),
        "stat_ct_opening_duel": _ratio_to_pct(stats.get("ct_opening_duel_success_percentage"), 1),
        "stat_t_opening_aggression": _ratio_to_pct(stats.get("t_opening_aggression_success_rate"), 1),
        "stat_t_opening_duel": _ratio_to_pct(stats.get("t_opening_duel_success_percentage"), 1),
        "stat_flash_foe_avg_duration": _safe_float_field(stats.get("flashbang_hit_foe_avg_duration"), 2),
        "stat_flash_foe_per_flash": _safe_float_field(stats.get("flashbang_hit_foe_per_flashbang"), 2),
        "stat_flash_friend_per_flash": _safe_float_field(stats.get("flashbang_hit_friend_per_flashbang"), 2),
        "stat_flash_leading_to_kill": _safe_float_field(stats.get("flashbang_leading_to_kill"), 2),
        "stat_flash_thrown": _safe_float_field(stats.get("flashbang_thrown"), 1),
        "stat_he_foes_damage_avg": _safe_float_field(stats.get("he_foes_damage_avg"), 1),
        "stat_he_friends_damage_avg": _safe_float_field(stats.get("he_friends_damage_avg"), 1),
        "stat_preaim": _safe_float_field(stats.get("preaim"), 1),
        "stat_reaction_time_ms": _safe_float_field(stats.get("reaction_time_ms"), 0),
        "stat_spray_accuracy": _ratio_to_pct(stats.get("spray_accuracy"), 1),
        "stat_trade_kills_pct": _ratio_to_pct(stats.get("trade_kills_success_percentage"), 1),
        "stat_traded_deaths_pct": _ratio_to_pct(stats.get("traded_deaths_success_percentage"), 1),
        "stat_trade_opp_per_round": _safe_float_field(stats.get("trade_kill_opportunities_per_round"), 2),
        "stat_utility_on_death_avg": _safe_float_field(stats.get("utility_on_death_avg"), 1),
        "bans": raw.get("bans") if isinstance(raw.get("bans"), list) else [],
        "recent_teammates": raw.get("recent_teammates") if isinstance(raw.get("recent_teammates"), list) else [],
        "recent_matches": [
            {
                "id": str(rm.get("id") or ""),
                "finished_at": str(rm.get("finished_at") or ""),
                "data_source": str(rm.get("data_source") or ""),
                "outcome": str(rm.get("outcome") or ""),
                "rank": _safe_int_field(rm.get("rank")),
                "rank_type": str(rm.get("rank_type") or ""),
                "map_name": str(rm.get("map_name") or ""),
                "leetify_rating": _safe_float_field(rm.get("leetify_rating"), 4),
                "score": rm.get("score") if isinstance(rm.get("score"), list) else [],
            }
            for rm in (raw.get("recent_matches") if isinstance(raw.get("recent_matches"), list) else [])[:30]
            if isinstance(rm, dict)
        ],
    }


def sync_leetify_profiles(db_path: str = DB_PATH) -> int:
    """Sync official Leetify /v3/profile snapshots (ranks, 0-100 ratings, lifetime stats) for the squad."""
    updated = 0
    for nick, info in SQUAD_PLAYERS.items():
        pid = info["player_id"]
        sid = info["steam_id"]
        raw = fetch_player_leetify_profile(sid)
        if not raw:
            continue
        parsed = parse_leetify_profile(raw)
        if parsed:
            save_leetify_profile(pid, sid, parsed, db_path=db_path)
            updated += 1
            print(f"  [P] {nick:10s} -> perfil Leetify atualizado (Premier: {parsed.get('rank_premier', 0)}, Aim: {parsed.get('rating_aim', 0):.1f}).")
        time.sleep(0.15)
    return updated


def parse_leetify_player_stat(player_stat: Dict[str, Any]) -> Dict[str, Any]:
    """Extrai todas as métricas avançadas de telemetria da Leetify em unidades amigáveis."""
    kills = player_stat.get('total_kills', 0)
    deaths = player_stat.get('total_deaths', 0)
    adr = round(player_stat.get('dpr', 0.0), 1)
    
    # HS% Real: (total_hs_kills / total_kills) * 100
    total_hs = player_stat.get('total_hs_kills')
    if total_hs is not None and kills > 0:
        hs_pct = round((total_hs / kills) * 100, 1)
    else:
        raw_head_acc = player_stat.get('accuracy_head', 0.0)
        hs_pct = round(raw_head_acc * 100, 1) if raw_head_acc > 0 else 0.0

    # Tempo de reação em ms (Leetify retorna em segundos ex: 0.4219 -> 422 ms)
    raw_rt = player_stat.get('reaction_time')
    reaction_time = round(raw_rt * 1000, 0) if raw_rt is not None else 0.0

    # Ângulo de erro na abertura de pixel (em graus, menor é melhor)
    raw_preaim = player_stat.get('preaim')
    preaim = round(raw_preaim, 1) if raw_preaim is not None else 0.0

    # Precisão de rajada/spray (0 a 100%)
    raw_spray = player_stat.get('spray_accuracy')
    spray_accuracy = round(raw_spray * 100, 1) if raw_spray is not None else 0.0

    # Eficiência de Counter-Strafe (% tiros dados 100% parado)
    raw_cs = player_stat.get('counter_strafing_shots_good_ratio')
    counter_strafe_pct = round(raw_cs * 100, 1) if raw_cs is not None else 0.0

    # Sucesso em vingar a morte de parceiro (Trade Kills %)
    raw_trade_k = player_stat.get('trade_kills_success_percentage')
    trade_kill_pct = round(raw_trade_k * 100, 1) if raw_trade_k is not None else 0.0

    # Sucesso do time em vingar a sua morte (Traded Deaths %)
    raw_trade_d = player_stat.get('traded_deaths_success_percentage')
    traded_death_pct = round(raw_trade_d * 100, 1) if raw_trade_d is not None else 0.0

    # Duração média de cegueira causada no inimigo (em segundos)
    raw_flash = player_stat.get('flashbang_hit_foe_avg_duration')
    flash_duration_avg = round(raw_flash, 2) if raw_flash is not None else 0.0

    # Dano médio causado por granada HE
    raw_he = player_stat.get('he_foes_damage_avg')
    he_damage_avg = round(raw_he, 1) if raw_he is not None else 0.0

    # Desperdício de utilitários na morte (valor médio em $)
    raw_util = player_stat.get('utility_on_death_avg')
    utility_on_death_avg = round(raw_util, 1) if raw_util is not None else 0.0

    # Leetify ratings (+/- %)
    raw_lr = player_stat.get('leetify_rating')
    leetify_rating = round(raw_lr * 100, 2) if raw_lr is not None else 0.0

    raw_ct_lr = player_stat.get('ct_leetify_rating')
    ct_leetify_rating = round(raw_ct_lr * 100, 2) if raw_ct_lr is not None else 0.0

    raw_t_lr = player_stat.get('t_leetify_rating')
    t_leetify_rating = round(raw_t_lr * 100, 2) if raw_t_lr is not None else 0.0

    return {
        "kills": kills,
        "deaths": deaths,
        "adr": adr,
        "hs_percent": hs_pct,
        "reaction_time": reaction_time,
        "preaim": preaim,
        "spray_accuracy": spray_accuracy,
        "counter_strafe_pct": counter_strafe_pct,
        "trade_kill_pct": trade_kill_pct,
        "traded_death_pct": traded_death_pct,
        "flash_duration_avg": flash_duration_avg,
        "he_damage_avg": he_damage_avg,
        "utility_on_death_avg": utility_on_death_avg,
        "leetify_rating": leetify_rating,
        "ct_leetify_rating": ct_leetify_rating,
        "t_leetify_rating": t_leetify_rating,
        "accuracy_general": _ratio_to_pct(player_stat.get("accuracy"), 1),
        "accuracy_enemy_spotted": _ratio_to_pct(player_stat.get("accuracy_enemy_spotted"), 1),
        "accuracy_head": _ratio_to_pct(player_stat.get("accuracy_head"), 1),
        "flash_leading_to_kill": _safe_int_field(player_stat.get("flashbang_leading_to_kill")),
        "flash_hit_foe": _safe_int_field(player_stat.get("flashbang_hit_foe")),
        "flash_hit_friend": _safe_int_field(player_stat.get("flashbang_hit_friend")),
        "flash_thrown_leetify": _safe_int_field(player_stat.get("flashbang_thrown")),
        "flash_assist_leetify": _safe_int_field(player_stat.get("flash_assist")),
        "he_friends_damage_avg": _safe_float_field(player_stat.get("he_friends_damage_avg"), 1),
        "he_thrown_leetify": _safe_int_field(player_stat.get("he_thrown")),
        "molotov_thrown_leetify": _safe_int_field(player_stat.get("molotov_thrown")),
        "smoke_thrown_leetify": _safe_int_field(player_stat.get("smoke_thrown")),
        "rounds_survived_pct": _ratio_to_pct(player_stat.get("rounds_survived_percentage"), 1),
        "trade_kill_opp_per_round": _safe_float_field(player_stat.get("trade_kill_opportunities_per_round"), 2),
        "trade_kill_attempts_pct": _ratio_to_pct(player_stat.get("trade_kill_attempts_percentage"), 1),
        "traded_death_attempts_pct": _ratio_to_pct(player_stat.get("traded_death_attempts_percentage"), 1),
        "mvps": _safe_int_field(player_stat.get("mvps")),
        "leetify_2k": _safe_int_field(player_stat.get("multi2k")),
        "leetify_3k": _safe_int_field(player_stat.get("multi3k")),
        "leetify_4k": _safe_int_field(player_stat.get("multi4k")),
        "leetify_5k": _safe_int_field(player_stat.get("multi5k")),
        "leetify_assists": _safe_int_field(player_stat.get("total_assists")),
        "leetify_damage": _safe_int_field(player_stat.get("total_damage")),
        "leetify_rounds_count": _safe_int_field(player_stat.get("rounds_count")),
        "leetify_rounds_won": _safe_int_field(player_stat.get("rounds_won")),
        "leetify_rounds_lost": _safe_int_field(player_stat.get("rounds_lost")),
        "leetify_rounds_survived": _safe_int_field(player_stat.get("rounds_survived")),
        "shots_fired_leetify": _safe_int_field(player_stat.get("shots_fired")),
        "shots_fired_enemy_spotted": _safe_int_field(player_stat.get("shots_fired_enemy_spotted")),
        "shots_hit_foe": _safe_int_field(player_stat.get("shots_hit_foe")),
        "shots_hit_foe_head": _safe_int_field(player_stat.get("shots_hit_foe_head")),
        "shots_hit_friend": _safe_int_field(player_stat.get("shots_hit_friend")),
        "shots_hit_friend_head": _safe_int_field(player_stat.get("shots_hit_friend_head")),
        "cs_shots_good": _safe_int_field(player_stat.get("counter_strafing_shots_good")),
        "cs_shots_bad": _safe_int_field(player_stat.get("counter_strafing_shots_bad")),
        "trade_kill_opps": _safe_int_field(player_stat.get("trade_kill_opportunities")),
        "trade_kill_attempts_cnt": _safe_int_field(player_stat.get("trade_kill_attempts")),
        "trade_kills_succeed": _safe_int_field(player_stat.get("trade_kills_succeed")),
        "traded_death_opps": _safe_int_field(player_stat.get("traded_death_opportunities")),
        "traded_death_attempts_cnt": _safe_int_field(player_stat.get("traded_death_attempts")),
        "traded_deaths_succeed": _safe_int_field(player_stat.get("traded_deaths_succeed")),
    }

def recalculate_steam_monthly_stats(player_id: int, month: str, db_path: str = DB_PATH):
    """Recalcula os dados agregados mensais para o jogador a partir das partidas no banco."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            COUNT(match_id) as matches,
            SUM(win) as wins,
            SUM(kills) as kills,
            SUM(deaths) as deaths,
            AVG(adr) as adr,
            AVG(hs_percent) as hs_percent,
            AVG(NULLIF(leetify_rating, 0.0)) as leetify_rating,
            AVG(NULLIF(reaction_time, 0.0)) as reaction_time,
            AVG(NULLIF(preaim, 0.0)) as preaim,
            AVG(NULLIF(spray_accuracy, 0.0)) as spray_accuracy,
            AVG(NULLIF(counter_strafe_pct, 0.0)) as counter_strafe_pct,
            AVG(NULLIF(trade_kill_pct, 0.0)) as trade_kill_pct,
            AVG(NULLIF(flash_duration_avg, 0.0)) as flash_duration_avg,
            AVG(NULLIF(utility_on_death_avg, 0.0)) as utility_on_death_avg
        FROM matches
        WHERE player_id = ? AND month = ? AND platform = 'STEAM'
    """, (player_id, month))
    row = cursor.fetchone()
    conn.close()

    if row and row[0] and row[0] > 0:
        matches_cnt = row[0]
        wins = row[1] or 0
        loss = matches_cnt - wins
        wr = round((wins / matches_cnt) * 100, 1)
        kills = row[2] or 0
        deaths = row[3] or 0
        kdr = round(kills / deaths, 2) if deaths > 0 else 0.0
        adr = round(row[4] or 0.0, 1)
        hs_pct = round(row[5] or 0.0, 1)

        save_monthly_stats({
            "player_id": player_id,
            "month": month,
            "platform": "STEAM",
            "matches": matches_cnt,
            "wins": wins,
            "loss": loss,
            "win_rate": wr,
            "kills": kills,
            "deaths": deaths,
            "kdr": kdr,
            "adr": adr,
            "hs_percent": hs_pct,
            "leetify_rating": round(row[6] or 0.0, 2),
            "reaction_time": round(row[7] or 0.0, 0),
            "preaim": round(row[8] or 0.0, 1),
            "spray_accuracy": round(row[9] or 0.0, 1),
            "counter_strafe_pct": round(row[10] or 0.0, 1),
            "trade_kill_pct": round(row[11] or 0.0, 1),
            "flash_duration_avg": round(row[12] or 0.0, 2),
            "utility_on_death_avg": round(row[13] or 0.0, 0)
        }, db_path)

def sync_steam_matches(db_path: str = DB_PATH, enrich_gc: bool = True, force_all: bool = False) -> int:
    """
    Sincroniza partidas via Leetify com telemetria avançada completa.
    - Sincroniza partidas Steam (Premier, MM, Wingman).
    - Se enrich_gc=True, enriquece partidas da Gamers Club existentes com os dados telemétricos da demo!
    """
    mode_text = "Completa (Backfill & Enriquecimento)" if force_all else "Incremental Rápida"
    print(f"🎯 Sincronizando dados via Leetify ({mode_text})...")
    total_saved = 0
    total_enriched_gc = 0

    for nick, info in SQUAD_PLAYERS.items():
        pid = info['player_id']
        sid = info['steam_id']

        known_ids = get_known_match_ids(pid, db_path=db_path) if not force_all else set()
        matches = fetch_player_steam_matches(sid)

        if not matches:
            print(f"  [-] {nick:10s} -> nenhuma partida encontrada no Leetify.")
            time.sleep(0.2)
            continue

        matches_to_save = []
        player_enriched = 0

        for raw_m in matches:
            if not isinstance(raw_m, dict):
                continue

            ds = raw_m.get('data_source')
            month = raw_m.get('finished_at', '')[:7]
            if not month:
                continue

            stats_list = raw_m.get('stats', [])
            player_stat = next((s for s in stats_list if s.get('steam64_id') == sid), stats_list[0] if stats_list else {})
            parsed_telemetry = parse_leetify_player_stat(player_stat)
            has_banned = 1 if raw_m.get('has_banned_player') else 0
            parsed_telemetry["has_banned_player"] = has_banned

            rounds_won = player_stat.get('rounds_won', 0)
            rounds_lost = player_stat.get('rounds_lost', 0)
            win = 1 if rounds_won > rounds_lost else 0
            map_name = raw_m.get('map_name', '')

            # 1. Tratamento para partidas da Gamers Club presentes no Leetify
            finished_at = raw_m.get('finished_at', '') or ''
            if ds == 'gamers_club':
                if enrich_gc:
                    # Encontra o ID da partida já salva da GC e enriquece APENAS os dados telemétricos
                    matched_id = find_matching_gc_match(pid, month, map_name, rounds_won, rounds_lost, db_path=db_path)
                    if matched_id:
                        gc_payload = {**parsed_telemetry, "played_at": finished_at}
                        if enrich_gc_match_telemetry(matched_id, pid, gc_payload, db_path=db_path):
                            player_enriched += 1
                continue

            # 2. Tratamento para partidas Steam (Matchmaking / Premier / Wingman)
            if ds in ('matchmaking', 'matchmaking_competitive', 'matchmaking_wingman'):
                m_id = f"steam_{raw_m.get('id')}"

                if not force_all and (m_id in known_ids or str(m_id) in known_ids):
                    if finished_at:
                        backfill_match_played_at(m_id, finished_at, db_path=db_path)
                    if (
                        parsed_telemetry.get("accuracy_enemy_spotted", 0.0) > 0.0
                        or parsed_telemetry.get("rounds_survived_pct", 0.0) > 0.0
                        or parsed_telemetry.get("shots_fired_leetify", 0) > 0
                        or has_banned > 0
                    ):
                        steam_payload = {**parsed_telemetry, "played_at": finished_at}
                        if enrich_gc_match_telemetry(m_id, pid, steam_payload, db_path=db_path):
                            player_enriched += 1
                    # Pula partida Steam já salva, mas continua para enriquecer partidas seguintes
                    continue

                if ds == 'matchmaking':
                    match_type = 'premier'
                elif ds == 'matchmaking_wingman':
                    match_type = 'wingman'
                else:
                    match_type = 'competitive'

                parsed_m = {
                    "match_id": m_id,
                    "player_id": pid,
                    "month": month,
                    "team_name_a": "Seu Time",
                    "score_a": rounds_won,
                    "team_name_b": "Adversário",
                    "score_b": rounds_lost,
                    "win": win,
                    "rating_player": 0,
                    "rating_diff": 0,
                    "map": map_name,
                    "match_type": match_type,
                    "platform": "STEAM",
                    "played_at": finished_at,
                    **parsed_telemetry
                }
                matches_to_save.append(parsed_m)

        if matches_to_save:
            save_matches(matches_to_save, db_path)
            affected_months = {m["month"] for m in matches_to_save if m.get("platform") == "STEAM"}
            for m_str in affected_months:
                recalculate_steam_monthly_stats(pid, m_str, db_path)

            steam_saved = len([m for m in matches_to_save if m.get("platform") == "STEAM"])
            total_saved += steam_saved
            total_enriched_gc += player_enriched
            print(f"  [+] {nick:10s} -> {steam_saved} partida(s) Steam + {player_enriched} GC enriquecida(s) com telemetria!")
        elif player_enriched > 0:
            total_enriched_gc += player_enriched
            print(f"  [~] {nick:10s} -> 0 novas Steam + {player_enriched} GC enriquecida(s) com telemetria/data!")
        else:
            print(f"  [-] {nick:10s} -> em dia (0 novas partidas).")

        time.sleep(0.2)

    try:
        profiles_updated = sync_leetify_profiles(db_path=db_path)
    except Exception as e:
        profiles_updated = 0
        print(f"Aviso ao sincronizar perfis Leetify: {e}")

    print(
        f"\n🎉 Concluído! {total_saved} partidas Steam processadas, {total_enriched_gc} partidas GC enriquecidas "
        f"e {profiles_updated} perfil(is) Leetify atualizados!"
    )
    return total_saved + total_enriched_gc

if __name__ == "__main__":
    force = "--all" in sys.argv or "-a" in sys.argv
    sync_steam_matches(enrich_gc=True, force_all=force)
