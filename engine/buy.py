"""Stratégie d'achat par évaluation dynamique + garde-fous."""

from __future__ import annotations

from dopynion.cards import Card
from dopynion.data_model import CardName, Cards, Game

from engine import config as cfg
from engine.evaluate import action_overload, buy_score, need_village
from engine.state import (
    GameMemory,
    bought,
    can_buy,
    stock_qty,
    under_cap,
)


def card_cost(card: CardName) -> int:
    cls = Card.types.get(card)
    return cls.cost if cls is not None else 99


def _candidates(game: Game, money: int, mem: GameMemory) -> list[CardName]:
    out: list[CardName] = []
    for card, qty in game.stock.quantities.items():
        if qty <= 0:
            continue
        cost = card_cost(card)
        if cost > money:
            continue
        if card == CardName.CURSE:
            continue
        if not under_cap(mem, card):
            continue
        out.append(card)
    return out


def choose_buy(
    game: Game,
    money: int,
    mem: GameMemory,
    hand: Cards | None = None,
) -> CardName | None:
    del hand
    if money <= 0:
        return None

    provinces_left = stock_qty(game.stock, CardName.PROVINCE)
    colonies_left = stock_qty(game.stock, CardName.COLONY)
    init_p = mem.initial_provinces or provinces_left or 40
    # Multi-joueurs : green un peu plus tôt (course VP plus courte relative).
    duchy_frac = cfg.FRAC_DUCHY + (0.08 if mem.n_players >= 3 else 0.0)
    stop_frac = cfg.FRAC_STOP_ACTIONS - (0.04 if mem.n_players >= 3 else 0.0)
    stop_at = max(2, int(init_p * stop_frac))
    duchy_at = max(3, int(init_p * duchy_frac))
    estate_at = max(2, int(init_p * cfg.FRAC_ESTATE))
    gardens_at = max(4, int(init_p * cfg.FRAC_GARDENS))

    # --- Hard priorities (fiabilité API / course VP) -----------------------
    # Colonie à 11+, sinon Province à 8+.
    if money >= 11 and can_buy(game, CardName.COLONY):
        return CardName.COLONY
    if money >= 8 and can_buy(game, CardName.PROVINCE):
        return CardName.PROVINCE
    if money >= 9 and can_buy(game, CardName.PLATINUM):
        # Platine pour accélérer vers Colonie / grosses mains.
        if mem.has_colony or bought(mem, CardName.GOLD) >= 2:
            return CardName.PLATINUM

    # Or / Hireling
    if money >= 6:
        if (
            mem.attack_board
            and provinces_left > stop_at
            and bought(mem, CardName.GOLD) >= 1
            and under_cap(mem, CardName.HIRELING)
            and can_buy(game, CardName.HIRELING)
        ):
            return CardName.HIRELING
        if can_buy(game, CardName.GOLD):
            return CardName.GOLD
        if (
            mem.attack_board
            and under_cap(mem, CardName.HIRELING)
            and can_buy(game, CardName.HIRELING)
        ):
            return CardName.HIRELING

    # Greening Duché (fractions ×5)
    if money >= 5 and provinces_left <= duchy_at and can_buy(game, CardName.DUCHY):
        return CardName.DUCHY
    if (
        money >= 5
        and mem.has_colony
        and colonies_left <= max(3, int((mem.initial_colonies or 40) * cfg.FRAC_COLONY_GREEN))
        and can_buy(game, CardName.DUCHY)
    ):
        return CardName.DUCHY

    if (
        money >= 4
        and mem.gardens_board
        and under_cap(mem, CardName.GARDENS)
        and can_buy(game, CardName.GARDENS)
        and (
            provinces_left <= gardens_at
            or (bought(mem, CardName.GOLD) >= 2 and bought(mem, CardName.GARDENS) < 4)
        )
    ):
        return CardName.GARDENS

    allow_actions = provinces_left > stop_at and not action_overload(mem)

    # Chapelle à $2 (prioritaire sur Domaine)
    if money == 2 and under_cap(mem, CardName.CHAPEL) and can_buy(game, CardName.CHAPEL):
        return CardName.CHAPEL

    # Splash actions via score
    if allow_actions and money >= 3:
        cands = [
            c
            for c in _candidates(game, money, mem)
            if Card.types.get(c) is not None and Card.types[c].is_action
        ]
        # Filtrer hors attaque les actions inutiles en plateau calme
        if not mem.attack_board:
            cands = [
                c
                for c in cands
                if c
                in (
                    CardName.CHAPEL,
                    CardName.LABORATORY,
                    CardName.HIRELING,
                    CardName.SMITHY,
                    CardName.MINE,
                    CardName.MONEYLENDER,
                    CardName.WORKSHOP,
                    CardName.LIBRARY,
                    CardName.MARKET,
                    CardName.FESTIVAL,
                    CardName.DISTANTSHORE,
                    CardName.MARQUIS,
                    CardName.ARTIFICER,
                    CardName.FEAST,
                )
            ]
            # Workshop seulement si Jardins
            if not mem.gardens_board:
                cands = [c for c in cands if c != CardName.WORKSHOP]
        else:
            # Sur plateau attaque : ignorer Fortune Teller / Council Room faibles
            cands = [
                c
                for c in cands
                if c
                not in (
                    CardName.FORTUNETELLER,
                    CardName.COUNCILROOM,
                    CardName.CHANCELLOR,
                    CardName.CELLAR,
                    CardName.WOODCUTTER,
                )
            ]

        # Villages seulement si besoin
        if not need_village(mem):
            cands = [
                c
                for c in cands
                if c
                not in (
                    CardName.VILLAGE,
                    CardName.FARMINGVILLAGE,
                    CardName.PORT,
                )
            ]

        if cands:
            best = max(cands, key=lambda c: buy_score(c, mem, money))
            # Seuil minimal pour ne pas acheter une action nulle à la place d'Argent
            if buy_score(best, mem, money) >= buy_score(CardName.SILVER, mem, money) + 1:
                # Chapel à $3 : seulement si score > silver (rare) — sinon silver
                if best == CardName.CHAPEL and money >= 3:
                    if can_buy(game, CardName.SILVER):
                        return CardName.SILVER
                return best

    if money >= 3 and can_buy(game, CardName.SILVER):
        return CardName.SILVER

    if money >= 2 and provinces_left <= estate_at and can_buy(game, CardName.ESTATE):
        return CardName.ESTATE

    return None
