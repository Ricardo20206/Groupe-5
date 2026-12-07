"""Évaluation dynamique des cartes (achat / gain / défausse)."""

from __future__ import annotations

from dopynion.cards import Card
from dopynion.data_model import CardName

from engine import config as cfg
from engine.state import GameMemory, approx_deck_size, bought, province_frac, colony_frac


def card_cls(card: CardName) -> type[Card] | None:
    return Card.types.get(card)


def terminal_actions(mem: GameMemory) -> int:
    return (
        bought(mem, CardName.WITCH)
        + bought(mem, CardName.MILITIA)
        + bought(mem, CardName.BANDIT)
        + bought(mem, CardName.SMITHY)
        + bought(mem, CardName.BUREAUCRAT)
        + bought(mem, CardName.MINE)
        + bought(mem, CardName.MONEYLENDER)
        + bought(mem, CardName.COUNCILROOM)
        + bought(mem, CardName.LIBRARY)
        + bought(mem, CardName.WORKSHOP)
        + bought(mem, CardName.FEAST)
        + bought(mem, CardName.REMODEL)
    )


def village_actions(mem: GameMemory) -> int:
    return (
        bought(mem, CardName.VILLAGE)
        + bought(mem, CardName.FARMINGVILLAGE)
        + bought(mem, CardName.PORT)
        + bought(mem, CardName.FESTIVAL)
    )


def action_overload(mem: GameMemory) -> bool:
    total = (
        terminal_actions(mem)
        + village_actions(mem)
        + bought(mem, CardName.LABORATORY)
        + bought(mem, CardName.HIRELING)
        + bought(mem, CardName.MARKET)
    )
    return total >= 7


def need_village(mem: GameMemory) -> bool:
    return terminal_actions(mem) >= 2 and village_actions(mem) < 1


def attack_value(card: CardName, mem: GameMemory) -> float:
    if card == CardName.WITCH:
        return 2.2 if mem.curses_left > 0 else 0.1
    if card == CardName.MILITIA:
        return 1.8
    if card == CardName.BANDIT:
        return 1.5 if mem.curses_left == 0 else 1.0
    if card == CardName.BUREAUCRAT:
        return 0.9
    if card == CardName.FORTUNETELLER:
        return 0.7
    return 0.0


