"""Paramètres stratégiques ajustables (Elo / phases / caps)."""

from __future__ import annotations

from dopynion.data_model import CardName

# Caps d'achat par carte action / VP secondaires.
CAPS: dict[CardName, int] = {
    CardName.WITCH: 2,
    CardName.MILITIA: 1,
    CardName.BANDIT: 1,
    CardName.SMITHY: 1,
    CardName.HIRELING: 3,
    CardName.LABORATORY: 2,
    CardName.FESTIVAL: 2,
    CardName.LIBRARY: 2,
    CardName.COUNCILROOM: 1,
    CardName.MARKET: 4,  # multi-buy Jardins (audit Bowser : 3 Markets → 3 Jardins/tour)
    CardName.ADVENTURER: 1,
    CardName.VILLAGE: 1,
    CardName.FARMINGVILLAGE: 1,
    CardName.PORT: 2,  # chaque achat donne 2 Ports → jusqu'à 4
    CardName.CHAPEL: 1,
    CardName.MINE: 1,
    CardName.MONEYLENDER: 1,
    CardName.REMODEL: 1,
    CardName.BUREAUCRAT: 1,
    CardName.WORKSHOP: 2,  # gain ≤$4 (Jardin) + achats
    CardName.FEAST: 1,
    CardName.ARTIFICER: 2,
    CardName.MARQUIS: 1,
    CardName.DISTANTSHORE: 2,
    CardName.MAGNATE: 1,
    CardName.POACHER: 1,
    CardName.MAGPIE: 5,  # multiplication Jardins / rotation
    CardName.HARVEST: 1,
    CardName.GARDENS: 12,
    CardName.WOODCUTTER: 2,  # +1 achat pour multi-Jardins
}

# Fractions de piles (stocks ×5) — green plus TARDIF (tops ~t50–60).
FRAC_STOP_ACTIONS = 0.18
FRAC_DUCHY = 0.22
FRAC_GARDENS = 0.75
FRAC_ESTATE = 0.10
FRAC_COLONY_GREEN = 0.28
# Sous ces ratios, on FORCE le green même si l'éco est moyenne.
FRAC_COLONY_FORCE_GREEN = 0.40
FRAC_PROVINCE_FORCE_GREEN = 0.35
# Ancien seuil Province-en-course-Colonie (conservé pour compat).
FRAC_PROVINCE_OK_WITH_COLONY = 0.55

# Éco minimale avant conversion VP.
# Audit 6d81b59 : tops ~9–12 Or mais hits11 élevés ; Einstein 18 Or / 3 Colonies
# → il faut plus d'Or AVANT green ET un deck qui assemble $11 (pas juste stocker l'Or).
GOLD_MIN_FOR_GREEN = 5  # eco_power : Or + 2×Platine (+ silver/2)
GOLD_MIN_BM_GREEN = 4
# Cadence Colonie : viser densément $11 avant VP morts.
GOLD_TARGET_COLONY = 6
MAGPIE_BEFORE_GOLD = 1  # max Magpie tant que Or < GOLD_MIN_FOR_GREEN

# Écart de score estimé pour finish / stall.
LEAD_FINISH = 8
LEAD_STALL = -25

# Pondérations d'évaluation d'achat.
W_VP = 12.0
W_MONEY = 9.0
W_DRAW = 6.5
W_ACTIONS = 5.0
W_BUYS = 4.0
W_ATTACK = 8.0
W_TRASH_POWER = 7.0
W_PERM_DRAW = 14.0  # Hireling
W_SYNERGY = 3.0
W_OVERLOAD_PENALTY = 4.0

# Phases (fractions de piles VP restantes).
PHASE_EARLY = 0.70
PHASE_MID = 0.40
