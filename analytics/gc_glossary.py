"""Single-source-of-truth glossary for Gamers Club badges, archetypes, insights, and metrics."""

from typing import Any, Dict, List, Optional

ARCHETYPE_TIERS: Dict[str, Dict[str, str]] = {
    "mvp": {
        "label": "Ouro (MVP)",
        "desc": "Melhor jogador geral da partida pelo GC Rating.",
    },
    "prestige": {
        "label": "Prestígio",
        "desc": "Jogadas raras e decisivas (ACE, 4K, wallbang, clutch frio, mira a laser).",
    },
    "solid": {
        "label": "Tático / Sólido",
        "desc": "Destaque consistente em uma função da partida (entry, trade, utilitária, AWP, bomba).",
    },
    "fun": {
        "label": "Curiosidades",
        "desc": "Estatísticas divertidas extraídas da demo (agachar, silêncio, andar no mapa, galinhas, compras).",
    },
}

PLAYER_ARCHETYPES: Dict[str, Dict[str, str]] = {
    # Ouro / MVP
    "mvp": {
        "label": "👑 MVP",
        "tier": "mvp",
        "desc": "Melhor jogador da partida segundo o GC Rating.",
    },
    # Prestígio (jogadas raras e de alto impacto)
    "ace": {
        "label": "🔥 ACE",
        "tier": "prestige",
        "desc": "Eliminou os 5 adversários sozinho no mesmo round.",
    },
    "quad_kill": {
        "label": "💥 4K",
        "tier": "prestige",
        "desc": "Fez um round com 4 eliminações.",
    },
    "wallbanger": {
        "label": "🧱 Wallbanger",
        "tier": "prestige",
        "desc": "Conseguiu abate(s) atravessando parede ou superfície.",
    },
    "ice_cold": {
        "label": "🧊 Sangue Frio",
        "tier": "prestige",
        "desc": "Venceu clutches em situações de alta pressão.",
    },
    "laser_aim": {
        "label": "⚡ Mira a Laser",
        "tier": "prestige",
        "desc": "Taxa altíssima de dano/tiro preciso em combate (mira cirúrgica).",
    },
    # Tático / Sólido (destaques de função)
    "entry_king": {
        "label": "🚪 Rei do Entry",
        "tier": "solid",
        "desc": "Mais duelos de abertura (first kills) vencidos na partida.",
    },
    "grenade_master": {
        "label": "💣 Mestre da Granada",
        "tier": "solid",
        "desc": "Maior dano total causado com HE e molotov/incendiária.",
    },
    "weapon_denier": {
        "label": "🚫 Negador de Arma",
        "tier": "solid",
        "desc": "Impediu adversários de salvar armas ou roubou/eliminou portadores em save.",
    },
    "avenger": {
        "label": "🔄 Vingador",
        "tier": "solid",
        "desc": "Mais trade kills feitos (vingou a morte de aliados rapidamente).",
    },
    "eco_king": {
        "label": "💸 Rei do Eco",
        "tier": "solid",
        "desc": "Mais eliminações e impacto jogando de eco/pistola contra armados.",
    },
    "steamroller": {
        "label": "🚜 Trator",
        "tier": "solid",
        "desc": "Dano bruto gigantesco acumulado ao longo da partida.",
    },
    "pistol_king": {
        "label": "🔫 Rei do Pistol",
        "tier": "solid",
        "desc": "Melhor desempenho nos rounds de pistola.",
    },
    "flash_banger": {
        "label": "✨ Mestre da Flash",
        "tier": "solid",
        "desc": "Mais inimigos cegados / assistências diretas com flashbang.",
    },
    "x_ray": {
        "label": "👁️ Raio-X",
        "tier": "solid",
        "desc": "Abates precisos através de smoke ou sem visão direta.",
    },
    "headshot_machine": {
        "label": "🎯 Máquina de HS",
        "tier": "solid",
        "desc": "Maior porcentagem de kills por headshot na partida.",
    },
    "fearless": {
        "label": "⚔️ Destemido",
        "tier": "solid",
        "desc": "Buscou muitos duelos de abertura sem hesitar.",
    },
    "defuse_specialist": {
        "label": "🔧 Especialista em Defuse",
        "tier": "solid",
        "desc": "Mais bombas desarmadas na partida.",
    },
    "awp_specialist": {
        "label": "🔭 Sniper (AWP)",
        "tier": "solid",
        "desc": "Mais abates decisivos de AWP.",
    },
    "daredevil": {
        "label": "🧨 Ousado",
        "tier": "solid",
        "desc": "Arriscou jogadas agressivas e venceu duelos difíceis.",
    },
    "bomb_planter": {
        "label": "⏱️ Plantador",
        "tier": "solid",
        "desc": "Mais bombas plantadas pelo lado TR.",
    },
    "survivor": {
        "label": "💚 Sobrevivente",
        "tier": "solid",
        "desc": "Maior número de rounds sobrevividos na partida.",
    },
    "pyromaniac": {
        "label": "🔥 Piromaníaco",
        "tier": "solid",
        "desc": "Destaque em abates ou dano com molotov/incendiária.",
    },
    "butcher": {
        "label": "🔪 Açougueiro",
        "tier": "solid",
        "desc": "Fez abate de faca na partida.",
    },
    # Curiosidades / Divertidos (extraídos da demo)
    "croucher": {
        "label": "🦆 Agachadinho",
        "tier": "fun",
        "desc": "Passou muito tempo da partida andando/atirando agachado.",
    },
    "tourist": {
        "label": "🗺️ Turista",
        "tier": "fun",
        "desc": "Percorreu a maior distância pelo mapa durante a partida.",
    },
    "protected": {
        "label": "🛡️ Protegido",
        "tier": "fun",
        "desc": "Mais vezes foi vingado (tradeado) pelos aliados ao morrer.",
    },
    "chicken_slayer": {
        "label": "🐔 Caçador de Galinhas",
        "tier": "fun",
        "desc": "Eliminou o maior número de galinhas do mapa.",
    },
    "stealth_walker": {
        "label": "🥷 Ninja (Shift)",
        "tier": "fun",
        "desc": "Passou mais tempo andando em silêncio (Shift).",
    },
    "scope_lover": {
        "label": "🔍 Fã de Mira",
        "tier": "fun",
        "desc": "Mais tempo segurando mira fechada (AWP/Scout/AUG/SG).",
    },
    "investor": {
        "label": "💰 Investidor",
        "tier": "fun",
        "desc": "Maior economia/dinheiro movimentado ou investido na partida.",
    },
    "first_to_spot": {
        "label": "👀 Olho Vivo",
        "tier": "fun",
        "desc": "Mais vezes foi o primeiro do time a avistar inimigos.",
    },
    "weapon_loyalist": {
        "label": "🤝 Fiel à Arma",
        "tier": "fun",
        "desc": "Fez quase todos os abates usando sempre a mesma arma.",
    },
    "smoke_king": {
        "label": "💨 Rei da Smoke",
        "tier": "fun",
        "desc": "Lançou mais smokes ao longo da partida.",
    },
    "nervous_defuser": {
        "label": "😰 Defuse Nervoso",
        "tier": "fun",
        "desc": "Fez vários fake defuses / tentativas de defuse sob pressão.",
    },
    "indecisive": {
        "label": "🤷 Indeciso",
        "tier": "fun",
        "desc": "Trocou de arma/item várias vezes em sequência durante a partida.",
    },
    "chatterbox": {
        "label": "💬 Tagarela",
        "tier": "fun",
        "desc": "Interagiu/enviou mais mensagens ou pings na partida.",
    },
    # Chaves legadas (compatibilidade com versões anteriores)
    "clutch_king": {
        "label": "🏆 Rei do Clutch",
        "tier": "prestige",
        "desc": "Maior aproveitamento em situações 1vX.",
    },
    "support": {
        "label": "💣 Suporte / Util",
        "tier": "solid",
        "desc": "Forte contribuição com utilitárias e assistências.",
    },
    "sniper": {
        "label": "🎯 Sniper",
        "tier": "solid",
        "desc": "Destaque em abates de rifle de precisão.",
    },
    "lurker": {
        "label": "🥷 Lurker / Solo",
        "tier": "solid",
        "desc": "Atuação eficiente isolado do time.",
    },
    "trader": {
        "label": "🔄 Rei dos Trades",
        "tier": "solid",
        "desc": "Alta eficiência em vingar aliados.",
    },
    "wall": {
        "label": "🛡️ Muralha CT",
        "tier": "solid",
        "desc": "Defesa muito sólida no lado CT.",
    },
    "carry": {
        "label": "🔥 Carry",
        "tier": "mvp",
        "desc": "Puxou o time nas costas com alto impacto.",
    },
    "fragger": {
        "label": "💥 Star Fragger",
        "tier": "solid",
        "desc": "Alto volume de abates e dano.",
    },
    "flash_master": {
        "label": "✨ Mestre da Flash",
        "tier": "solid",
        "desc": "Alta efetividade com flashbangs.",
    },
}

