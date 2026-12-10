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


def gardens_engine_strength(game: Game) -> int:
    """
    Force du moteur d'acquisition / multi-achats pour Jardins.

    Preuve audit tops (≥400–600 VP) :
    - Festival / Market → 2–3 Jardins achetés dans le même tour
    - Workshop → gain gratuit ≤$4 (Jardin) + achats
    - Woodcutter → +1 achat +$2
    Magpie/Port seuls diluent la course Colonie sans autant de multi-gains.
    """
    q = game.stock.quantities
    score = 0
    # Alves 588 VP : Artificer + Marquis → 32 Jardins / 13 multi-buys / 2 Or
    if CardName.ARTIFICER in q:
        score += 3
    if CardName.MARQUIS in q:
        score += 2
    if CardName.WORKSHOP in q:
        score += 3
    if CardName.WOODCUTTER in q:
        score += 2
    if CardName.FESTIVAL in q:
        score += 2
    if CardName.MARKET in q:
        score += 2
    if CardName.DISTANTSHORE in q:
        score += 1
    if CardName.PORT in q:
        score += 1
    if CardName.MAGPIE in q:
        score += 1
    if CardName.COUNCILROOM in q:
        score += 1
    return score


def estimate_gardens_end_vp(mem: GameMemory, game: Game, engine: int) -> float:
    """
    VP Jardins attendus en fin de partie (deck projeté, pas taille actuelle).

    Croissance : ~0.9 carte/tour BM ; ~1.4 avec Workshop/Woodcutter ; ~1.8 multi-buy.
    """
    del game
    deck_now = approx_deck_size(mem)
    # Tours restants approx via piles VP (parties tops ~100–150 tours, mid ~40–70 restants)
    init_p = mem.initial_provinces or 40
    init_c = mem.initial_colonies or (40 if mem.has_colony else 0)
    pile_pressure = 0.0
    if init_p:
        pile_pressure = 1.0 - (mem.provinces_left / init_p)
    if mem.has_colony and init_c:
        pile_pressure = max(pile_pressure, 1.0 - (mem.colonies_left / init_c))
    turns_left = max(12, int(55 * (1.0 - 0.7 * pile_pressure)))

    growth = 0.85
    if engine >= 5:
        growth = 1.85
    elif engine >= 3:
        growth = 1.45
    elif engine >= 1:
        growth = 1.15

    owned_g = bought(mem, CardName.GARDENS)
    # Cap pile Jardins typique 12 ; on vise 8–12 si moteur fort
    target_g = min(12, owned_g + (8 if engine >= 3 else 5 if engine >= 1 else 2))
    cards_from_g = max(0, target_g - owned_g)
    # + estates/duchies/padding en plan jardins
    padding = min(20, int(turns_left * 0.25)) if engine >= 2 else 0
    end_deck = deck_now + int(turns_left * growth) + cards_from_g + padding
    return float(target_g * (end_deck // 10))


def estimate_colony_end_vp(mem: GameMemory) -> float:
    """VP Colonies+Provinces attendus si on densifie $11 (cadence tops ~9–12 Col)."""
    goldish = eco_power(mem)
    init_c = mem.initial_colonies or 40
    left = mem.colonies_left if mem.has_colony else 0
    if not mem.has_colony:
        # BM provinces
        target_p = 6 if goldish >= 4 else 4
        return float(target_p * 6)
    # Densité Or → plus de Colonies
    if goldish >= cfg.GOLD_TARGET_COLONY:
        target = 10
    elif goldish >= cfg.GOLD_MIN_FOR_GREEN:
        target = 8
    else:
        target = 6
    owned = bought(mem, CardName.COLONY)
    # On ne prend pas toute la pile adverse
    obtainable = min(left, max(0, target - owned))
    # Provinces secondaires
    prov = 3 if goldish >= cfg.GOLD_MIN_FOR_GREEN else 1
    return float(owned * 10 + obtainable * 10 + prov * 6)


def select_plan(mem: GameMemory, game: Game) -> Plan:
    """
    Compare rendement attendu Colonie / Jardins / Hybride.

    Preuve Alves/Toulousain : Jardins + Artificer/Marquis → ignorer la course Or/Colonie.
    Magpie/Port seuls ne suffisent pas (diluent $11 sans multi-gain).
    """
    engine = gardens_engine_strength(game)
    q = game.stock.quantities
    alves_engine = (
        CardName.ARTIFICER in q
        or CardName.MARQUIS in q
        or CardName.WORKSHOP in q
        or (CardName.WOODCUTTER in q and CardName.FESTIVAL in q)
        or (CardName.MARKET in q and engine >= 3)
    )
    strong_gain = engine >= 2
    soft_only = engine > 0 and not strong_gain

    # Style Alves : plateau Jardins + moteur → plan GARDENS pur (même si Colonie dispo)
    if mem.gardens_board and alves_engine:
        return Plan.GARDENS

    if mem.has_colony and mem.gardens_board and strong_gain:
        g_vp = estimate_gardens_end_vp(mem, game, engine)
        c_vp = estimate_colony_end_vp(mem)
        hybrid_vp = c_vp * 0.85 + g_vp * 0.55
        if g_vp > c_vp * 1.05:
            return Plan.GARDENS
        if hybrid_vp >= max(c_vp, g_vp) * 0.92:
            return Plan.HYBRID
        return Plan.COLONY

    if mem.gardens_board and not mem.has_colony:
        return Plan.GARDENS if engine >= 1 else Plan.BM

    if mem.has_colony:
        if mem.gardens_board and soft_only:
            return Plan.COLONY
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
        # Cadence tops : DEVELOP long (Or/Hireling) ; CONVERT seulement densité $11.
        # Preuve : 1er VP tops ~t55–65 ; Einstein ~t30–40 = trop de Provinces.
        force_green = col_frac <= cfg.FRAC_COLONY_FORCE_GREEN
        eco_ready = goldish >= cfg.GOLD_MIN_FOR_GREEN
        eco_dense = goldish >= cfg.GOLD_TARGET_COLONY
        cols = bought(mem, CardName.COLONY)
        if not eco_ready and not force_green and not critical:
            return Phase.DEVELOP
        if critical:
            return Phase.FINISH if (eco_ready or lead >= 0 and conf >= 0.5) else Phase.CONVERT
        if force_green and eco_ready:
            return Phase.FINISH if eco_dense else Phase.CONVERT
        # CONVERT = on achète Colonies ($11) ; pas encore les Provinces
        if eco_dense or cols >= 1:
            return Phase.CONVERT
        if eco_ready:
            # 6–7 Or : encore DEVELOP (Hireling/Or) sauf lead fiable
            if conf >= 0.55 and lead >= cfg.LEAD_FINISH:
                return Phase.CONVERT
            return Phase.DEVELOP
        return Phase.DEVELOP

    if plan == Plan.GARDENS:
        g = bought(mem, CardName.GARDENS)
        deck = approx_deck_size(mem)
        buy_engine = (
            bought(mem, CardName.MARKET)
            + bought(mem, CardName.FESTIVAL)
            + bought(mem, CardName.WORKSHOP)
            + bought(mem, CardName.WOODCUTTER)
            + bought(mem, CardName.ARTIFICER)
            + bought(mem, CardName.MARQUIS)
        )
        # Alves : 1 Artificer/Marquis suffit pour basculer flood Jardins/Estates
        if buy_engine < 1 and g < 1 and bought(mem, CardName.SILVER) < 2:
            return Phase.DEVELOP
        if g >= 8 and deck >= 50:
            return Phase.FINISH
        if buy_engine >= 1 or g >= 1:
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
    """
    En course Colonie : Province INTERDITE tant que Colonies < COLONY_BEFORE_PROVINCE.

    Preuve audit : Empire 11–13 Col / G5 2–4 Col + 12–21 Prov → G5 perd.
    """
    critical = piles_critical(mem, game)
    cols = bought(mem, CardName.COLONY)
    if mem.has_colony and plan in (Plan.COLONY, Plan.HYBRID):
        if critical:
            return True
        init_c = mem.initial_colonies or 40
        col_frac = mem.colonies_left / init_c if init_c else 1.0
        # Pile Colonie déjà basse + éco dense → OK Provinces en complément
        if (
            cols >= cfg.COLONY_BEFORE_PROVINCE
            and eco_power(mem) >= cfg.GOLD_TARGET_COLONY
        ):
            return phase in (Phase.CONVERT, Phase.FINISH, Phase.STALL)
        if col_frac <= cfg.FRAC_COLONY_FORCE_GREEN and eco_power(mem) >= cfg.GOLD_MIN_FOR_GREEN:
            return phase != Phase.DEVELOP
        # Sinon : jamais de Province (Or / Platine / attendre $11)
        return False

    if phase == Phase.FINISH:
        return True
    if phase == Phase.CONVERT:
        return eco_power(mem) >= cfg.GOLD_MIN_FOR_GREEN or critical
    if phase == Phase.STALL:
        return eco_power(mem) >= cfg.GOLD_MIN_FOR_GREEN + 2
    return critical


def allow_duchy(mem: GameMemory, phase: Phase) -> bool:
    # Tops flood Duchés en fin longue (Mario ~15–35) ; G5 en avait ~1–2.
    if phase == Phase.FINISH:
        return True
    cols = bought(mem, CardName.COLONY)
    if phase == Phase.CONVERT:
        if cols >= cfg.COLONY_BEFORE_PROVINCE:
            return True
        return mem.provinces_left <= max(4, int((mem.initial_provinces or 40) * 0.28))
    return mem.provinces_left <= max(3, int((mem.initial_provinces or 40) * 0.18))


def allow_estate(mem: GameMemory, plan: Plan, phase: Phase) -> bool:
    gardens_ok = plan in (Plan.GARDENS, Plan.HYBRID) and bought(mem, CardName.GARDENS) >= 3
    if gardens_ok and phase in (Phase.CONVERT, Phase.FINISH):
        return approx_deck_size(mem) >= 30
    # Flood Estates comme les tops une fois Colonies en place
    if (
        phase in (Phase.CONVERT, Phase.FINISH)
        and bought(mem, CardName.COLONY) >= cfg.COLONY_BEFORE_PROVINCE
    ):
        return True
    if phase == Phase.FINISH:
        return mem.provinces_left <= max(2, int((mem.initial_provinces or 40) * 0.10))
    return False


def gardens_expected_vp(mem: GameMemory, extra_cards: int = 0) -> int:
    """Valeur Jardins actuelle = n_gardens × floor(deck/10)."""
    deck = approx_deck_size(mem) + extra_cards
    return bought(mem, CardName.GARDENS) * (deck // 10)


def gardens_marginal_vp(mem: GameMemory, game: Game, extra_cards: int = 1) -> int:
    """
    Gain marginal d'un Jardin supplémentaire, deck projeté en fin de partie.
    """
    engine = gardens_engine_strength(game)
    before = estimate_gardens_end_vp(mem, game, engine)
    # simuler +1 jardin + cartes
    owned = bought(mem, CardName.GARDENS)
    mem.bought[CardName.GARDENS] = owned + 1
    try:
        after = estimate_gardens_end_vp(mem, game, engine)
        # approx : +extra_cards sur le deck projeté
        end_bonus = (extra_cards // 10) * (owned + 1)
        return int(after - before) + end_bonus
    finally:
        if owned:
            mem.bought[CardName.GARDENS] = owned
        else:
            mem.bought.pop(CardName.GARDENS, None)
