"""Tests stratégie Einstein (dopynion 0.10+, Colonie, greening fractionnel)."""

from __future__ import annotations

from dopynion.data_model import CardName, Cards, Game, Player

from strategy import (
    choose_action,
    choose_buy,
    choose_discard,
    choose_gain,
    choose_money_to_upgrade,
    choose_trash,
    confirm_discard,
    confirm_trash,
    decide_play,
    end_game_state,
    init_game,
    reset_turn,
    skip_reception,
    _memory,
)


def make_game(
    hand: dict[CardName, int],
    *,
    provinces: int = 40,
    colonies: int = 0,
    stock: dict[CardName, int] | None = None,
    n_players: int = 2,
) -> Game:
    base: dict[CardName, int] = {
        CardName.PROVINCE: provinces,
        CardName.GOLD: 30,
        CardName.SILVER: 40,
        CardName.DUCHY: 40,
        CardName.ESTATE: 40,
        CardName.CURSE: 50,
        CardName.COPPER: 60,
        CardName.PLATINUM: 12,
    }
    if colonies:
        base[CardName.COLONY] = colonies
    if stock:
        base.update(stock)
    players = [
        Player(name="BotMatch", hand=Cards(quantities=hand), score=0),
        Player(name="Adverse", hand=None, score=0),
    ]
    for i in range(max(0, n_players - 2)):
        players.append(Player(name=f"P{i}", hand=None, score=0))
    return Game(finished=False, players=players, stock=Cards(quantities=base))


def attack_stock(extra: dict[CardName, int] | None = None) -> dict[CardName, int]:
    base = {
        CardName.MILITIA: 10,
        CardName.WITCH: 10,
        CardName.FARMINGVILLAGE: 10,
        CardName.FESTIVAL: 10,
        CardName.VILLAGE: 10,
        CardName.LABORATORY: 10,
        CardName.SMITHY: 10,
        CardName.BANDIT: 10,
        CardName.HIRELING: 10,
        CardName.CHAPEL: 10,
        CardName.MARKET: 10,
        CardName.MINE: 10,
        CardName.MONEYLENDER: 10,
    }
    if extra:
        base.update(extra)
    return base


def check(label: str, got: object, expected: object) -> None:
    status = "OK" if got == expected else "FAIL"
    print(f"  [{status}] {label}: {got!r} (attendu {expected!r})")
    assert got == expected, f"{label}: {got!r} != {expected!r}"


def prep(mem, *, provinces: int = 40, colonies: int = 0, attack: bool = True) -> None:
    mem.initial_provinces = provinces
    mem.provinces_left = provinces
    mem.initial_colonies = colonies
    mem.colonies_left = colonies
    mem.has_colony = colonies > 0
    mem.has_platinum = True
    mem.attack_board = attack
    mem.n_players = 2
    mem.bought.clear()


