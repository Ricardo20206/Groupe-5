"""Hooks arbitre : trash / discard / gain / mine."""

from __future__ import annotations

from dopynion.data_model import CardName

from engine.evaluate import gain_score, keep_value
from engine.state import GameMemory, approx_deck_size, bought


def _copper_count(hand: list[CardName]) -> int:
    return sum(1 for c in hand if c == CardName.COPPER)


def trash_value(card: CardName, hand: list[CardName], mem: GameMemory) -> float:
    """
    Score de destruction Chapelle : plus bas = à détruire en priorité.
    Ne détruit pas tous les Cuivres : en garde pour les seuils $3/$6.
    """
    gardens = bought(mem, CardName.GARDENS) > 0
    coppers = _copper_count(hand)
    # Estimer cuivres deck : départ 6 + cursedgold ; on approx via taille
    # Politique : garder au moins 2–3 cuivres en main si peu d'Or encore.
    # Deck mince → Or se croisent plus souvent → plus de tours à $11
    keep_coppers = 2 if bought(mem, CardName.GOLD) < 2 else 0
    if bought(mem, CardName.GOLD) >= 3:
        keep_coppers = 0

    if card == CardName.CURSE:
        # Jardins : curse = -1 + éventuel seuil /10
        if gardens:
            deck = approx_deck_size(mem)
            # Si on est à 9,19,29… détruire curse peut perdre un palier ; sinon OK
            if deck % 10 == 9:
                return 5.0  # moins urgent
        return 0.0
    if card == CardName.ESTATE:
        if gardens:
            return 80.0  # ne pas trash Domaine en Jardins
        return 1.0
    if card == CardName.COPPER:
        if coppers <= keep_coppers:
            return 40.0  # conserver pour pouvoir encore acheter
        return 2.0
    if card == CardName.CURSEDGOLD:
        # Utile early ($3) ; trash si déjà 2+ Or et curses gênantes
        if bought(mem, CardName.GOLD) >= 2 and bought(mem, CardName.CHAPEL) >= 1:
            return 3.5
        return 55.0
    if card == CardName.SILVER:
        return 70.0
    if card in (CardName.DUCHY, CardName.GARDENS):
        return 90.0
    if card == CardName.GOLD:
        return 95.0
    if card in (CardName.PROVINCE, CardName.COLONY, CardName.PLATINUM):
        return 200.0
    if card in (CardName.CHANCELLOR, CardName.CELLAR):
        return 4.0
    return 50.0 + keep_value(card)


def confirm_discard(
    card: CardName,
    hand: list[CardName],
    mem: GameMemory | None = None,
) -> bool:
    """
    Artificer (Alves) : défausser du rebut pour atteindre coût 4 → gagner un Jardin.
    On défausse Cuivre / Estate / Curse / cartes mortes ; on garde trésors/actions utiles.
    """
    if mem is not None and mem.gardens_board:
        if card in (CardName.CURSE, CardName.COPPER, CardName.ESTATE):
            return True
        if card in (CardName.CHANCELLOR, CardName.CELLAR):
            return True
        # Garder Or/Argent/actions/Jardins
        if card in (
            CardName.GOLD,
            CardName.SILVER,
            CardName.PLATINUM,
            CardName.CURSEDGOLD,
            CardName.GARDENS,
            CardName.ARTIFICER,
            CardName.MARQUIS,
        ):
            return False
    del hand
    return keep_value(card) < 10


def confirm_trash(card: CardName, hand: list[CardName], mem: GameMemory) -> bool:
    return trash_value(card, hand, mem) < 35.0


def choose_discard(hand: list[CardName]) -> CardName:
    if not hand:
        raise ValueError("empty hand")
    return min(hand, key=keep_value)


def choose_trash(hand: list[CardName], mem: GameMemory) -> CardName:
    if not hand:
        raise ValueError("empty hand")
    return min(hand, key=lambda c: trash_value(c, hand, mem))


def confirm_discard_deck() -> bool:
    return True


def choose_gain(cards: list[CardName], mem: GameMemory) -> CardName:
    """Workshop / Artificer / Feast : prioriser Jardins (style Alves)."""
    if not cards:
        raise ValueError("empty gain list")
    if CardName.GARDENS in cards and mem.gardens_board:
        if (
            bought(mem, CardName.WORKSHOP) >= 1
            or bought(mem, CardName.WOODCUTTER) >= 1
            or bought(mem, CardName.MARKET) >= 1
            or bought(mem, CardName.ARTIFICER) >= 1
            or bought(mem, CardName.MARQUIS) >= 1
            or bought(mem, CardName.GARDENS) >= 1
            or bought(mem, CardName.FESTIVAL) >= 1
        ):
            return CardName.GARDENS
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
