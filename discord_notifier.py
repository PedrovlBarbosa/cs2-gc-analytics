"""Rich Discord webhook notifier for CS2 Discordial."""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

DEFAULT_SITE_URL = "https://cs2-discordial.pages.dev"
BRT_TZ = timezone(timedelta(hours=-3))
COLOR_GREEN = 0x10B981
COLOR_ORANGE = 0xF97316
COLOR_RED = 0xEF4444
MAX_FIELDS = 25
MAX_FIELD_VALUE = 1024
MAX_TOTAL_EMBED_CHARS = 5800
TRIGGER_LABELS = {
    "local_bat": "Sync Local (.bat)",
    "schedule": "Automático (6h)",
    "workflow_dispatch": "Execução Manual",
    "manual": "Execução Manual",
    "auto": "Automático",
}


def _fmt_int(value: Any) -> str:
    try:
        return f"{int(value or 0):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "0"


def _fmt_float(value: Any, digits: int = 1) -> str:
    try:
        return f"{float(value or 0.0):.{digits}f}"
    except (TypeError, ValueError):
        return f"{0.0:.{digits}f}"


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)] + "…"


def format_map_name(raw_map: str) -> str:
    """Convert raw CS2 map identifier (e.g. 'de_dust2') into a readable title."""
    cleaned = str(raw_map or "").strip()
    if not cleaned:
        return "Desconhecido"
    if cleaned.startswith(("de_", "cs_")):
        cleaned = cleaned[3:]
    parts = [p for p in cleaned.split("_") if p]
    if not parts:
        return "Desconhecido"
    return " ".join(p.capitalize() for p in parts)


def format_squad_score(score_a: Any, score_b: Any, win: Any) -> str:
    """Format score with the squad's rounds always shown first."""
    try:
        sa = int(score_a or 0)
        sb = int(score_b or 0)
    except (TypeError, ValueError):
        return "0–0"
    if sa == sb:
        return f"{sa}–{sb}"
    is_win = int(win or 0) == 1
    squad_score, opp_score = (max(sa, sb), min(sa, sb)) if is_win else (min(sa, sb), max(sa, sb))
    return f"{squad_score}–{opp_score}"


def format_played_at_brt(played_at: Optional[str], fallback_month: str = "") -> str:
    """Format an ISO-8601 UTC timestamp in BRT (UTC-3) as 'DD/MM HH:MM'."""
    text = str(played_at or "").strip()
    if text:
        try:
            iso = text[:-1] + "+00:00" if text.endswith("Z") else text
            dt = datetime.fromisoformat(iso)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(BRT_TZ).strftime("%d/%m %H:%M")
        except ValueError:
            pass
    return str(fallback_month or "-")


def format_form_strip(results: List[str]) -> str:
    """Render W/L list as Discord emoji dots."""
    if not results:
        return "-"
    return "".join("🟢" if str(r).upper() == "W" else "🔴" for r in results)


def pick_embed_color(recent_form: Dict[str, Any]) -> int:
    """Choose embed accent color based on recent win rate and active streak."""
    streak_type = recent_form.get("streak_type")
    streak_count = int(recent_form.get("streak_count") or 0)
    win_rate = float(recent_form.get("win_rate") or 0.0)
    has_games = bool(recent_form.get("results") or streak_type)

    if (streak_type == "W" and streak_count >= 3) or win_rate >= 60.0:
        return COLOR_GREEN
    if (streak_type == "L" and streak_count >= 3) or (has_games and win_rate < 40.0):
        return COLOR_RED
    return COLOR_ORANGE


def _select_current_month(squad_data: Dict[str, Any]) -> Optional[str]:
    months = (squad_data.get("monthsByPlatform") or {}).get("TODOS") or []
    return str(months[0]) if months else None


def _format_recent_matches_block(matches: List[Dict[str, Any]], limit: int = 5) -> str:
    if not matches:
        return "Sem partidas registradas."
    lines: List[str] = []
    for match in matches[:limit]:
        win = int(match.get("win") or 0)
        icon = "🟢" if win == 1 else "🔴"
        map_label = format_map_name(str(match.get("map") or ""))
        score = format_squad_score(match.get("score_a"), match.get("score_b"), win)
        plat = "Steam" if str(match.get("platform") or "").upper() == "STEAM" else "GC"
        when = format_played_at_brt(match.get("played_at"), str(match.get("month") or ""))
        squad_list = match.get("squad") or []
        top_players = ", ".join(
            f"{p.get('nick')} ({_fmt_float(p.get('adr'), 0)} ADR)"
            for p in squad_list[:2]
            if p.get("nick")
        )
        line = f"{icon} **{map_label}** `{score}` • {plat} • `{when}`"
        if top_players:
            line += f"\n\u2003↳ {top_players}"
        lines.append(line)
    return "\n".join(lines)


