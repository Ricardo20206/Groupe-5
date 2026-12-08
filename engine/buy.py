"""Stratégie d'achat : économie d'abord, points au moment optimal."""

from __future__ import annotations

from dopynion.cards import Card
from dopynion.data_model import CardName, Cards, Game

from engine import config as cfg
from engine.endgame import (
    Phase,
    Plan,
    allow_duchy,
    allow_estate,
    allow_province,
    decide_phase,
    eco_power,
    select_plan,
)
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
    stop_frac = cfg.FRAC_STOP_ACTIONS - (0.03 if mem.n_players >= 3 else 0.0)
    stop_at = max(2, int(init_p * stop_frac))

    plan = select_plan(mem, game)
    phase = decide_phase(mem, game, plan)
    power = eco_power(mem)

    # --- Toujours : Colonie / Platine si accessibles ----------------
    if money >= 11 and can_buy(game, CardName.COLONY):
        return CardName.COLONY

    colony_race = mem.has_colony and colonies_left > max(
        2, int((mem.initial_colonies or 40) * 0.05)
    )

    if money >= 9 and can_buy(game, CardName.PLATINUM) and (
        colony_race or bought(mem, CardName.GOLD) >= 2 or phase != Phase.DEVELOP
    ):
        return CardName.PLATINUM

    # --- Province : seulement si phase le permet -------------------
    if money >= 8 and can_buy(game, CardName.PROVINCE):
        if allow_province(mem, game, plan, phase):
            # En course Colonie DEVELOP/CONVERT tôt : préférer encore Or
            if (
                colony_race
                and phase == Phase.CONVERT
                and power < cfg.GOLD_MIN_FOR_GREEN + 1
                and can_buy(game, CardName.GOLD)
                and money >= 6
            ):
                pass  # tombe vers Or
            else:
                return CardName.PROVINCE

    # --- $6+ : Or prioritaire sur Hireling jusqu'à seuil éco --------
    if money >= 6:
        want_more_gold = power < cfg.GOLD_MIN_FOR_GREEN + (
            1 if plan == Plan.COLONY else 0
        )
        can_hire = (
            provinces_left > stop_at
            and under_cap(mem, CardName.HIRELING)
            and can_buy(game, CardName.HIRELING)
            and (
                bought(mem, CardName.GOLD) >= 1
                or bought(mem, CardName.SILVER) >= 2
                or bought(mem, CardName.PLATINUM) >= 1
            )
        )
        # Hireling tôt utile, mais pas au détriment du 3e/4e Or en plan Colonie.
        if can_hire and bought(mem, CardName.HIRELING) < 2 and not want_more_gold:
            return CardName.HIRELING
        if can_hire and bought(mem, CardName.HIRELING) == 0 and bought(mem, CardName.GOLD) >= 1:
            # 1 Hireling après 1 Or OK (tops ~t10–18)
            if plan != Plan.COLONY or bought(mem, CardName.GOLD) >= 2:
                return CardName.HIRELING
        if can_buy(game, CardName.GOLD):
            return CardName.GOLD
        if can_hire:
            return CardName.HIRELING

    # --- Duché / Domaine selon phase --------------------------------
    if money >= 5 and allow_duchy(mem, phase) and can_buy(game, CardName.DUCHY):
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
    if phase == Phase.FINISH:
        allow_actions = False

    # Witch hard $5
    if (
        allow_actions
        and money >= 5
        and mem.curses_left > 0
        and under_cap(mem, CardName.WITCH)
        and can_buy(game, CardName.WITCH)
    ):
        return CardName.WITCH

    # Harvest : après Witch, deck déjà un peu diversifié
    if (
        allow_actions
        and money >= 5
        and under_cap(mem, CardName.HARVEST)
        and can_buy(game, CardName.HARVEST)
        and (bought(mem, CardName.SILVER) + bought(mem, CardName.GOLD) >= 3)
    ):
        # Moins prioritaire que Lab si dispo — via score plus bas
        pass

    # Jardins : plan gardens + phase convert/finish (ou mid si éco OK)
    if (
        money >= 4
        and plan == Plan.GARDENS
        and under_cap(mem, CardName.GARDENS)
        and can_buy(game, CardName.GARDENS)
        and (
            phase in (Phase.CONVERT, Phase.FINISH)
            or power >= 2
            or bought(mem, CardName.SILVER) >= 3
            or bought(mem, CardName.MAGPIE) >= 2
        )
    ):
        return CardName.GARDENS

    # Magpie hard $4 (Bowser ~t7) — rotation + éventuelle multiplication
    if (
        allow_actions
        and money >= 4
        and under_cap(mem, CardName.MAGPIE)
        and can_buy(game, CardName.MAGPIE)
        and (
            plan == Plan.GARDENS
            or bought(mem, CardName.MAGPIE) < 2
            or phase == Phase.DEVELOP
        )
    ):
        return CardName.MAGPIE

    # Port hard $4 si besoin d'actions / plan gardens (1 achat = 2 Ports)
    if (
        allow_actions
        and money >= 4
        and under_cap(mem, CardName.PORT)
        and can_buy(game, CardName.PORT)
        and (
            plan == Plan.GARDENS
            or need_village(mem)
            or bought(mem, CardName.WITCH) + bought(mem, CardName.MILITIA) >= 1
        )
    ):
        return CardName.PORT

    # Militia hard $4 attaque
    if (
        allow_actions
        and money >= 4
        and mem.attack_board
        and under_cap(mem, CardName.MILITIA)
        and can_buy(game, CardName.MILITIA)
        and bought(mem, CardName.MILITIA) < 1
    ):
        return CardName.MILITIA

    # Chapelle $2 / ouverture $3
    if money == 2 and under_cap(mem, CardName.CHAPEL) and can_buy(game, CardName.CHAPEL):
        return CardName.CHAPEL
    if (
        money == 3
        and under_cap(mem, CardName.CHAPEL)
        and can_buy(game, CardName.CHAPEL)
        and bought(mem, CardName.SILVER) == 0
        and bought(mem, CardName.GOLD) == 0
        and bought(mem, CardName.CHAPEL) == 0
        and (mem.attack_board or plan == Plan.GARDENS)
    ):
        return CardName.CHAPEL

    # Splash actions via score
    if allow_actions and money >= 3:
        cands = [
            c
            for c in _candidates(game, money, mem)
            if Card.types.get(c) is not None and Card.types[c].is_action
        ]
        # Exclure VP-actions hors plan en DEVELOP
        quiet_ok = {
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
            CardName.MAGPIE,
            CardName.PORT,
            CardName.HARVEST,
            CardName.FEAST,
            CardName.ADVENTURER,
            CardName.WOODCUTTER,
        }
        if not mem.attack_board:
            cands = [c for c in cands if c in quiet_ok]
            if plan != Plan.GARDENS:
                cands = [
                    c
                    for c in cands
                    if c not in (CardName.WORKSHOP, CardName.WOODCUTTER)
                ]
        else:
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

        if not need_village(mem) and plan != Plan.GARDENS:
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
            best = max(cands, key=lambda c: buy_score(c, mem, money, plan=plan.value))
            if buy_score(best, mem, money, plan=plan.value) >= buy_score(
                CardName.SILVER, mem, money, plan=plan.value
            ) + 1:
                return best

    if money >= 3 and can_buy(game, CardName.SILVER):
        return CardName.SILVER

    # Domaines : presque jamais hors plan Jardins / finish
    if money >= 2 and can_buy(game, CardName.ESTATE) and allow_estate(mem, plan, phase):
        return CardName.ESTATE

    return None
