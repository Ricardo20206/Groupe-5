"""Hooks arbitre : trash / discard / gain / mine."""

from __future__ import annotations

from dopynion.data_model import CardName

from engine.evaluate import gain_score, keep_value
from engine.state import GameMemory, bought


def confirm_discard(card: CardName, hand: list[CardName]) -> bool:
    del hand
    return keep_value(card) < 10


def confirm_trash(card: CardName, hand: list[CardName], mem: GameMemory) -> bool:
    del hand
    if card == CardName.CURSE:
        return True
    if card == CardName.COPPER:
        return True
    if card == CardName.ESTATE:
        if bought(mem, CardName.GARDENS) > 0:
            return False
        return mem.provinces_left > max(3, int((mem.initial_provinces or 40) * 0.18))
    return card in (CardName.CHANCELLOR, CardName.CELLAR)


def choose_discard(hand: list[CardName]) -> CardName:
    if not hand:
        raise ValueError("empty hand")
    return min(hand, key=keep_value)


def choose_trash(hand: list[CardName], mem: GameMemory) -> CardName:
    if not hand:
        raise ValueError("empty hand")

    def rank(card: CardName) -> tuple:
        if card == CardName.CURSE:
            return (0, 0)
        if card == CardName.ESTATE:
            # Moins prioritaire si Jardins.
            return (1 if bought(mem, CardName.GARDENS) == 0 else 6, 0)
        if card == CardName.COPPER:
            return (2, 0)
        if card == CardName.SILVER:
            return (4, 0)
        if card in (CardName.DUCHY, CardName.GARDENS):
            return (5, 0)
        if card == CardName.GOLD:
            return (8, 0)
        if card in (CardName.PROVINCE, CardName.COLONY, CardName.PLATINUM):
            return (100, 0)
        return (50, keep_value(card))

    return min(hand, key=rank)


def confirm_discard_deck() -> bool:
    return True


def choose_gain(cards: list[CardName], mem: GameMemory) -> CardName:
    if not cards:
        raise ValueError("empty gain list")
    return max(cards, key=lambda c: gain_score(c, mem))


def skip_reception(card: CardName, hand: list[CardName]) -> bool:
    from engine.evaluate import card_cls

    if card == CardName.CURSE:
        return True
    cls = card_cls(card)
    if cls is None:
        return True
    if cls.is_victory and not cls.is_action and not cls.is_treasure:
        return True
    if cls.is_treasure:
        return False
    # Skip action si on a déjà une action en main (éviter collision).
    if any((other := card_cls(name)) is not None and other.is_action for name in hand):
        return True
    return card in (CardName.CHANCELLOR, CardName.CELLAR)


def choose_money_to_upgrade(money_cards: list[CardName]) -> CardName:
    if not money_cards:
        raise ValueError("empty money list")
    order = (
        CardName.COPPER,
        CardName.SILVER,
        CardName.CURSEDGOLD,
        CardName.GOLD,
        CardName.PLATINUM,
    )
    for card in order:
        if card in money_cards:
            return card
    return money_cards[0]