def _format_highlights_block(
    month_slice: Optional[Dict[str, Any]],
    gc_month_rows: Optional[List[Dict[str, Any]]] = None,
    limit: int = 3,
) -> str:
    players = (month_slice or {}).get("players") or []
    squad_by_nick = {str(p.get("nick") or ""): p for p in players if p.get("nick")}
    medals = ["🥇", "🥈", "🥉"]

    gc_valid = [r for r in (gc_month_rows or []) if float(r.get("avg_gc_rating") or 0.0) > 0.0]
    if gc_valid:
        eligible = [r for r in gc_valid if int(r.get("analyzed_matches") or 0) >= 3]
        pool = eligible if eligible else gc_valid
        ranked_gc = sorted(
            pool,
            key=lambda r: (
                float(r.get("avg_gc_rating") or 0.0),
                float((squad_by_nick.get(str(r.get("nick") or "")) or {}).get("adr") or 0.0),
                float((squad_by_nick.get(str(r.get("nick") or "")) or {}).get("kdr") or 0.0),
            ),
            reverse=True,
        )[:limit]
        lines = []
        for idx, r in enumerate(ranked_gc):
            medal = medals[idx] if idx < len(medals) else "•"
            nick = str(r.get("nick") or "-")
            gc_rating = float(r.get("avg_gc_rating") or 0.0)
            p = squad_by_nick.get(nick)
            if p:
                lines.append(
                    f"{medal} **{nick}** — "
                    f"**{_fmt_float(gc_rating, 2)}** GC Rating • "
                    f"{_fmt_float(p.get('adr'))} ADR • "
                    f"{_fmt_float(p.get('kdr'), 2)} K/D • "
                    f"{_fmt_float(p.get('win_rate'))}% WR ({_fmt_int(p.get('matches'))}j)"
                )
            else:
                lines.append(
                    f"{medal} **{nick}** — "
                    f"**{_fmt_float(gc_rating, 2)}** GC Rating ({_fmt_int(r.get('analyzed_matches'))}j)"
                )
        return "\n".join(lines)

    if not players:
        return ""
    eligible = [p for p in players if int(p.get("matches") or 0) >= 3]
    pool = eligible if eligible else players
    ranked = sorted(
        pool,
        key=lambda p: (float(p.get("adr") or 0.0), float(p.get("kdr") or 0.0)),
        reverse=True,
    )[:limit]
    lines = []
    for idx, p in enumerate(ranked):
        medal = medals[idx] if idx < len(medals) else "•"
        lines.append(
            f"{medal} **{p.get('nick', '-')}** — "
            f"**{_fmt_float(p.get('adr'))}** ADR • "
            f"{_fmt_float(p.get('kdr'), 2)} K/D • "
            f"{_fmt_float(p.get('win_rate'))}% WR ({_fmt_int(p.get('matches'))}j)"
        )
    return "\n".join(lines)


def _pick_best_map(maps_data: Optional[Dict[str, Any]], current_month: Optional[str]) -> Optional[Dict[str, Any]]:
    if not maps_data:
        return None
    slices = maps_data.get("slices") or {}
    key = f"TODOS::{current_month}" if current_month and f"TODOS::{current_month}" in slices else "TODOS::ALL"
    map_rows = slices.get(key) or []
    if not map_rows:
        return None
    for min_games in (3, 2):
        candidates = [m for m in map_rows if int(m.get("matches") or 0) >= min_games]
        if candidates:
            return max(
                candidates,
                key=lambda m: (float(m.get("win_rate") or 0.0), int(m.get("matches") or 0)),
            )
    return None


def _platform_summary_line(totals: Dict[str, Any]) -> str:
    if not totals or int(totals.get("unique_matches") or 0) == 0:
        return "Sem dados"
    return (
        f"**{_fmt_int(totals.get('unique_matches'))}** jogos • "
        f"{_fmt_float(totals.get('unique_win_rate'))}% WR\n"
        f"{_fmt_float(totals.get('adr'))} ADR • {_fmt_float(totals.get('kdr'), 2)} K/D"
    )