MATCH_ARCHETYPES: Dict[str, Dict[str, str]] = {
    "solid_win": {
        "label": "Vitória Sólida",
        "desc": "Um time dominou a maior parte da partida e fechou com segurança.",
    },
    "stomp": {
        "label": "Atropelo",
        "desc": "Vitória elástica, com pouca reação do adversário.",
    },
    "seesaw": {
        "label": "Lá e Cá",
        "desc": "Partida cheia de trocas de liderança no placar.",
    },
    "late_scare": {
        "label": "Susto no Final",
        "desc": "Time que estava na frente quase deixou o adversário virar na reta final.",
    },
    "close_game": {
        "label": "Jogo Equilibrado",
        "desc": "Placar apertado com muitos rounds disputados até o fim.",
    },
    "overtime": {
        "label": "Prorrogação",
        "desc": "Partida empatada no tempo normal e decidida no OT.",
    },
    "comeback": {
        "label": "Virada Épica",
        "desc": "O time vencedor virou uma desvantagem grande de rounds.",
    },
    "clutch_fest": {
        "label": "Chuva de Clutches",
        "desc": "Partida marcada por vários rounds decididos em situações 1vX.",
    },
    "carried": {
        "label": "Partida Carregada",
        "desc": "Um jogador teve atuação muito acima da média e carregou a vitória.",
    },
    "double_pistol": {
        "label": "Rei dos Pistols",
        "desc": "O mesmo time venceu os dois rounds de pistola.",
    },
    "streak": {
        "label": "Sequência Demolidora",
        "desc": "Uma sequência longa e ininterrupta de rounds vencidos.",
    },
}

