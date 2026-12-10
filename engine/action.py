"""Ordre de jeu des actions."""

from __future__ import annotations

from dopynion.cards import Card
from dopynion.data_model import CardName, Cards, Game

from engine.state import stock_qty


def hand_qty(hand: Cards | None, card: CardName) -> int:
    if hand is None:
        return 0
    return hand.quantities.get(card, 0)


def choose_action(hand: Cards | None, game: Game) -> CardName | None:
    if hand is None:
        return None

    gardens = CardName.GARDENS in game.stock.quantities

    # Chapelle d'abord s'il y a du rebut.
    if hand_qty(hand, CardName.CHAPEL) > 0:
        junk = hand_qty(hand, CardName.CURSE) + hand_qty(hand, CardName.COPPER)
        if not gardens:
            junk += hand_qty(hand, CardName.ESTATE)
        if junk > 0:
            return CardName.CHAPEL

    # Ne pas jouer Workshop avant Market/Festival : les +achats doivent
    # être actifs pour enchaîner gain Workshop + 2–3 achats Jardins (preuve Bowser).
    non_terminals: list[tuple[CardName, type[Card]]] = []
    terminals: list[tuple[CardName, type[Card]]] = []

    for card_name, qty in hand.quantities.items():
        if qty <= 0:
            continue
        card_cls = Card.types.get(card_name)
        if card_cls is None or not card_cls.is_action:
            continue
        if card_name == CardName.MONEYLENDER and hand_qty(hand, CardName.COPPER) < 1:
            continue
        if card_name == CardName.MINE and (
            hand_qty(hand, CardName.COPPER)
            + hand_qty(hand, CardName.SILVER)
            + hand_qty(hand, CardName.CURSEDGOLD)
        ) < 1:
            continue
        if card_name == CardName.CHAPEL:
            continue
        if card_cls.more_actions > 0:
            non_terminals.append((card_name, card_cls))
        else:
            terminals.append((card_name, card_cls))

    if non_terminals:
        non_terminals.sort(
            key=lambda item: (
                item[1].more_actions,
                item[1].more_purchases,
                item[1].more_money,
                item[1].more_cards_from_deck,
            ),
            reverse=True,
        )
        return non_terminals[0][0]

    if not terminals:
        return None

    curses_left = stock_qty(game.stock, CardName.CURSE)
    has_copper = hand_qty(hand, CardName.COPPER) > 0
    has_upgrade = (
        hand_qty(hand, CardName.COPPER)
        + hand_qty(hand, CardName.SILVER)
        + hand_qty(hand, CardName.CURSEDGOLD)
    ) > 0

    def terminal_score(item: tuple[CardName, type[Card]]) -> tuple:
        name, cls = item
        if name == CardName.WITCH and curses_left > 0:
            prio = 50
        elif name == CardName.MILITIA:
            prio = 42
        elif name == CardName.MONEYLENDER and has_copper:
            prio = 36
        elif name == CardName.MINE and has_upgrade:
            prio = 33
        elif name == CardName.BANDIT:
            prio = 28
        elif name == CardName.LIBRARY:
            prio = 24
        elif name == CardName.MARQUIS:
            # +1 achat : jouer après Artificer (cantrip) pour multi-buy Jardins (Alves)
            prio = 40 if gardens else 22
        elif name == CardName.WORKSHOP:
            # Après les non-terminaux (+achats) ; prioritaire vs autres terminaux si Jardins
            prio = 38 if gardens else 20
        elif name == CardName.BUREAUCRAT:
            prio = 18
        elif name == CardName.REMODEL:
            prio = 14
        elif name == CardName.WITCH:
            prio = 5
        else:
            prio = cls.more_cards_from_deck
        return (prio, cls.more_cards_from_deck, cls.more_purchases, cls.more_money)

    terminals.sort(key=terminal_score, reverse=True)
    return terminals[0][0]
