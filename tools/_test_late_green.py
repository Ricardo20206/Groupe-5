"""Vérifie le retard Province / greening aligné tops."""

from __future__ import annotations

from dopynion.data_model import CardName, Cards, Game, Player

from engine.buy import choose_buy
from engine.endgame import Phase, Plan, allow_province, decide_phase, select_plan
from strategy import _memory, init_game


def make_game(colonies=40, provinces=40, stock=None):
    base = {
        CardName.PROVINCE: provinces,
        CardName.COLONY: colonies,
        CardName.GOLD: 30,
        CardName.SILVER: 40,
        CardName.DUCHY: 40,
        CardName.ESTATE: 40,
        CardName.CURSE: 50,
        CardName.COPPER: 60,
        CardName.PLATINUM: 12,
        CardName.HIRELING: 10,
        CardName.MARKET: 10,
        CardName.WITCH: 10,
        CardName.FARMINGVILLAGE: 10,
    }
    if stock:
        base.update(stock)
    players = [
        Player(name="BotMatch", hand=Cards(quantities={}), score=0),
        Player(name="Adverse", hand=None, score=0),
    ]
    return Game(finished=False, players=players, stock=Cards(quantities=base))


def prep(mem, colonies=40, provinces=40):
    mem.initial_provinces = provinces
    mem.provinces_left = provinces
    mem.initial_colonies = colonies
    mem.colonies_left = colonies
    mem.has_colony = colonies > 0
    mem.has_platinum = True
    mem.attack_board = True
    mem.gardens_board = False
    mem.n_players = 2
    mem.bought.clear()


def check(label, got, expected):
    ok = got == expected
    print(f"  [{'OK' if ok else 'FAIL'}] {label}: {got!r} vs {expected!r}")
    assert ok, label


def main():
    init_game("late")
    mem = _memory("late")
    prep(mem)
    g = make_game()

    # 4 Or + piles hautes → DEVELOP, pas Province
    mem.bought[CardName.GOLD] = 4
    plan = select_plan(mem, g)
    phase = decide_phase(mem, g, plan)
    check("4 Or → DEVELOP", phase, Phase.DEVELOP)
    check("4 Or → pas Province", allow_province(mem, g, plan, phase), False)
    check("$8 → Or ou Hireling", choose_buy(g, 8, mem) in (CardName.GOLD, CardName.HIRELING), True)

    # 6 Or → encore DEVELOP ou CONVERT selon cible (7)
    mem.bought[CardName.GOLD] = 6
    phase = decide_phase(mem, g, plan)
    check("6 Or → pas FINISH", phase != Phase.FINISH, True)
    buy6 = choose_buy(g, 8, mem)
    check("$8 → Or ou Hireling", buy6 in (CardName.GOLD, CardName.HIRELING), True)

    # 7 Or → CONVERT mais Province bloquée sans assez de Colonies
    mem.bought[CardName.GOLD] = 7
    phase = decide_phase(mem, g, plan)
    check("7 Or → CONVERT", phase, Phase.CONVERT)
    check("0 Col → pas Province", allow_province(mem, g, plan, phase), False)
    check("$8 → Or/Hireling", choose_buy(g, 8, mem) in (CardName.GOLD, CardName.HIRELING), True)
    check("$11 → Colony", choose_buy(g, 11, mem), CardName.COLONY)

    # 5 Colonies + 7 Or → Province OK
    mem.bought[CardName.COLONY] = 5
    check("5 Col → Province OK", allow_province(mem, g, plan, Phase.CONVERT), True)

    # Hireling prioritaire après 3 Or
    mem.bought.clear()
    mem.bought[CardName.GOLD] = 3
    check("$6 Hireling apres 3 Or", choose_buy(g, 6, mem), CardName.HIRELING)

    # Soft-cap silver
    mem.bought.clear()
    mem.bought[CardName.SILVER] = 6
    mem.bought[CardName.GOLD] = 2
    check("silver soft-cap", choose_buy(g, 3, mem) != CardName.SILVER, True)

    print("LATE GREEN TESTS OK")


if __name__ == "__main__":
    main()