MATCH_INSIGHTS: Dict[str, Dict[str, str]] = {
    "biggest_rivalry": {
        "label": "⚔️ Maior Rivalidade",
        "desc": "Os dois jogadores adversários que mais se mataram na partida.",
    },
    "star_duel": {
        "label": "⭐ Duelo das Estrelas",
        "desc": "Confronto direto entre os jogadores de maior rating de cada time.",
    },
    "match_points_saved": {
        "label": "🛡️ Match Points Salvos",
        "desc": "Round em que o time evitou a derrota salvando match point(s).",
    },
    "opening_battle": {
        "label": "🚪 Batalha de Abertura",
        "desc": "Time que dominou as first kills e sua taxa de conversão em rounds.",
    },
    "cheapest_round": {
        "label": "💸 Eco Milagroso",
        "desc": "Round vencido com a maior desvantagem econômica de equipamento.",
    },
    "last_second_defuse": {
        "label": "⏱️ Defuse no Último Segundo",
        "desc": "Bomba desarmada faltando poucos segundos para explodir.",
    },
    "play_of_the_match": {
        "label": "🎬 Jogada da Partida",
        "desc": "A jogada individual de maior impacto (ex.: clutch 1v4).",
    },
    "turning_point": {
        "label": "📈 Ponto de Virada",
        "desc": "Round que mais inverteu a probabilidade de vitória da partida.",
    },
    "quick_multikill": {
        "label": "⚡ Multi-Kill Relâmpago",
        "desc": "Várias eliminações feitas em apenas alguns segundos.",
    },
    "decisive_round": {
        "label": "🎯 Round Decisivo",
        "desc": "Round com maior impacto individual no Round Swing.",
    },
    "quick_draw": {
        "label": "🤠 Gatilho Rápido",
        "desc": "First kill mais rápida de toda a partida.",
    },
    "match_clutch": {
        "label": "🏆 Clutch da Partida",
        "desc": "O clutch mais decisivo vencido na partida.",
    },
    "against_all_odds": {
        "label": "🎲 Contra Tudo",
        "desc": "Round vencido mesmo com probabilidade mínima de vitória.",
    },
    "impossible_round": {
        "label": "🪄 Round Impossível",
        "desc": "Virada em grande desvantagem numérica (ex.: 2v5).",
    },
    "collateral": {
        "label": "💥 Tiro Colateral",
        "desc": "Dois ou mais inimigos eliminados com um único disparo.",
    },
}