def buy_score(card: CardName, mem: GameMemory, money: int) -> float:
    """Score d'achat : plus haut = mieux. Cards non achetables → -inf géré ailleurs."""
    cls = card_cls(card)
    if cls is None:
        return -999.0

    phase = "early"
    frac = min(province_frac(mem), colony_frac(mem) if mem.has_colony else 1.0)
    if frac <= cfg.PHASE_MID:
        phase = "late"
    elif frac <= cfg.PHASE_EARLY:
        phase = "mid"

    score = 0.0

    # Victoire
    if card == CardName.COLONY:
        score += 10 * cfg.W_VP + (40 if money >= 11 else 0)
        if phase == "late":
            score += 30
        return score
    if card == CardName.PROVINCE:
        score += 6 * cfg.W_VP + 35
        if phase == "late":
            score += 25
        if mem.has_colony and money >= 11:
            score -= 15  # préférer Colonie si $11+
        return score
    if card == CardName.DUCHY:
        thresh = mem.initial_provinces * cfg.FRAC_DUCHY if mem.initial_provinces else 8
        if mem.provinces_left <= thresh or (
            mem.has_colony and mem.colonies_left <= (mem.initial_colonies * cfg.FRAC_COLONY_GREEN)
        ):
            score += 3 * cfg.W_VP + 20
        else:
            score -= 25
        return score
    if card == CardName.ESTATE:
        thresh = mem.initial_provinces * cfg.FRAC_ESTATE if mem.initial_provinces else 4
        if mem.provinces_left <= thresh:
            score += 1 * cfg.W_VP + 8
        else:
            score -= 40
        return score
    if card == CardName.GARDENS:
        if not mem.gardens_board:
            return -50
        # Alves : ~11 Jardins dans les wins — forte valeur dès qu'il y a de l'éco.
        if bought(mem, CardName.GOLD) >= 1 or bought(mem, CardName.PLATINUM) >= 1:
            score += 22 + approx_deck_size(mem) * 0.5
        elif mem.provinces_left <= (
            mem.initial_provinces * cfg.FRAC_GARDENS if mem.initial_provinces else 10
        ):
            score += 16 + approx_deck_size(mem) * 0.4
        else:
            score -= 6
        return score
    if card == CardName.CURSE:
        return -1000

    # Trésors
    if card == CardName.PLATINUM:
        score += 5 * cfg.W_MONEY + 28
        if mem.has_colony:
            score += 12
        return score
    if card == CardName.GOLD:
        score += 3 * cfg.W_MONEY + 22
        if phase == "early":
            score += 6
        return score
    if card == CardName.SILVER:
        score += 2 * cfg.W_MONEY + 10
        if bought(mem, CardName.SILVER) + bought(mem, CardName.GOLD) < 2:
            score += 8
        return score
    if card == CardName.COPPER:
        return -20

    # Actions
    if not cls.is_action:
        score += cls.victory_points * cfg.W_VP + cls.money * cfg.W_MONEY
        return score

    if action_overload(mem) and card not in (CardName.HIRELING,):
        score -= cfg.W_OVERLOAD_PENALTY * 3

    score += cls.more_cards_from_deck * cfg.W_DRAW
    score += cls.more_actions * cfg.W_ACTIONS
    score += cls.more_purchases * cfg.W_BUYS
    score += cls.more_money * cfg.W_MONEY
    score += attack_value(card, mem) * cfg.W_ATTACK

    if card == CardName.HIRELING:
        score += cfg.W_PERM_DRAW
        if (
            bought(mem, CardName.GOLD) >= 1
            or bought(mem, CardName.SILVER) >= 1
            or bought(mem, CardName.PLATINUM) >= 1
        ):
            score += 14
        else:
            score -= 4
        # Tops : 2–3+ Hireling dans les wins (Toulousain ~3.1).
        h = bought(mem, CardName.HIRELING)
        if h == 1:
            score += 8
        elif h == 2:
            score += 5
    if card == CardName.CHAPEL:
        score += cfg.W_TRASH_POWER + 15
        if phase == "early":
            score += 8
        elif bought(mem, CardName.CHAPEL) == 0:
            score -= 5
    if card == CardName.WITCH and mem.curses_left > 0:
        score += 22 + min(mem.n_players, 4) * 3
        if phase == "early":
            score += 8
    if card == CardName.LABORATORY:
        score += 14
    if card == CardName.FESTIVAL:
        score += 12 + (6 if need_village(mem) or terminal_actions(mem) >= 1 else 0)
    if card == CardName.MILITIA:
        score += 16 if mem.attack_board else 4
    if card == CardName.LIBRARY:
        score += 15
    if card == CardName.ADVENTURER:
        score += 10
    if card == CardName.WOODCUTTER:
        score += 8 if mem.gardens_board or phase == "late" else 3
    if card == CardName.COUNCILROOM:
        score += 6  # donne des cartes aux adversaires
    if card == CardName.MINE:
        score += 13
    if card == CardName.MONEYLENDER:
        score += 11 if phase == "early" else 6
    if card == CardName.WORKSHOP:
        score += 9 if mem.gardens_board and not mem.attack_board else 2
    if card == CardName.FEAST:
        score += 7
    if card in (CardName.VILLAGE, CardName.FARMINGVILLAGE, CardName.PORT):
        score += 14 if need_village(mem) else -5
    if card == CardName.MARKET:
        score += 10 if village_actions(mem) >= 1 else 3
    if card == CardName.SMITHY:
        score += 9 if terminal_actions(mem) >= 1 else 5
    if card == CardName.REMODEL:
        score += 8 if phase == "late" else 2
    if card == CardName.DISTANTSHORE:
        score += 14 + (10 if phase != "early" else 4)
    if card == CardName.MARQUIS:
        score += 13
    if card == CardName.ARTIFICER:
        score += 12
    if card == CardName.MAGNATE:
        score += 13
    if card == CardName.POACHER:
        score += 10 if phase != "late" else 4
    if card == CardName.BANDIT:
        score += 12

    # Synergies simples
    if card == CardName.CHAPEL and mem.attack_board:
        score += cfg.W_SYNERGY * 2
    if card == CardName.FESTIVAL and bought(mem, CardName.WITCH) >= 1:
        score += cfg.W_SYNERGY * 2

    # Pénalité si trop d'exemplaires
    score -= bought(mem, card) * 4

    # En late, dévaloriser le moteur
    if phase == "late" and cls.is_action and card not in (
        CardName.HIRELING,
        CardName.FESTIVAL,
        CardName.CHAPEL,
    ):
        score -= 12

    return score


def keep_value(card: CardName) -> int:
    if card == CardName.CURSE:
        return -1000
    cls = card_cls(card)
    if cls is None:
        return 0
    if cls.is_action:
        bonus = {
            CardName.WITCH: 12,
            CardName.MILITIA: 14,
            CardName.BANDIT: 11,
            CardName.CHAPEL: 15,
            CardName.HIRELING: 12,
            CardName.LABORATORY: 10,
            CardName.FESTIVAL: 10,
            CardName.MINE: 9,
            CardName.MONEYLENDER: 8,
        }.get(card, 0)
        return (
            20
            + cls.more_cards_from_deck * 5
            + cls.more_actions * 4
            + cls.more_money * 3
            + cls.more_purchases * 2
            + bonus
        )
    if cls.is_treasure:
        if card == CardName.COPPER:
            return 0
        return 50 + cls.money * 10
    if cls.is_victory:
        if card == CardName.GARDENS:
            return 30
        return -100 + cls.victory_points * 10
    return 0


def gain_score(card: CardName, mem: GameMemory) -> float:
    return buy_score(card, mem, money=8)
