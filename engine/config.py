"""Paramètres stratégiques ajustables (Elo / phases / caps)."""

from __future__ import annotations

from dopynion.data_model import CardName

# Caps d'achat par carte action / VP secondaires.
CAPS: dict[CardName, int] = {
    CardName.WITCH: 2,
    CardName.MILITIA: 1,
    CardName.BANDIT: 1,
    CardName.SMITHY: 1,
    CardName.HIRELING: 5,
    CardName.LABORATORY: 2,
    CardName.FESTIVAL: 2,
    CardName.LIBRARY: 2,
    CardName.COUNCILROOM: 1,
    CardName.MARKET: 5,  # multi-buy Colonie / Jardins
    CardName.ADVENTURER: 2,
    CardName.VILLAGE: 2,
    CardName.FARMINGVILLAGE: 2,
    CardName.PORT: 2,
    CardName.CHAPEL: 1,
    CardName.MINE: 1,
    CardName.MONEYLENDER: 1,
    CardName.REMODEL: 1,
    CardName.BUREAUCRAT: 1,
    CardName.WORKSHOP: 2,
    CardName.FEAST: 1,
    CardName.ARTIFICER: 4,
    CardName.MARQUIS: 4,  # multi-buy BM + Jardins
    CardName.DISTANTSHORE: 2,
    CardName.MAGNATE: 2,
    CardName.POACHER: 1,
    CardName.MAGPIE: 5,
    CardName.HARVEST: 1,
    CardName.GARDENS: 28,  # tops 17–55 Jardins
    CardName.WOODCUTTER: 3,
}

# Fractions de piles (stocks ×5) — green TARDIF comme les tops (~t55–65).
FRAC_STOP_ACTIONS = 0.15
FRAC_DUCHY = 0.18
FRAC_GARDENS = 0.75
FRAC_ESTATE = 0.10
FRAC_COLONY_GREEN = 0.18
# Force green seulement quand pile Colonie vraiment basse (tops ~t58+)
FRAC_COLONY_FORCE_GREEN = 0.18
FRAC_PROVINCE_FORCE_GREEN = 0.22
FRAC_PROVINCE_OK_WITH_COLONY = 0.35

# Éco : Or limité, Platine/Hireling pour $11 (audit 2026-12-10).
# eco_power = Or + 2×Platine + (silver-2)//2
GOLD_MIN_FOR_GREEN = 5
GOLD_MIN_BM_GREEN = 4
GOLD_TARGET_COLONY = 5
GOLD_BEFORE_HIRELING = 2
# Dur : jamais 12–27 Or (G5 test vs Alves/Empire)
GOLD_HARD_CAP = 5

# Provinces interdites tant que Colonies < seuil
COLONY_BEFORE_PROVINCE = 8

SILVER_SOFT_CAP = 6

# Plan Jardins — hybride TÔT (Alves : Jardins + Platine/Colonie, pas pur)
GARDENS_MAX_GOLD = 2
GARDENS_SILVER_CAP = 12
GARDENS_BEFORE_HYBRID = 4  # audit vs Alves : dès 4 Jardins ouvrir $9/$11
MAGPIE_BEFORE_GOLD = 1
# Platine cible hors Jardins (Alves ~7 Platine / partie)
PLATINUM_TARGET = 6

LEAD_FINISH = 8
LEAD_STALL = -25

W_VP = 12.0
W_MONEY = 9.0
W_DRAW = 6.5
W_ACTIONS = 5.0
W_BUYS = 4.0
W_ATTACK = 8.0
W_TRASH_POWER = 7.0
W_PERM_DRAW = 14.0
W_SYNERGY = 3.0
W_OVERLOAD_PENALTY = 4.0

PHASE_EARLY = 0.70
PHASE_MID = 0.40