METRIC_GLOSSARY: List[Dict[str, str]] = [
    {"code": "GC RATING", "desc": "Nota geral centrada em 1.00 (~43,5% Swing + ~40,6% KPR/Multi-Kills + ~12,7% ADR + economia)."},
    {"code": "SWING", "desc": "Variação média da chance de vitória do time nos eventos do round em que você participou."},
    {"code": "DIFF", "desc": "Saldo de abates (Kills − Deaths)."},
    {"code": "ADR", "desc": "Dano médio causado por round (máx. 100 por oponente)."},
    {"code": "KDR", "desc": "Proporção de abates por morte (Kills / Deaths)."},
    {"code": "KAST", "desc": "% de rounds com Kill, Assistência, Sobrevivência ou morte Trocada (Trade)."},
    {"code": "RP", "desc": "Rating Points ganhos ou perdidos na Gamers Club ao final da partida."},
    {"code": "🔥", "desc": "Indica que o jogador está em sequência de vitórias (Win Streak) na GC."},
    {"code": "🚫 Cheater", "desc": "Partida sinalizada pelo Leetify como tendo jogador banido por trapaça."},
]


def format_player_archetype(key: Optional[str], tier: str = "", value: float = 0.0) -> Dict[str, str]:
    """Return friendly PT-BR label, tier, description, and tooltip for a GC player archetype."""
    raw = str(key or "").strip().lower()
    if not raw:
        return {"label": "", "tier": "", "desc": "", "tooltip": ""}
    info = PLAYER_ARCHETYPES.get(raw)
    if info:
        eff_tier = str(tier or info["tier"]).strip().lower()
        tier_label = ARCHETYPE_TIERS.get(eff_tier, {}).get("label", eff_tier.title())
        desc = info["desc"]
        return {
            "label": info["label"],
            "tier": eff_tier,
            "desc": desc,
            "tooltip": f"{info['label']} ({tier_label}) — {desc}",
        }
    fallback_label = raw.replace("_", " ").title()
    eff_tier = str(tier or "solid").strip().lower()
    tier_label = ARCHETYPE_TIERS.get(eff_tier, {}).get("label", eff_tier.title())
    desc = "Badge especial atribuído pela Gamers Club com base no desempenho na partida."
    return {
        "label": fallback_label,
        "tier": eff_tier,
        "desc": desc,
        "tooltip": f"{fallback_label} ({tier_label}) — {desc}",
    }


def get_glossary_payload() -> Dict[str, Any]:
    """Return the full JSON-serializable glossary for static Astro pages."""
    return {
        "tiers": ARCHETYPE_TIERS,
        "playerArchetypes": PLAYER_ARCHETYPES,
        "matchArchetypes": MATCH_ARCHETYPES,
        "insights": MATCH_INSIGHTS,
        "metrics": METRIC_GLOSSARY,
    }
