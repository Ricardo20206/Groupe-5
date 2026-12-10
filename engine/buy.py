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
    gardens_engine_strength,
    gardens_marginal_vp,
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
    provinces_left = stock_qty(game.stock, CardName.PROVINCE)
    colonies_left = stock_qty(game.stock, CardName.COLONY)
    init_p = mem.initial_provinces or provinces_left or 40
    stop_frac = cfg.FRAC_STOP_ACTIONS - (0.03 if mem.n_players >= 3 else 0.0)
    stop_at = max(2, int(init_p * stop_frac))

    plan = select_plan(mem, game)
    phase = decide_phase(mem, game, plan)
    power = eco_power(mem)

    # $0 : padding Cuivre en plan Jardins (audit Bowser : 21 Cuivres pour taille deck)
    if money < 0:
        return None
    if money == 0:
        if (
            plan in (Plan.GARDENS, Plan.HYBRID)
            and bought(mem, CardName.GARDENS) >= 3
            and can_buy(game, CardName.COPPER)
            and phase in (Phase.CONVERT, Phase.FINISH)
        ):
            return CardName.COPPER
        return None

    def _return(card: CardName | None) -> CardName | None:
        try:
            from engine.logging_decisions import log_decision

            log_decision(
                {
                    "money": money,
                    "plan": plan.value,
                    "phase": phase.value,
                    "eco_power": power,
                    "buy": None if card is None else card.value,
                    "gold": bought(mem, CardName.GOLD),
                    "colony": bought(mem, CardName.COLONY),
                    "province": bought(mem, CardName.PROVINCE),
                    "gardens": bought(mem, CardName.GARDENS),
                }
            )
        except Exception:
            pass
        return card

    # =====================================================================
    # PLAN GARDENS — flood + hybride Alves (Colonie/Platine/Hireling TÔT)
    # Audit 0/7 vs Alves : pur Jardins (0 Col) perd contre hybride Alves.
    # =====================================================================
    if plan == Plan.GARDENS:
        g_have = bought(mem, CardName.GARDENS)
        gold_have = bought(mem, CardName.GOLD)
        plat_have = bought(mem, CardName.PLATINUM)
        hire_have = bought(mem, CardName.HIRELING)
        g_left = stock_qty(game.stock, CardName.GARDENS)
        hybrid_ready = (
            g_have >= cfg.GARDENS_BEFORE_HYBRID
            or g_left <= 6
            or phase == Phase.FINISH
            or not can_buy(game, CardName.GARDENS)
        )

        # $11 Colonie dès hybride — prioritaire sur tout
        if money >= 11 and can_buy(game, CardName.COLONY) and hybrid_ready:
            return _return(CardName.COLONY)

        # $9 Platine dès 4 Jardins / 2 Or — Alves ~6–8 Platine même en Jardins
        if money >= 9 and can_buy(game, CardName.PLATINUM) and (
            hybrid_ready
            or gold_have >= cfg.GARDENS_MAX_GOLD
            or plat_have < 2 and g_have >= 3
        ):
            return _return(CardName.PLATINUM)

        allow_g_actions = provinces_left > stop_at and not action_overload(mem)
        if phase == Phase.FINISH:
            allow_g_actions = g_have < 20

        # Hireling $6 en hybride (Alves 4–6 Hireling sur boards Jardins)
        if (
            hybrid_ready
            and money >= 6
            and under_cap(mem, CardName.HIRELING)
            and can_buy(game, CardName.HIRELING)
            and hire_have < 5
            and (gold_have >= 1 or plat_have >= 1 or bought(mem, CardName.SILVER) >= 3)
        ):
            return _return(CardName.HIRELING)

        if (
            allow_g_actions
            and money >= 6
            and under_cap(mem, CardName.MARQUIS)
            and can_buy(game, CardName.MARQUIS)
        ):
            return _return(CardName.MARQUIS)

        if (
            money >= 6
            and gold_have < cfg.GARDENS_MAX_GOLD
            and can_buy(game, CardName.GOLD)
            and (
                bought(mem, CardName.ARTIFICER)
                + bought(mem, CardName.MARQUIS)
                + bought(mem, CardName.MARKET)
                + bought(mem, CardName.FESTIVAL)
                >= 1
                or bought(mem, CardName.SILVER) >= 3
            )
        ):
            return _return(CardName.GOLD)

        # DistantShore $5+ : splash VP (Alves)
        if (
            hybrid_ready
            and money >= 5
            and under_cap(mem, CardName.DISTANTSHORE)
            and can_buy(game, CardName.DISTANTSHORE)
            and bought(mem, CardName.DISTANTSHORE) < 2
        ):
            return _return(CardName.DISTANTSHORE)

        if (
            allow_g_actions
            and money >= 5
            and under_cap(mem, CardName.ARTIFICER)
            and can_buy(game, CardName.ARTIFICER)
        ):
            return _return(CardName.ARTIFICER)

        if (
            allow_g_actions
            and money >= 5
            and under_cap(mem, CardName.MARKET)
            and can_buy(game, CardName.MARKET)
        ):
            return _return(CardName.MARKET)
        if (
            allow_g_actions
            and money >= 5
            and under_cap(mem, CardName.FESTIVAL)
            and can_buy(game, CardName.FESTIVAL)
        ):
            return _return(CardName.FESTIVAL)

        # Jardins : si hybride et $8+ libre, préférer attendre Colonie — sinon flood
        if money >= 4 and under_cap(mem, CardName.GARDENS) and can_buy(game, CardName.GARDENS):
            # En hybride avec gros $ : ne pas filler Jardins à $8–10 (garder pour Platine)
            if hybrid_ready and money >= 8 and can_buy(game, CardName.PLATINUM):
                return _return(CardName.PLATINUM)
            if (
                phase in (Phase.CONVERT, Phase.FINISH)
                or bought(mem, CardName.ARTIFICER)
                + bought(mem, CardName.MARQUIS)
                + bought(mem, CardName.MARKET)
                + bought(mem, CardName.WORKSHOP)
                + bought(mem, CardName.WOODCUTTER)
                >= 1
                or g_have >= 1
                or bought(mem, CardName.SILVER) >= 1
            ):
                return _return(CardName.GARDENS)

        if (
            allow_g_actions
            and money >= 3
            and under_cap(mem, CardName.WORKSHOP)
            and can_buy(game, CardName.WORKSHOP)
        ):
            return _return(CardName.WORKSHOP)
        if (
            allow_g_actions
            and money >= 3
            and under_cap(mem, CardName.WOODCUTTER)
            and can_buy(game, CardName.WOODCUTTER)
        ):
            return _return(CardName.WOODCUTTER)

        if (
            money >= 3
            and can_buy(game, CardName.SILVER)
            and bought(mem, CardName.SILVER) < cfg.GARDENS_SILVER_CAP
        ):
            return _return(CardName.SILVER)
        if money >= 2 and can_buy(game, CardName.ESTATE) and (
            g_have >= 1 or phase in (Phase.CONVERT, Phase.FINISH)
        ):
            return _return(CardName.ESTATE)
        if money >= 0 and can_buy(game, CardName.COPPER) and (
            g_have >= 1 or phase in (Phase.CONVERT, Phase.FINISH)
        ):
            return _return(CardName.COPPER)
        return _return(None)

    # --- Colonie / Platine BM — Alves densifie Platine (~7) puis Colonies ---
    if money >= 11 and can_buy(game, CardName.COLONY):
        return _return(CardName.COLONY)

    colony_race = mem.has_colony and colonies_left > max(
        2, int((mem.initial_colonies or 40) * 0.05)
    )

    # Platine agressif $9 (Alves ~7 Platine) — dès qu'on a un début d'éco
    if money >= 9 and can_buy(game, CardName.PLATINUM):
        plat_have = bought(mem, CardName.PLATINUM)
        if plat_have < cfg.PLATINUM_TARGET and (
            mem.has_colony
            or bought(mem, CardName.GOLD) >= 1
            or bought(mem, CardName.SILVER) >= 2
            or bought(mem, CardName.HIRELING) >= 1
            or phase != Phase.DEVELOP
        ):
            return _return(CardName.PLATINUM)

    # --- Province : bloquée tant que Colonies < seuil (fix #3) ---
    cols_owned = bought(mem, CardName.COLONY)
    if money >= 8 and can_buy(game, CardName.PROVINCE):
        if allow_province(mem, game, plan, phase):
            if colony_race and money >= 9 and can_buy(game, CardName.PLATINUM):
                return _return(CardName.PLATINUM)
            if colony_race and cols_owned < cfg.COLONY_BEFORE_PROVINCE:
                pass
            elif (
                colony_race
                and bought(mem, CardName.GOLD) < cfg.GOLD_HARD_CAP
                and power < cfg.GOLD_TARGET_COLONY
                and phase != Phase.FINISH
            ):
                pass
            else:
                return _return(CardName.PROVINCE)

    # --- $6+ : 2 Or puis Hireling/Marquis/Market — JAMAIS pile d'Or (fix #2+#4) ---
    if money >= 6:
        colony_focus = plan in (Plan.COLONY, Plan.HYBRID) or colony_race
        gold_have = bought(mem, CardName.GOLD)
        hire_have = bought(mem, CardName.HIRELING)
        plat_have = bought(mem, CardName.PLATINUM)
        can_hire = (
            provinces_left > stop_at
            and under_cap(mem, CardName.HIRELING)
            and can_buy(game, CardName.HIRELING)
            and (
                gold_have >= 1
                or bought(mem, CardName.SILVER) >= 2
                or plat_have >= 1
            )
        )
        # 1) Max 2 Or de base
        if gold_have < cfg.GOLD_BEFORE_HIRELING and can_buy(game, CardName.GOLD):
            return _return(CardName.GOLD)
        # 2) Hireling empilé (Alves 4–6) avant Marquis/Or
        if can_hire and hire_have < 2:
            return _return(CardName.HIRELING)
        if (
            can_hire
            and hire_have < 5
            and gold_have >= cfg.GOLD_BEFORE_HIRELING
            and (colony_focus or plan == Plan.BM)
        ):
            return _return(CardName.HIRELING)
        # 3) Marquis : multi-Colonie (prioritaire sur Or)
        if (
            provinces_left > stop_at
            and under_cap(mem, CardName.MARQUIS)
            and can_buy(game, CardName.MARQUIS)
            and (colony_focus or plan == Plan.BM)
            and gold_have >= cfg.GOLD_BEFORE_HIRELING
        ):
            return _return(CardName.MARQUIS)
        # 4) Market multi-buy
        if (
            provinces_left > stop_at
            and under_cap(mem, CardName.MARKET)
            and can_buy(game, CardName.MARKET)
            and bought(mem, CardName.MARKET) < 3
            and colony_focus
            and gold_have >= cfg.GOLD_BEFORE_HIRELING
        ):
            return _return(CardName.MARKET)
        # 5) Adventurer
        if (
            provinces_left > stop_at
            and under_cap(mem, CardName.ADVENTURER)
            and can_buy(game, CardName.ADVENTURER)
            and gold_have >= 2
            and plan in (Plan.COLONY, Plan.HYBRID, Plan.BM)
            and bought(mem, CardName.ADVENTURER) < 2
            and (hire_have >= 2 or not can_buy(game, CardName.HIRELING))
        ):
            return _return(CardName.ADVENTURER)
        # 6) Or seulement sous HARD_CAP et sous cible éco
        want_more_gold = (
            gold_have < cfg.GOLD_HARD_CAP
            and power < (
                cfg.GOLD_TARGET_COLONY if colony_focus else cfg.GOLD_MIN_FOR_GREEN
            )
            and plat_have < 2
        )
        if want_more_gold and can_buy(game, CardName.GOLD):
            return _return(CardName.GOLD)
        # 7) Hireling restants — pas de 6e+ Or
        if can_hire and hire_have < 5 and (colony_focus or plan == Plan.BM):
            return _return(CardName.HIRELING)

    # --- Duché selon phase --------------------------------
    if money >= 5 and allow_duchy(mem, phase) and can_buy(game, CardName.DUCHY):
        return _return(CardName.DUCHY)
    if (
        money >= 5
        and mem.has_colony
        and colonies_left
        <= max(3, int((mem.initial_colonies or 40) * cfg.FRAC_COLONY_GREEN))
        and can_buy(game, CardName.DUCHY)
    ):
        return _return(CardName.DUCHY)

    allow_actions = provinces_left > stop_at and not action_overload(mem)
    if phase == Phase.FINISH:
        allow_actions = False

    # Witch : tops en jouent 2–5 ; 1 tôt puis 2e après Or minimum
    witch_cap = 1 if (plan in (Plan.COLONY, Plan.HYBRID) and power < cfg.GOLD_MIN_FOR_GREEN) else 2
    if (
        allow_actions
        and money >= 5
        and mem.curses_left > 0
        and bought(mem, CardName.WITCH) < witch_cap
        and under_cap(mem, CardName.WITCH)
        and can_buy(game, CardName.WITCH)
    ):
        return _return(CardName.WITCH)

    # Artificer $5 : +1 carte/+1 action/+$1 + gain (Toulousain très joué)
    if (
        allow_actions
        and money >= 5
        and money < 6
        and under_cap(mem, CardName.ARTIFICER)
        and can_buy(game, CardName.ARTIFICER)
        and bought(mem, CardName.ARTIFICER) < (3 if plan in (Plan.GARDENS, Plan.HYBRID) else 2)
        and (
            plan in (Plan.GARDENS, Plan.HYBRID)
            or bought(mem, CardName.GOLD) >= 1
            or bought(mem, CardName.HIRELING) >= 1
        )
    ):
        return _return(CardName.ARTIFICER)

    # Village d'attaque (FarmingVillage / Village) si Witch déjà là — tops Toulousain
    if (
        allow_actions
        and money >= 4
        and bought(mem, CardName.WITCH) >= 1
        and plan in (Plan.COLONY, Plan.HYBRID, Plan.BM)
    ):
        for village in (CardName.FARMINGVILLAGE, CardName.VILLAGE, CardName.PORT):
            if (
                under_cap(mem, village)
                and can_buy(game, village)
                and bought(mem, village) < 2
                and card_cost(village) <= money
            ):
                # Port $4 : 1 achat = 2 Ports — OK ; FarmingVillage $4
                if village == CardName.PORT and money < 4:
                    continue
                if money >= 5 and can_buy(game, CardName.GOLD) and power < cfg.GOLD_MIN_FOR_GREEN:
                    break  # laisser $5+ pour suite, villages à $4
                if money <= 4 or village != CardName.PORT:
                    return _return(village)

    # Market en course Colonie : 1–2 copies pour multi-Colonie (Empire ~1.3 Market)
    if (
        allow_actions
        and money >= 5
        and plan in (Plan.COLONY, Plan.HYBRID)
        and under_cap(mem, CardName.MARKET)
        and can_buy(game, CardName.MARKET)
        and bought(mem, CardName.MARKET) < (2 if power >= cfg.GOLD_MIN_FOR_GREEN else 1)
        and power >= 3
        and not (can_buy(game, CardName.GOLD) and power < cfg.GOLD_TARGET_COLONY and money >= 6)
    ):
        return _return(CardName.MARKET)

    # --- Moteur multi-gain Jardins (Market/Festival/Workshop/Woodcutter) ---
    # Preuve : Bowser 3×Market → 3 Jardins/tour ; KOOPA Festival → 2 Jardins/tour
    eng = gardens_engine_strength(game)
    gardens_focus = plan in (Plan.GARDENS, Plan.HYBRID)
    if allow_actions and gardens_focus:
        # Market $5 : +1 carte +1 action +$1 +1 achat — pièce maîtresse multi-Jardins
        market_cap = 4 if plan == Plan.GARDENS else (3 if power >= cfg.GOLD_MIN_FOR_GREEN else 1)
        if (
            money >= 5
            and under_cap(mem, CardName.MARKET)
            and can_buy(game, CardName.MARKET)
            and bought(mem, CardName.MARKET) < market_cap
            and (plan == Plan.GARDENS or power >= 3 or bought(mem, CardName.GARDENS) >= 1)
        ):
            return _return(CardName.MARKET)
        # Festival $5 : +2 actions +$2 +1 achat
        fest_cap = 2 if plan == Plan.GARDENS else 1
        if (
            money >= 5
            and under_cap(mem, CardName.FESTIVAL)
            and can_buy(game, CardName.FESTIVAL)
            and bought(mem, CardName.FESTIVAL) < fest_cap
            and (plan == Plan.GARDENS or power >= 3)
        ):
            return _return(CardName.FESTIVAL)
        # Workshop $3 : gain gratuit Jardin (≤$4) → potentiel 3 Jardins/tour avec +buys
        ws_want = 2 if plan == Plan.GARDENS or eng >= 4 else 1
        if (
            money >= 3
            and money < 6
            and under_cap(mem, CardName.WORKSHOP)
            and can_buy(game, CardName.WORKSHOP)
            and bought(mem, CardName.WORKSHOP) < ws_want
            and (plan == Plan.GARDENS or bought(mem, CardName.GOLD) >= 2)
        ):
            return _return(CardName.WORKSHOP)
        # Woodcutter $3 : +1 achat +$2
        wc_want = 2 if plan == Plan.GARDENS else 1
        if (
            money >= 3
            and money < 6
            and under_cap(mem, CardName.WOODCUTTER)
            and can_buy(game, CardName.WOODCUTTER)
            and bought(mem, CardName.WOODCUTTER) < wc_want
            and (plan == Plan.GARDENS or bought(mem, CardName.GOLD) >= 2)
        ):
            return _return(CardName.WOODCUTTER)

    # Laboratory après 2 Or : +2 cartes → assemble mieux Or/Argent pour $11
    if (
        allow_actions
        and money >= 5
        and bought(mem, CardName.GOLD) >= 2
        and under_cap(mem, CardName.LABORATORY)
        and can_buy(game, CardName.LABORATORY)
        and plan in (Plan.COLONY, Plan.HYBRID, Plan.BM)
    ):
        return _return(CardName.LABORATORY)

    # Jardins : seulement après moteur multi-buy (pas dès t12 comme les défaites G5)
    buy_engine_have = (
        bought(mem, CardName.MARKET)
        + bought(mem, CardName.FESTIVAL)
        + bought(mem, CardName.WORKSHOP)
        + bought(mem, CardName.WOODCUTTER)
    )
    if (
        money >= 4
        and plan == Plan.GARDENS
        and under_cap(mem, CardName.GARDENS)
        and can_buy(game, CardName.GARDENS)
        and phase in (Phase.CONVERT, Phase.FINISH)
        and (buy_engine_have >= 1 or power >= 3 or bought(mem, CardName.GARDENS) >= 2)
    ):
        return _return(CardName.GARDENS)
    hybrid_gardens_ready = (
        power >= cfg.GOLD_TARGET_COLONY
        and buy_engine_have >= 1
    ) or (
        power >= cfg.GOLD_MIN_FOR_GREEN
        and buy_engine_have >= 2
        and cols_owned >= cfg.COLONY_BEFORE_PROVINCE
    )
    if (
        money >= 4
        and plan == Plan.HYBRID
        and under_cap(mem, CardName.GARDENS)
        and can_buy(game, CardName.GARDENS)
        and hybrid_gardens_ready
        and phase in (Phase.CONVERT, Phase.FINISH)
        and (money < 6 or not can_buy(game, CardName.GOLD) or power >= cfg.GOLD_TARGET_COLONY)
    ):
        return _return(CardName.GARDENS)

    # Magpie : max 1 en course Colonie tant que Or faible (évite dilution)
    magpie_cap_soft = 3 if plan == Plan.GARDENS else cfg.MAGPIE_BEFORE_GOLD
    if plan == Plan.HYBRID and power >= cfg.GOLD_MIN_FOR_GREEN:
        magpie_cap_soft = 2
    if power >= cfg.GOLD_TARGET_COLONY and plan == Plan.GARDENS:
        magpie_cap_soft = 4
    if (
        allow_actions
        and money == 4
        and under_cap(mem, CardName.MAGPIE)
        and can_buy(game, CardName.MAGPIE)
        and bought(mem, CardName.MAGPIE) < magpie_cap_soft
        and plan in (Plan.GARDENS, Plan.HYBRID, Plan.BM)
    ):
        # En COLONY pur : skip Magpie jusqu'à Or dense
        if plan != Plan.COLONY or power >= cfg.GOLD_MIN_FOR_GREEN:
            return _return(CardName.MAGPIE)

    # Port $4 : gardens/hybrid ou besoin village ; 1 achat = 2 Ports
    if (
        allow_actions
        and money >= 4
        and under_cap(mem, CardName.PORT)
        and can_buy(game, CardName.PORT)
        and (
            plan in (Plan.GARDENS, Plan.HYBRID)
            or need_village(mem)
            or bought(mem, CardName.WITCH) + bought(mem, CardName.MILITIA) >= 1
        )
    ):
        return _return(CardName.PORT)

    # Militia hard $4 attaque
    if (
        allow_actions
        and money >= 4
        and mem.attack_board
        and under_cap(mem, CardName.MILITIA)
        and can_buy(game, CardName.MILITIA)
        and bought(mem, CardName.MILITIA) < 1
    ):
        return _return(CardName.MILITIA)

    # Chapelle $2 / ouverture $3 (attaque, jardins, ou board trash utile)
    if money == 2 and under_cap(mem, CardName.CHAPEL) and can_buy(game, CardName.CHAPEL):
        return _return(CardName.CHAPEL)
    if (
        money == 3
        and under_cap(mem, CardName.CHAPEL)
        and can_buy(game, CardName.CHAPEL)
        and bought(mem, CardName.SILVER) == 0
        and bought(mem, CardName.GOLD) == 0
        and bought(mem, CardName.CHAPEL) == 0
        and (
            mem.attack_board
            or plan in (Plan.GARDENS, Plan.HYBRID, Plan.COLONY)
        )
    ):
        return _return(CardName.CHAPEL)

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
            if plan not in (Plan.GARDENS, Plan.HYBRID):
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

        if not need_village(mem) and plan not in (Plan.GARDENS, Plan.HYBRID):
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
        # En plan Jardins, garder Market/Festival/Workshop/Woodcutter dans le splash
        if plan in (Plan.GARDENS, Plan.HYBRID):
            for must in (
                CardName.MARKET,
                CardName.FESTIVAL,
                CardName.WORKSHOP,
                CardName.WOODCUTTER,
            ):
                if (
                    must not in cands
                    and can_buy(game, must)
                    and under_cap(mem, must)
                    and card_cost(must) <= money
                ):
                    cands.append(must)

        if cands:
            best = max(cands, key=lambda c: buy_score(c, mem, money, plan=plan.value))
            if buy_score(best, mem, money, plan=plan.value) >= buy_score(
                CardName.SILVER, mem, money, plan=plan.value
            ) + 1:
                return _return(best)

    # Soft-cap Argent : tops n'en spam pas 25–35 (défaites G5)
    if (
        money >= 3
        and can_buy(game, CardName.SILVER)
        and bought(mem, CardName.SILVER) < cfg.SILVER_SOFT_CAP
    ):
        return _return(CardName.SILVER)
    if (
        money >= 3
        and can_buy(game, CardName.SILVER)
        and bought(mem, CardName.SILVER) >= cfg.SILVER_SOFT_CAP
        and bought(mem, CardName.GOLD) < 2
    ):
        # Encore tôt sans Or : 1–2 Silver de plus max
        if bought(mem, CardName.SILVER) < cfg.SILVER_SOFT_CAP + 2:
            return _return(CardName.SILVER)

    # Domaines : presque jamais hors plan Jardins / finish
    if money >= 2 and can_buy(game, CardName.ESTATE) and allow_estate(mem, plan, phase):
        return _return(CardName.ESTATE)

    return _return(None)
