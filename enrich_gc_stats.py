import os
import sys
import time
import sqlite3
from typing import Optional

# Garante UTF-8 no Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from collector import load_config, GamersClubCollector
from database import DB_PATH, init_db

def enrich_gc_matches(
    limit: Optional[int] = None,
    verbose: bool = True,
    refresh_incomplete: bool = False,
) -> int:
    """
    Busca e enriquece partidas da Gamers Club com as estatísticas detalhadas
    (Entries, Trades, Clutch, Solo/Lurk, Perfil 7 Pilares, Arquétipos, Insights,
    Hitboxes reais, Utilitárias, Mira e Rating GC).
    Quando refresh_incomplete=True, também re-busca partidas antigas sem os campos novos.
    """
    from database import get_connection, init_db as _init_db

    _init_db(DB_PATH)
    conn = get_connection(DB_PATH)
    cursor = conn.cursor()

    if refresh_incomplete:
        query = """
        SELECT DISTINCT m.match_id, m.month
        FROM matches m
        WHERE m.platform = 'GC'
          AND (
              m.match_id NOT IN (SELECT DISTINCT match_id FROM gc_match_scoreboard)
              OR m.match_id NOT IN (SELECT DISTINCT match_id FROM gc_match_insights)
              OR m.match_id IN (
                  SELECT DISTINCT match_id FROM gc_match_insights
                  WHERE rounds_json IS NULL OR rounds_json = '' OR rounds_json = '[]'
              )
              OR m.match_id IN (
                  SELECT DISTINCT match_id FROM gc_match_scoreboard
                  WHERE (profile_opening = 0 AND hit_chest = 0 AND solo_isolated_t = 0)
                     OR avatar_url LIKE 'https://static.gamersclub.com.br/https://%'
              )
          )
        ORDER BY m.month DESC, CAST(m.match_id AS INTEGER) DESC
        """
    else:
        query = """
        SELECT DISTINCT m.match_id, m.month
        FROM matches m
        WHERE m.platform = 'GC'
          AND m.match_id NOT IN (SELECT DISTINCT match_id FROM gc_match_scoreboard)
        ORDER BY m.month DESC, CAST(m.match_id AS INTEGER) DESC
        """
    if limit is not None:
        query += " LIMIT ?"
        matches_to_enrich = cursor.execute(query, (int(limit),)).fetchall()
    else:
        matches_to_enrich = cursor.execute(query).fetchall()
    conn.close()

    if not matches_to_enrich:
        if verbose:
            print("✅ Todas as partidas recentes da Gamers Club já estão com as novas estatísticas em dia!")
        return 0

    if verbose:
        mode = "re-enriquecimento completo" if refresh_incomplete else "novas partidas"
        print(f"⚡ Verificando novas estatísticas da GC ({mode}) para {len(matches_to_enrich)} partidas...")

    cfg = load_config()
    collector = GamersClubCollector(cfg)

    enriched_count = 0
    consecutive_unavailable = 0

    for i, (mid, month) in enumerate(matches_to_enrich, 1):
        try:
            ok = collector.fetch_and_save_gc_match_stats(str(mid))
            if ok:
                enriched_count += 1
                consecutive_unavailable = 0
                if verbose:
                    print(f"  [{i}/{len(matches_to_enrich)}] Partida {mid} ({month}) -> 🎯 Enriquecida!")
            else:
                consecutive_unavailable += 1
                if verbose and consecutive_unavailable <= 5:
                    print(f"  [{i}/{len(matches_to_enrich)}] Partida {mid} ({month}) -> Estatísticas indisponíveis na GC")

            time.sleep(0.05)

            # Se encontrar 10 partidas consecutivas indisponíveis, são partidas anteriores à atualização da GC
            if consecutive_unavailable >= 10:
                if verbose:
                    print("ℹ️ Partidas restantes são anteriores ao lançamento dessa novidade na Gamers Club.")
                break
        except Exception as e:
            if verbose:
                print(f"  Erro na partida {mid}: {e}")

    if verbose:
        print(f"\n🎉 Concluído! {enriched_count} partidas enriquecidas com as novas estatísticas da GC.")
    return enriched_count


if __name__ == "__main__":
    args = sys.argv[1:]
    refresh = "--refresh-incomplete" in args
    num_args = [a for a in args if a.isdigit()]
    lim = int(num_args[0]) if num_args else None
    enrich_gc_matches(limit=lim, verbose=True, refresh_incomplete=refresh)
