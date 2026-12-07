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
    # Replay tops (Alves/Toulousain) : Colonie >> Province tant que la course Colonie vit.
    if money >= 11 and can_buy(game, CardName.COLONY):
        return CardName.COLONY

    colony_race = mem.has_colony and colonies_left > max(
        2, int((mem.initial_colonies or 40) * 0.05)
    )
    prov_frac = (
        provinces_left / init_p if init_p else 1.0
    )
    if money >= 9 and can_buy(game, CardName.PLATINUM) and (
        colony_race or bought(mem, CardName.GOLD) >= 2
    ):
        return CardName.PLATINUM

    if money >= 8 and can_buy(game, CardName.PROVINCE):
        # En course Colonie : retarder Province, mais pas trop (éco déjà solide → prendre VP).
        eco_ready = (
            bought(mem, CardName.GOLD) + bought(mem, CardName.PLATINUM) >= 3
            or bought(mem, CardName.COLONY) >= 2
        )
        if colony_race and prov_frac > cfg.FRAC_PROVINCE_OK_WITH_COLONY and not eco_ready:
            pass  # laisser tomber vers Or / moteur
        else:
            return CardName.PROVINCE

    # Or / Hireling — Tops : Hireling tôt (Toulousain ~t14.6) et souvent 3+.
    if money >= 6:
        can_hire = (
            provinces_left > stop_at
            and under_cap(mem, CardName.HIRELING)
            and can_buy(game, CardName.HIRELING)
            and (
                bought(mem, CardName.GOLD) >= 1
                or bought(mem, CardName.SILVER) >= 1
                or bought(mem, CardName.PLATINUM) >= 1
            )
        )
        hcount = bought(mem, CardName.HIRELING)
        if can_hire and hcount < 3:
            # Priorité Hireling tant que l'éco n'est pas saturée en Or.
            if bought(mem, CardName.GOLD) < 2 or hcount < 2 or mem.attack_board:
                return CardName.HIRELING
        if can_buy(game, CardName.GOLD):
            return CardName.GOLD
        if can_hire:
            return CardName.HIRELING

    # Greening Duché : retardé si course Colonie (Toulousain 1er VP ~t65).
    duchy_gate = duchy_at
    if colony_race:
        duchy_gate = max(3, int(init_p * (cfg.FRAC_DUCHY - 0.08)))
    if money >= 5 and provinces_left <= duchy_gate and can_buy(game, CardName.DUCHY):
        return CardName.DUCHY
    if (
        money >= 5
        and mem.has_colony
        and colonies_left
        <= max(3, int((mem.initial_colonies or 40) * cfg.FRAC_COLONY_GREEN))
        and can_buy(game, CardName.DUCHY)
    ):
        return CardName.DUCHY

    allow_actions = provinces_left > stop_at and not action_overload(mem)

    # Witch hard $5 — Bowser ~t7 / Toulousain ~t18 ; Einstein était ~t35.
    if (
        allow_actions
        and money >= 5
        and mem.curses_left > 0
        and under_cap(mem, CardName.WITCH)
        and can_buy(game, CardName.WITCH)
    ):
        return CardName.WITCH

    # Jardins agressifs style Toulousain/Alves (~12–13 / win).
    if (
        money >= 4
        and mem.gardens_board
        and under_cap(mem, CardName.GARDENS)
        and can_buy(game, CardName.GARDENS)
        and (
            provinces_left <= gardens_at
            or bought(mem, CardName.GOLD) >= 1
            or bought(mem, CardName.PLATINUM) >= 1
            or bought(mem, CardName.SILVER) >= 3
            or bought(mem, CardName.WORKSHOP) >= 1
            or bought(mem, CardName.WOODCUTTER) >= 1
        )
    ):
        return CardName.GARDENS

    # Militia hard $4 sur plateau attaque (Bowser/Toulousain openings).
    if (
        allow_actions
        and money >= 4
        and mem.attack_board
        and under_cap(mem, CardName.MILITIA)
        and can_buy(game, CardName.MILITIA)
    ):
        return CardName.MILITIA

    # Chapelle à $2 (prioritaire sur Domaine)
    if money == 2 and under_cap(mem, CardName.CHAPEL) and can_buy(game, CardName.CHAPEL):
        return CardName.CHAPEL

    # Chapelle ouverture $3 (Toulousain ~t7) si aucune éco encore, plateau utile.
    if (
        money == 3
        and under_cap(mem, CardName.CHAPEL)
        and can_buy(game, CardName.CHAPEL)
        and bought(mem, CardName.SILVER) == 0
        and bought(mem, CardName.GOLD) == 0
        and bought(mem, CardName.CHAPEL) == 0
        and (mem.attack_board or mem.gardens_board)
    ):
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
                    CardName.MAGNATE,
                    CardName.POACHER,
                    CardName.FEAST,
                    CardName.ADVENTURER,
                    CardName.WOODCUTTER,
                )
            ]
            # Workshop / Woodcutter surtout si Jardins (multi-gain / multi-buy)
            if not mem.gardens_board:
                cands = [
                    c
                    for c in cands
                    if c not in (CardName.WORKSHOP, CardName.WOODCUTTER)
                ]
        else:
            # Sur plateau attaque : ignorer les cartes faibles
            cands = [
                c
                for c in cands
                if c
                not in (
                    CardName.FORTUNETELLER,
                    CardName.COUNCILROOM,
                    CardName.CHANCELLOR,
                    CardName.CELLAR,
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
                return best

    if money >= 3 and can_buy(game, CardName.SILVER):
        return CardName.SILVER

    # Domaines : greening tardif OU engraissement Jardins (Toulousain ~9 estates).
    if money >= 2 and can_buy(game, CardName.ESTATE):
        if provinces_left <= estate_at:
            return CardName.ESTATE
        if (
            mem.gardens_board
            and bought(mem, CardName.GARDENS) >= 3
            and (
                bought(mem, CardName.GOLD) >= 1
                or bought(mem, CardName.SILVER) >= 4
            )
        ):
            return CardName.ESTATE

    return None