def _enforce_embed_limits(embed: Dict[str, Any]) -> Dict[str, Any]:
    fields = [
        {
            "name": _truncate(str(f.get("name") or "-"), 256),
            "value": _truncate(str(f.get("value") or "-"), MAX_FIELD_VALUE),
            "inline": bool(f.get("inline", False)),
        }
        for f in (embed.get("fields") or [])[:MAX_FIELDS]
    ]
    bounded = {**embed, "fields": fields}

    def _total_chars(item: Dict[str, Any]) -> int:
        return (
            len(str(item.get("title") or ""))
            + len(str(item.get("description") or ""))
            + len(str((item.get("footer") or {}).get("text") or ""))
            + sum(len(f["name"]) + len(f["value"]) for f in item["fields"])
        )

    while _total_chars(bounded) > MAX_TOTAL_EMBED_CHARS and bounded["fields"]:
        bounded["fields"].pop()
    return bounded


def build_discord_payload(
    squad_data: Dict[str, Any],
    matches_data: Dict[str, Any],
    maps_data: Optional[Dict[str, Any]] = None,
    new_matches: int = 0,
    trigger_source: str = "auto",
    site_url: str = DEFAULT_SITE_URL,
    gc_advanced_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build a rich, size-safe Discord webhook payload from exported site JSON."""
    base_url = site_url.rstrip("/")
    slices = squad_data.get("slices") or {}
    all_slice = slices.get("TODOS::ALL") or {}
    all_totals = all_slice.get("totals") or {}
    recent_form = all_slice.get("recentForm") or {}

    current_month = _select_current_month(squad_data)
    month_slice = slices.get(f"TODOS::{current_month}") if current_month else None
    month_totals = (month_slice or {}).get("totals") or {}
    gc_totals = (slices.get(f"GC::{current_month}") if current_month else None) or slices.get("GC::ALL") or {}
    gc_totals = gc_totals.get("totals") or {}
    steam_totals = (slices.get(f"STEAM::{current_month}") if current_month else None) or slices.get("STEAM::ALL") or {}
    steam_totals = steam_totals.get("totals") or {}

    source_label = TRIGGER_LABELS.get(str(trigger_source or "auto"), str(trigger_source))
    new_cnt = max(0, int(new_matches or 0))
    if new_cnt == 1:
        status_line = "**+1 nova partida** adicionada ao painel!"
    elif new_cnt > 1:
        status_line = f"**+{_fmt_int(new_cnt)} novas partidas** adicionadas ao painel!"
    else:
        status_line = "Painel atualizado com os dados mais recentes da Gamers Club e Leetify."

    links_line = (
        f"[Visão Geral]({base_url}) • "
        f"[Partidas]({base_url}/partidas) • "
        f"[Mapas]({base_url}/mapas) • "
        f"[Perfis]({base_url}/perfil)"
    )
    description = f"{status_line}\nOrigem: `{source_label}` • {links_line}"

    fields: List[Dict[str, Any]] = []

    if current_month and month_totals:
        m_wr = float(month_totals.get("unique_win_rate") or 0.0)
        all_wr = float(all_totals.get("unique_win_rate") or 0.0)
        wr_delta = m_wr - all_wr
        delta_sign = "+" if wr_delta >= 0 else ""
        fields.extend([
            {
                "name": f"📅 Partidas ({current_month})",
                "value": (
                    f"**{_fmt_int(month_totals.get('unique_matches'))}** jogos\n"
                    f"{_fmt_int(month_totals.get('unique_wins'))}V – {_fmt_int(month_totals.get('unique_loss'))}D"
                ),
                "inline": True,
            },
            {
                "name": f"🏆 Win Rate ({current_month})",
                "value": f"**{_fmt_float(m_wr)}%**\n{delta_sign}{_fmt_float(wr_delta)}pp vs geral",
                "inline": True,
            },
            {
                "name": f"🔥 ADR / K/D ({current_month})",
                "value": f"**{_fmt_float(month_totals.get('adr'))}** ADR\n{_fmt_float(month_totals.get('kdr'), 2)} K/D",
                "inline": True,
            },
        ])

    scope_label = current_month or "Geral"
    fields.extend([
        {
            "name": "📊 Total Histórico",
            "value": _platform_summary_line(all_totals),
            "inline": True,
        },
        {
            "name": f"🎮 GC ({scope_label})",
            "value": _platform_summary_line(gc_totals),
            "inline": True,
        },
        {
            "name": f"💨 Steam ({scope_label})",
            "value": _platform_summary_line(steam_totals),
            "inline": True,
        },
    ])

    form_results = recent_form.get("results") or []
    form_strip = format_form_strip(form_results)
    streak_label = recent_form.get("streak_label") or "-"
    fields.append({
        "name": f"📈 Forma Recente (Últimos {len(form_results) or 10} Jogos)",
        "value": (
            f"{form_strip}\n"
            f"**{_fmt_int(recent_form.get('wins'))}V – {_fmt_int(recent_form.get('losses'))}D** "
            f"({_fmt_float(recent_form.get('win_rate'))}%) • Sequência: **{streak_label}**"
        ),
        "inline": False,
    })

    recent_matches = ((matches_data or {}).get("matchesByPlatform") or {}).get("TODOS") or []
    fields.append({
        "name": "🕹️ Últimas 5 Partidas",
        "value": _format_recent_matches_block(recent_matches, limit=5),
        "inline": False,
    })

    gc_slices = (gc_advanced_data or {}).get("slices") or {}
    gc_month_rows = (
        gc_slices.get(current_month)
        if (current_month and current_month in gc_slices)
        else gc_slices.get("ALL")
    )
    highlights = _format_highlights_block(month_slice or all_slice, gc_month_rows=gc_month_rows, limit=3)
    if highlights:
        fields.append({
            "name": f"⭐ Destaques do Mês ({current_month or 'Geral'})",
            "value": highlights,
            "inline": False,
        })

    best_map = _pick_best_map(maps_data, current_month)
    if best_map:
        fields.append({
            "name": f"🗺️ Melhor Mapa ({current_month or 'Geral'})",
            "value": (
                f"**{format_map_name(str(best_map.get('map') or ''))}** (Tier {best_map.get('tier', '-')}) — "
                f"**{_fmt_float(best_map.get('win_rate'))}% WR** "
                f"({_fmt_int(best_map.get('wins'))}V–{_fmt_int(best_map.get('losses'))}D em {_fmt_int(best_map.get('matches'))}j)"
            ),
            "inline": False,
        })

    generated_at = str(squad_data.get("generatedAt") or datetime.now(timezone.utc).isoformat())
    embed = _enforce_embed_limits({
        "title": "🎯 CS2 Discordial — Estatísticas Atualizadas",
        "url": base_url,
        "color": pick_embed_color(recent_form),
        "description": description,
        "fields": fields,
        "footer": {"text": f"CS2 Discordial • {base_url.replace('https://', '').replace('http://', '')}"},
        "timestamp": generated_at,
    })
    return {"embeds": [embed]}


def load_site_data(
    data_dir: str = "web/src/data",
) -> Tuple[Dict[str, Any], Dict[str, Any], Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Load exported site JSON slices required by the Discord notifier."""
    base = Path(data_dir)
    squad_data = json.loads((base / "squad-poc.json").read_text(encoding="utf-8"))
    matches_path = base / "matches.json"
    matches_data = json.loads(matches_path.read_text(encoding="utf-8")) if matches_path.exists() else {}
    maps_path = base / "maps.json"
    maps_data = json.loads(maps_path.read_text(encoding="utf-8")) if maps_path.exists() else None
    gc_adv_path = base / "gc-advanced.json"
    gc_advanced_data = json.loads(gc_adv_path.read_text(encoding="utf-8")) if gc_adv_path.exists() else None
    return squad_data, matches_data, maps_data, gc_advanced_data


def send_discord_notification(webhook_url: str, payload: Dict[str, Any], timeout: int = 15) -> int:
    """POST payload to a Discord webhook URL and return HTTP status code."""
    response = requests.post(webhook_url, json=payload, timeout=timeout)
    response.raise_for_status()
    return response.status_code


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Envia resumo atualizado do CS2 Discordial para o Discord.")
    parser.add_argument("--data-dir", default="web/src/data", help="Diretório com os JSONs exportados.")
    parser.add_argument("--new-matches", type=int, default=0, help="Quantidade de novas partidas únicas.")
    parser.add_argument("--trigger-source", default="auto", help="Origem da atualização.")
    parser.add_argument("--site-url", default=DEFAULT_SITE_URL, help="URL pública do painel.")
    parser.add_argument("--dry-run", action="store_true", help="Imprime o payload JSON sem enviar ao Discord.")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    args = parse_args(argv)
    squad_data, matches_data, maps_data, gc_advanced_data = load_site_data(args.data_dir)
    payload = build_discord_payload(
        squad_data,
        matches_data,
        maps_data=maps_data,
        new_matches=args.new_matches,
        trigger_source=args.trigger_source,
        site_url=args.site_url,
        gc_advanced_data=gc_advanced_data,
    )

    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook_url:
        print("Secret DISCORD_WEBHOOK_URL não configurado. Pulando notificação.")
        return 0

    status = send_discord_notification(webhook_url, payload)
    print(f"Discord notificado: {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
