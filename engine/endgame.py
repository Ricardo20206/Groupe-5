"""Décisions de phase et de fin de partie (green / finish / stall)."""

from __future__ import annotations

from enum import Enum

from dopynion.data_model import CardName, Game

from engine import config as cfg
from engine.state import GameMemory, approx_deck_size, bought, find_our_player, stock_qty


class Phase(str, Enum):
    DEVELOP = "develop"  # économie / moteur, pas de VP mort
    CONVERT = "convert"  # points stratégiques (Colony/Gardens/Province)
    FINISH = "finish"  # verrouiller / accélérer la fin
    STALL = "stall"  # derrière : éviter de finir mal


class Plan(str, Enum):
    COLONY = "colony"
    GARDENS = "gardens"
    BM = "bm"  # big money / provinces


def select_plan(mem: GameMemory, game: Game) -> Plan:
    """Choisit un plan cohérent selon le royaume (pas de Jardins forcés)."""
    has_magpie = CardName.MAGPIE in game.stock.quantities
    has_port = CardName.PORT in game.stock.quantities
    has_workshop = CardName.WORKSHOP in game.stock.quantities
    has_wood = CardName.WOODCUTTER in game.stock.quantities
    gardens_support = has_magpie or has_port or has_workshop or has_wood
    if mem.gardens_board and gardens_support:
        return Plan.GARDENS
    if mem.has_colony:
        return Plan.COLONY
    return Plan.BM


def eco_power(mem: GameMemory) -> int:
    return (
        bought(mem, CardName.GOLD)
        + bought(mem, CardName.PLATINUM) * 2
        + max(0, bought(mem, CardName.SILVER) - 2) // 2
    )


def estimate_our_vp(mem: GameMemory) -> int:
    deck = approx_deck_size(mem)
    gardens = bought(mem, CardName.GARDENS)
    return (
        bought(mem, CardName.COLONY) * 10
        + bought(mem, CardName.PROVINCE) * 6
        + bought(mem, CardName.DUCHY) * 3
        + bought(mem, CardName.ESTATE)
        + gardens * (deck // 10)
        + bought(mem, CardName.DISTANTSHORE) * 2
    )


def visible_scores(game: Game) -> tuple[int | None, list[int]]:
    """Retourne (notre score visible, scores adverses). Incertain si absents."""
    us = find_our_player(game)
    our: int | None = None
    others: list[int] = []
    for p in game.players:
        raw = getattr(p, "score", None)
        if isinstance(raw, (int, float)):
            val = int(raw)
        elif isinstance(raw, dict) and "score" in raw:
            val = int(raw["score"])
        else:
            continue
        if us is not None and p is us:
            our = val
        else:
            others.append(val)
    return our, others


def lead_estimate(mem: GameMemory, game: Game) -> tuple[int, float]:
    """
    Écart estimé (nous - meilleur adverse).
    Retourne (écart, confiance 0..1).
    """
    our_vis, others = visible_scores(game)
    our_est = estimate_our_vp(mem)
    if our_vis is not None:
        our = max(our_vis, our_est)
        conf = 0.7 if others else 0.4
    else:
        our = our_est
        conf = 0.35
    best_other = max(others) if others else our_est + 20
    return our - best_other, conf


def piles_critical(mem: GameMemory, game: Game) -> bool:
    init_p = mem.initial_provinces or 40
    init_c = mem.initial_colonies or 40
    if mem.has_colony and mem.colonies_left <= max(3, int(init_c * 0.12)):
        return True
    if mem.provinces_left <= max(3, int(init_p * 0.12)):
        return True
    # 3 piles vides approx : trop coûteux à estimer ; ignore
    return False


def decide_phase(mem: GameMemory, game: Game, plan: Plan) -> Phase:
    """Cœur du timing : develop longtemps, green seulement si rentable."""
    goldish = eco_power(mem)
    lead, conf = lead_estimate(mem, game)
    init_p = mem.initial_provinces or 40
    init_c = mem.initial_colonies or (40 if mem.has_colony else 1)
    prov_frac = mem.provinces_left / init_p if init_p else 1.0
    col_frac = mem.colonies_left / init_c if mem.has_colony and init_c else 1.0

    # Devant avec confiance → finir
    if conf >= 0.5 and lead >= cfg.LEAD_FINISH and piles_critical(mem, game):
        return Phase.FINISH
    if conf >= 0.55 and lead >= cfg.LEAD_FINISH + 10:
        return Phase.FINISH

    # Derrière : ne pas suicide-finish
    if conf >= 0.45 and lead <= cfg.LEAD_STALL:
        if piles_critical(mem, game) and goldish < cfg.GOLD_MIN_FOR_GREEN:
            return Phase.STALL
        if piles_critical(mem, game):
            return Phase.FINISH  # tenter le comeback VP
        return Phase.DEVELOP if goldish < cfg.GOLD_MIN_FOR_GREEN + 1 else Phase.CONVERT

    if plan == Plan.COLONY:
        # Tops : green ~t50–60 ; on gate sur l'éco + piles, pas sur un n° de tour.
        if goldish < cfg.GOLD_MIN_FOR_GREEN and col_frac > cfg.FRAC_COLONY_FORCE_GREEN:
            return Phase.DEVELOP
        if col_frac <= cfg.FRAC_COLONY_FORCE_GREEN or goldish >= cfg.GOLD_MIN_FOR_GREEN + 1:
            if col_frac <= 0.25 or lead >= 0:
                return Phase.FINISH if goldish >= cfg.GOLD_MIN_FOR_GREEN else Phase.CONVERT
            return Phase.CONVERT
        return Phase.DEVELOP

    if plan == Plan.GARDENS:
        g = bought(mem, CardName.GARDENS)
        deck = approx_deck_size(mem)
        if goldish < 2 and g < 3:
            return Phase.DEVELOP
        if g >= 4 and deck >= 40:
            return Phase.CONVERT if prov_frac > 0.25 else Phase.FINISH
        if goldish >= 2:
            return Phase.CONVERT
        return Phase.DEVELOP

    # BM / Provinces
    if goldish < cfg.GOLD_MIN_BM_GREEN and prov_frac > cfg.FRAC_PROVINCE_FORCE_GREEN:
        return Phase.DEVELOP
    if prov_frac <= cfg.FRAC_PROVINCE_FORCE_GREEN or goldish >= cfg.GOLD_MIN_BM_GREEN:
        return Phase.CONVERT if prov_frac > 0.2 else Phase.FINISH
    return Phase.DEVELOP


def allow_province(mem: GameMemory, game: Game, plan: Plan, phase: Phase) -> bool:
    if phase in (Phase.CONVERT, Phase.FINISH):
        return True
    if phase == Phase.STALL:
        # Derrière : Province seulement si ça peut combler un gros trou et éco OK
        return eco_power(mem) >= cfg.GOLD_MIN_FOR_GREEN + 1
    # DEVELOP : jamais de Province sauf pile critique
    return piles_critical(mem, game)


def allow_duchy(mem: GameMemory, phase: Phase) -> bool:
    return phase in (Phase.CONVERT, Phase.FINISH) or mem.provinces_left <= max(
        3, int((mem.initial_provinces or 40) * 0.22)
    )


def allow_estate(mem: GameMemory, plan: Plan, phase: Phase) -> bool:
    if plan == Plan.GARDENS and bought(mem, CardName.GARDENS) >= 4:
        return phase != Phase.DEVELOP or approx_deck_size(mem) >= 35
    if phase == Phase.FINISH:
        return mem.provinces_left <= max(2, int((mem.initial_provinces or 40) * 0.12))
    return False
