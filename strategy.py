"""
Facade stratégie Einstein — dopynion ≥ 0.10 (stocks VP ×5, Colonie).

Architecture :
  engine/config.py      paramètres
  engine/state.py       état par game_id (thread-safe)
  engine/evaluate.py    scores dynamiques
  engine/buy.py         achats
  engine/action.py      actions
  engine/hooks.py       trash / discard / gain
  engine/statistics.py  logs d'achats

Règles clés :
- Colonie (11$, 10 VP) prioritaire à $11+ ; fin si pile Colonie vide.
- Greening calé sur fractions des piles initiales (compatible ×5).
- Chapelle à $2 ; attaques si Witch/Militia/Bandit.
- Toute exception → END_TURN (anti-élimination).
"""

from __future__ import annotations

import logging

from dopynion.cards import Card
from dopynion.data_model import CardName, Cards, Game

from engine.action import choose_action
from engine.buy import card_cost, choose_buy
from engine.hooks import (
    choose_discard,
    choose_gain,
    choose_money_to_upgrade,
    choose_trash,
    confirm_discard,
    confirm_discard_deck,
    confirm_trash,
    skip_reception,
)
from engine.state import (
    PLAYER_NAME,
    GameMemory,
    end_game_state,
    find_our_player,
    init_game,
    memory as _memory,
    register_buy,
    reset_turn,
    sync_from_game,
)

logger = logging.getLogger("strategy")

# Réexport pour main.py / tests
__all__ = [
    "PLAYER_NAME",
    "choose_action",
    "choose_buy",
    "choose_discard",
    "choose_gain",
    "choose_money_to_upgrade",
    "choose_trash",
    "confirm_discard",
    "confirm_discard_deck",
    "confirm_trash",
    "decide_play",
    "end_game_state",
    "init_game",
    "reset_turn",
    "skip_reception",
    "_memory",
]


def hand_money(hand: Cards | None) -> int:
    if hand is None:
        return 0
    total = 0
    for card_name, quantity in hand.quantities.items():
        card_cls = Card.types.get(card_name)
        if card_cls is not None and card_cls.is_treasure:
            total += card_cls.money * quantity
    return total


def hand_quantity(hand: Cards | None, card_name: CardName) -> int:
    if hand is None:
        return 0
    return hand.quantities.get(card_name, 0)


def _consume_from_hand(hand: Cards, card: CardName) -> None:
    qty = hand.quantities.get(card, 0)
    if qty <= 1:
        hand.quantities.pop(card, None)
    else:
        hand.quantities[card] = qty - 1


def _apply_action_effects(
    card: CardName,
    mem: GameMemory,
    hand: Cards | None = None,
) -> None:
    turn = mem.turn
    turn.actions_left -= 1
    card_cls = Card.types.get(card)
    if card_cls is not None:
        turn.actions_left += card_cls.more_actions
        turn.purchases_left += card_cls.more_purchases
        turn.money_bonus += card_cls.more_money
    if (
        card == CardName.MONEYLENDER
        and hand is not None
        and hand_quantity(hand, CardName.COPPER) > 0
    ):
        _consume_from_hand(hand, CardName.COPPER)
        turn.money_bonus += 3


def _decide_play_inner(game: Game, game_id: str) -> str:
    mem = _memory(game_id)
    sync_from_game(mem, game)
    turn = mem.turn

    if turn.buy_phase and turn.purchases_left <= 0:
        return "END_TURN"

    player = find_our_player(game)
    if player is None or player.hand is None:
        logger.warning(
            "game=%s aucun joueur avec main (names=%s)",
            game_id,
            [p.name for p in game.players],
        )
        return "END_TURN"

    if not turn.buy_phase and turn.actions_left > 0:
        action = choose_action(player.hand, game)
        if action is not None:
            # Vérifier que la carte est encore en main
            if hand_quantity(player.hand, action) <= 0:
                turn.buy_phase = True
            else:
                _consume_from_hand(player.hand, action)
                _apply_action_effects(action, mem, player.hand)
                decision = f"ACTION {action.value}"
                logger.info("game=%s -> %s", game_id, decision)
                return decision
        turn.buy_phase = True

    if not turn.buy_phase:
        turn.buy_phase = True

    if turn.purchases_left <= 0:
        return "END_TURN"

    money = hand_money(player.hand) + turn.money_bonus - turn.money_spent
    if money < 0:
        money = 0
    card = choose_buy(game, money, mem, player.hand)
    if card is None:
        turn.purchases_left = 0
        return "END_TURN"

    cost = card_cost(card)
    if cost > money or not (game.stock.quantities.get(card, 0) > 0):
        turn.purchases_left = 0
        logger.warning(
            "game=%s refus achat invalide card=%s cost=%s money=%s",
            game_id,
            card,
            cost,
            money,
        )
        return "END_TURN"

    turn.money_spent += cost
    turn.purchases_left -= 1
    register_buy(mem, card)
    decision = f"BUY {card.value}"
    logger.info("game=%s money=%s -> %s", game_id, money, decision)
    return decision


def decide_play(game: Game, game_id: str) -> str:
    try:
        return _decide_play_inner(game, game_id)
    except Exception:
        logger.exception("game=%s decide_play crash -> END_TURN", game_id)
        try:
            mem = _memory(game_id)
            mem.turn.purchases_left = 0
            mem.turn.buy_phase = True
        except Exception:
            pass
        return "END_TURN"