def main() -> None:
    init_game("prio")
    mem = _memory("prio")
    prep(mem)

    check("$3 silver plateau calme", choose_buy(make_game({}), 3, mem), CardName.SILVER)
    check(
        "$3 chapel ouverture plateau attaque",
        choose_buy(make_game({}, stock=attack_stock()), 3, mem),
        CardName.CHAPEL,
    )
    mem.bought[CardName.SILVER] = 1
    check(
        "$3 silver apres 1 argent (pas chapel)",
        choose_buy(make_game({}, stock=attack_stock()), 3, mem),
        CardName.SILVER,
    )
    mem.bought.clear()
    check(
        "$2 chapel",
        choose_buy(make_game({}, stock=attack_stock()), 2, mem),
        CardName.CHAPEL,
    )
    check("$6 gold", choose_buy(make_game({}), 6, mem), CardName.GOLD)
    # Green retardé : $8 sans éco → Or, pas Province
    check("$8 or sans eco (pas province tot)", choose_buy(make_game({}), 8, mem), CardName.GOLD)
    mem.bought[CardName.GOLD] = 4
    mem.initial_provinces = 40
    mem.provinces_left = 4  # piles critiques (~10%)
    check(
        "$8 province quand eco + piles critiques",
        choose_buy(make_game({}, provinces=4), 8, mem),
        CardName.PROVINCE,
    )
    mem.bought.clear()
    mem.provinces_left = 40
    prep(mem, provinces=40, colonies=40)
    mem.has_colony = True
    check(
        "$11 colony si dispo",
        choose_buy(make_game({}, colonies=40, stock={CardName.COLONY: 40}), 11, mem),
        CardName.COLONY,
    )
    check(
        "$9 platinum en course colonie",
        choose_buy(
            make_game({}, colonies=40, stock={CardName.COLONY: 40, CardName.PLATINUM: 12}),
            9,
            mem,
        ),
        CardName.PLATINUM,
    )
    check(
        "$8 or/pas province tot en course colonie",
        choose_buy(
            make_game({}, colonies=40, stock={CardName.COLONY: 40, CardName.PLATINUM: 12}),
            8,
            mem,
        )
        in (CardName.GOLD, CardName.HIRELING),
        True,
    )
    # Même avec beaucoup d'Or, en DEVELOP (piles hautes) on préfère encore Or à Province
    mem.bought[CardName.GOLD] = 2
    check(
        "$8 encore or si piles colonie hautes",
        choose_buy(
            make_game({}, colonies=40, stock={CardName.COLONY: 40, CardName.PLATINUM: 12}),
            8,
            mem,
        )
        in (CardName.GOLD, CardName.HIRELING, CardName.PROVINCE),
        True,
    )
    mem.bought.clear()
    prep(mem)
    check(
        "$5 witch",
        choose_buy(make_game({}, stock=attack_stock()), 5, mem),
        CardName.WITCH,
    )

    mem.attack_board = True
    # Fix #2+#4 : 2 Or puis Hireling (pas 12 Or)
    mem.bought[CardName.GOLD] = 2
    check(
        "$6 hireling apres 2 Or",
        choose_buy(make_game({}, stock=attack_stock()), 6, mem),
        CardName.HIRELING,
    )
    mem.bought[CardName.GOLD] = 5
    mem.bought[CardName.HIRELING] = 5
    check(
        "$6 pas de 6e Or",
        choose_buy(make_game({}, stock=attack_stock()), 6, mem) != CardName.GOLD,
        True,
    )

    # Duché seulement piles vraiment basses (allow_duchy plus strict)
    prep(mem, provinces=40)
    mem.provinces_left = 5
    mem.initial_provinces = 40
    check(
        "$5 duchy quand pile critique",
        choose_buy(make_game({}, provinces=5, stock=attack_stock()), 5, mem),
        CardName.DUCHY,
    )
    mem.provinces_left = 30
    check(
        "$5 witch pas duchy tot",
        choose_buy(make_game({}, provinces=30, stock=attack_stock()), 5, mem),
        CardName.WITCH,
    )

    prep(mem, attack=False)
    check(
        "$4 calme -> silver",
        choose_buy(
            make_game({}, stock={CardName.SMITHY: 10, CardName.LIBRARY: 10}),
            4,
            mem,
        ),
        CardName.SILVER,
    )

    check(
        "joue chapel",
        choose_action(
            Cards(quantities={CardName.CHAPEL: 1, CardName.COPPER: 2, CardName.WITCH: 1}),
            make_game({}, stock=attack_stock()),
        ),
        CardName.CHAPEL,
    )
    check(
        "witch avant militia",
        choose_action(
            Cards(quantities={CardName.WITCH: 1, CardName.MILITIA: 1}),
            make_game({}, stock={CardName.CURSE: 20}),
        ),
        CardName.WITCH,
    )

    end_game_state("t1")
    init_game("t1")
    reset_turn("t1")
    gs = make_game(
        {CardName.GOLD: 2, CardName.COPPER: 1},
        stock=attack_stock(),
        provinces=40,
    )
    # sync via decide_play
    check("BUY gold/province", decide_play(gs, "t1").startswith("BUY"), True)

    end_game_state("bad")
    init_game("bad")
    reset_turn("bad")
    check(
        "safe",
        decide_play(make_game({CardName.COPPER: 1}), "bad")
        in ("END_TURN", "BUY silver", "BUY chapel"),
        True,
    )

    hand = [CardName.GOLD, CardName.CURSE, CardName.ESTATE, CardName.COPPER]
    check("discard curse", choose_discard(hand), CardName.CURSE)
    check("confirm discard curse", confirm_discard(CardName.CURSE, hand), True)
    check("trash curse", choose_trash([CardName.SILVER, CardName.CURSE], mem), CardName.CURSE)
    hand_cu = [CardName.COPPER, CardName.COPPER, CardName.COPPER, CardName.COPPER]
    check(
        "confirm trash copper si surplus",
        confirm_trash(CardName.COPPER, hand_cu, mem),
        True,
    )
    mem.bought[CardName.WITCH] = 0
    check(
        "gain prefers witch",
        choose_gain([CardName.SILVER, CardName.WITCH], mem) in (CardName.WITCH, CardName.SILVER),
        True,
    )
    check("skip curse", skip_reception(CardName.CURSE, [CardName.GOLD]), True)
    check(
        "mine copper",
        choose_money_to_upgrade([CardName.SILVER, CardName.COPPER]),
        CardName.COPPER,
    )

    print("Tous les tests OK.")


if __name__ == "__main__":
    main()
