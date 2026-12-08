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
    HYBRID = "hybrid"  # Colonie + Jardins possibles
    BM = "bm"


def select_plan(mem: GameMemory, game: Game) -> Plan:
    """
    Plan selon rentabilité attendue, pas un override Jardins systématique.

    Preuve audit : Gardens+Magpie forçait GARDENS et coupait la course Colonie.
    """
    has_magpie = CardName.MAGPIE in game.stock.quantities
    has_port = CardName.PORT in game.stock.quantities
    has_workshop = CardName.WORKSHOP in game.stock.quantities
    has_wood = CardName.WOODCUTTER in game.stock.quantities
    gardens_support = has_magpie or has_port or has_workshop or has_wood

    if mem.has_colony and mem.gardens_board and gardens_support:
        return Plan.HYBRID
    if mem.gardens_board and gardens_support and not mem.has_colony:
        return Plan.GARDENS
    if mem.has_colony:
        return Plan.COLONY
    if mem.gardens_board:
        return Plan.GARDENS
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


def scores_are_informative(our: int | None, others: list[int]) -> bool:
    """
    Les scores API restent souvent à 0 pendant la partie.
    lead=0 + conf haute déclenchait FINISH dès 4 Or (bug a33eb93).
    """
    if our is None:
        return False
    vals = [our, *others]
    # Au moins un score non nul, ou écart réel entre joueurs
    if any(v != 0 for v in vals):
        return True
    if others and (max(others) != min(others) or our != others[0]):
        return True
    return False


def lead_estimate(mem: GameMemory, game: Game) -> tuple[int, float]:
    """Écart estimé (nous - meilleur adverse), confiance 0..1."""
    our_vis, others = visible_scores(game)
    our_est = estimate_our_vp(mem)

    if not scores_are_informative(our_vis, others):
        # Pas de classement fiable : on ne se croit ni devant ni derrière.
        return 0, 0.15

    our = max(our_vis if our_vis is not None else 0, our_est)
    conf = 0.65 if others else 0.35
    best_other = max(others) if others else our_est
    return our - best_other, conf


def piles_critical(mem: GameMemory, game: Game) -> bool:
    del game
    init_p = mem.initial_provinces or 40
    init_c = mem.initial_colonies or 40
    if mem.has_colony and mem.colonies_left <= max(3, int(init_c * 0.12)):
        return True
    if mem.provinces_left <= max(3, int(init_p * 0.12)):
        return True
    return False


def decide_phase(mem: GameMemory, game: Game, plan: Plan) -> Phase:
    """Timing : DEVELOP long ; FINISH seulement avec preuves (piles / lead fiable)."""
    goldish = eco_power(mem)
    lead, conf = lead_estimate(mem, game)
    init_p = mem.initial_provinces or 40
    init_c = mem.initial_colonies or (40 if mem.has_colony else 1)
    prov_frac = mem.provinces_left / init_p if init_p else 1.0
    col_frac = mem.colonies_left / init_c if mem.has_colony and init_c else 1.0
    critical = piles_critical(mem, game)

    # Devant FIABLE + piles critiques → finir
    if conf >= 0.55 and lead >= cfg.LEAD_FINISH and critical:
        return Phase.FINISH
    if conf >= 0.6 and lead >= cfg.LEAD_FINISH + 15 and goldish >= cfg.GOLD_MIN_FOR_GREEN:
        return Phase.FINISH

    # Derrière fiable
    if conf >= 0.5 and lead <= cfg.LEAD_STALL:
        if critical and goldish < cfg.GOLD_MIN_FOR_GREEN:
            return Phase.STALL
        if critical:
            return Phase.FINISH
        return Phase.DEVELOP if goldish < cfg.GOLD_MIN_FOR_GREEN + 2 else Phase.CONVERT

    if plan in (Plan.COLONY, Plan.HYBRID):
        # Cadence tops : DEVELOP jusqu'à densifier l'Or, CONVERT quand $11 devient fréquent.
        force_green = col_frac <= 0.18  # pile Colonie vraiment basse (~18%)
        eco_ready = goldish >= cfg.GOLD_MIN_FOR_GREEN  # typ. 5 Or
        eco_dense = goldish >= cfg.GOLD_TARGET_COLONY  # typ. 6 Or
        if not eco_ready and not force_green and not critical:
            return Phase.DEVELOP
        if critical:
            return Phase.FINISH if (eco_ready or lead >= 0 and conf >= 0.5) else Phase.CONVERT
        if force_green and eco_ready:
            return Phase.FINISH if eco_dense else Phase.CONVERT
        if eco_dense:
            return Phase.CONVERT
        if eco_ready:
            # Or OK mais pas encore dense : rester DEVELOP sauf lead fiable
            if conf >= 0.55 and lead >= cfg.LEAD_FINISH:
                return Phase.CONVERT
            return Phase.DEVELOP
        return Phase.DEVELOP

    if plan == Plan.GARDENS:
        g = bought(mem, CardName.GARDENS)
        deck = approx_deck_size(mem)
        if goldish < 3 and g < 4:
            return Phase.DEVELOP
        if g >= 5 and deck >= 45:
            return Phase.CONVERT if prov_frac > 0.22 else Phase.FINISH
        if goldish >= 3 and g >= 2:
            return Phase.CONVERT
        return Phase.DEVELOP

    # BM
    if goldish < cfg.GOLD_MIN_BM_GREEN and prov_frac > cfg.FRAC_PROVINCE_FORCE_GREEN:
        return Phase.DEVELOP
    if critical or prov_frac <= cfg.FRAC_PROVINCE_FORCE_GREEN * 0.7:
        return Phase.FINISH if goldish >= cfg.GOLD_MIN_BM_GREEN else Phase.CONVERT
    if goldish >= cfg.GOLD_MIN_BM_GREEN + 1:
        return Phase.CONVERT
    return Phase.DEVELOP


def allow_province(mem: GameMemory, game: Game, plan: Plan, phase: Phase) -> bool:
    del plan
    if phase == Phase.FINISH:
        return True
    if phase == Phase.CONVERT:
        # CONVERT : Province OK si éco solide OU piles basses
        return eco_power(mem) >= cfg.GOLD_MIN_FOR_GREEN or piles_critical(mem, game)
    if phase == Phase.STALL:
        return eco_power(mem) >= cfg.GOLD_MIN_FOR_GREEN + 2
    return piles_critical(mem, game)


def allow_duchy(mem: GameMemory, phase: Phase) -> bool:
    if phase == Phase.FINISH:
        return True
    if phase == Phase.CONVERT:
        return mem.provinces_left <= max(4, int((mem.initial_provinces or 40) * 0.28))
    return mem.provinces_left <= max(3, int((mem.initial_provinces or 40) * 0.18))


def allow_estate(mem: GameMemory, plan: Plan, phase: Phase) -> bool:
    gardens_ok = plan in (Plan.GARDENS, Plan.HYBRID) and bought(mem, CardName.GARDENS) >= 5
    if gardens_ok and phase in (Phase.CONVERT, Phase.FINISH):
        return approx_deck_size(mem) >= 40
    if phase == Phase.FINISH:
        return mem.provinces_left <= max(2, int((mem.initial_provinces or 40) * 0.10))
    return False


def gardens_expected_vp(mem: GameMemory, extra_cards: int = 0) -> int:
    """Valeur Jardins = n_gardens × floor(deck/10)."""
    deck = approx_deck_size(mem) + extra_cards
    return bought(mem, CardName.GARDENS) * (deck // 10)
