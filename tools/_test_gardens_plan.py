"""Tests ciblés sélecteur Jardins / multi-gain (pas de déploiement)."""

from __future__ import annotations

from dopynion.data_model import CardName, Cards, Game, Player

from engine.buy import choose_buy
from engine.endgame import Plan, gardens_engine_strength, select_plan
from strategy import _memory, init_game


def make_game(stock: dict[CardName, int], colonies: int = 40) -> Game:
    base = {
        CardName.PROVINCE: 40,
        CardName.COLONY: colonies,
        CardName.GOLD: 30,
        CardName.SILVER: 40,
        CardName.DUCHY: 40,
        CardName.ESTATE: 40,
        CardName.CURSE: 50,
        CardName.COPPER: 60,
        CardName.PLATINUM: 12,
        CardName.GARDENS: 12,
    }
    base.update(stock)
    if colonies <= 0:
        base.pop(CardName.COLONY, None)
    players = [
        Player(name="BotMatch", hand=Cards(quantities={}), score=0),
        Player(name="Adverse", hand=None, score=0),
    ]
    return Game(finished=False, players=players, stock=Cards(quantities=base))


def prep(mem, colonies=40, gardens=True):
    mem.initial_provinces = 40
    mem.provinces_left = 40
    mem.initial_colonies = colonies
    mem.colonies_left = colonies
    mem.has_colony = colonies > 0
    mem.has_platinum = True
    mem.gardens_board = gardens
    mem.attack_board = False
    mem.n_players = 2
    mem.bought.clear()


def check(label, got, expected):
    ok = got == expected
    print(f"  [{'OK' if ok else 'FAIL'}] {label}: {got!r} (attendu {expected!r})")
    assert ok, label


def main():
    init_game("gplan")
    mem = _memory("gplan")

    # Magpie seul + Colonie → COLONY (pas HYBRID)
    prep(mem)
    g = make_game({CardName.MAGPIE: 10, CardName.GARDENS: 12})
    check("magpie seul → COLONY", select_plan(mem, g), Plan.COLONY)

    # Market + Gardens + Colony → HYBRID ou GARDENS (engine >= 3? Market=2, need more)
    # Market alone = 2, soft. Market+Port = 3
    g2 = make_game({CardName.MARKET: 10, CardName.PORT: 10, CardName.GARDENS: 12})
    print("  engine market+port", gardens_engine_strength(g2))
    plan2 = select_plan(mem, g2)
    print("  plan market+port+colony", plan2)
    assert plan2 in (Plan.HYBRID, Plan.GARDENS, Plan.COLONY)

    # Workshop+Festival = 5 → strong hybrid
    g3 = make_game(
        {CardName.WORKSHOP: 10, CardName.FESTIVAL: 10, CardName.GARDENS: 12}
    )
    print("  engine ws+fest", gardens_engine_strength(g3))
    plan3 = select_plan(mem, g3)
    check("ws+fest → HYBRID ou GARDENS", plan3 in (Plan.HYBRID, Plan.GARDENS), True)

    # Sans colonie + gardens → GARDENS
    prep(mem, colonies=0)
    g4 = make_game({CardName.MARKET: 10, CardName.GARDENS: 12}, colonies=0)
    mem.has_colony = False
    check("sans colonie → GARDENS", select_plan(mem, g4), Plan.GARDENS)

    # Achat Market en plan Jardins à $5
    prep(mem, colonies=0)
    mem.has_colony = False
    mem.bought[CardName.GOLD] = 2
    buy = choose_buy(
        make_game({CardName.MARKET: 10, CardName.GARDENS: 12, CardName.LABORATORY: 10}, colonies=0),
        5,
        mem,
    )
    check("$5 gardens → Market", buy, CardName.MARKET)

    # Workshop gain hook
    from engine.hooks import choose_gain

    prep(mem, colonies=0)
    mem.bought[CardName.WORKSHOP] = 1
    mem.gardens_board = True
    gained = choose_gain(
        [CardName.SILVER, CardName.GARDENS, CardName.ESTATE], mem
    )
    check("Workshop gain → Gardens", gained, CardName.GARDENS)

    # Action order: Market before Workshop
    from engine.action import choose_action

    hand = Cards(
        quantities={CardName.MARKET: 1, CardName.WORKSHOP: 1, CardName.GOLD: 1}
    )
    g5 = make_game({CardName.MARKET: 10, CardName.WORKSHOP: 10, CardName.GARDENS: 12})
    act = choose_action(hand, g5)
    check("Market avant Workshop", act, CardName.MARKET)

    print("ALL GARDENS PLAN TESTS OK")


if __name__ == "__main__":
    main()
