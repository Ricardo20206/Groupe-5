"""Paramètres stratégiques ajustables (Elo / phases / caps)."""

from __future__ import annotations

from dopynion.data_model import CardName

# Caps d'achat par carte action / VP secondaires.
CAPS: dict[CardName, int] = {
    CardName.WITCH: 2,
    CardName.MILITIA: 1,
    CardName.BANDIT: 1,
    CardName.SMITHY: 1,
    CardName.HIRELING: 2,
    CardName.LABORATORY: 2,
    CardName.FESTIVAL: 2,
    CardName.LIBRARY: 1,
    CardName.COUNCILROOM: 1,
    CardName.MARKET: 1,
    CardName.VILLAGE: 1,
    CardName.FARMINGVILLAGE: 1,
    CardName.PORT: 1,
    CardName.CHAPEL: 1,
    CardName.MINE: 1,
    CardName.MONEYLENDER: 1,
    CardName.REMODEL: 1,
    CardName.BUREAUCRAT: 1,
    CardName.WORKSHOP: 1,
    CardName.FEAST: 1,
    CardName.ARTIFICER: 1,
    CardName.MARQUIS: 1,
    CardName.DISTANTSHORE: 1,
    CardName.GARDENS: 8,
}

# Fractions de la pile Province initiale (compatible stocks ×5).
FRAC_STOP_ACTIONS = 0.22
FRAC_DUCHY = 0.38
FRAC_GARDENS = 0.45
FRAC_ESTATE = 0.18
FRAC_COLONY_GREEN = 0.40  # Duché aussi si Colonies basses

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

# Phases (ratios de piles VP restantes, pas n° de tour).
PHASE_EARLY = 0.75   # > 75% provinces restantes
PHASE_MID = 0.40     # entre 40% et 75%
# sinon LATE
