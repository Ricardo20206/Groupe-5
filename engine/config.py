"""Paramètres stratégiques ajustables (Elo / phases / caps)."""

from __future__ import annotations

from dopynion.data_model import CardName

# Caps d'achat par carte action / VP secondaires.
CAPS: dict[CardName, int] = {
    CardName.WITCH: 2,
    CardName.MILITIA: 1,
    CardName.BANDIT: 1,
    CardName.SMITHY: 1,
    CardName.HIRELING: 3,  # tops Empire/Mario ~2–3 Hireling pour assembler $11
    CardName.LABORATORY: 2,
    CardName.FESTIVAL: 2,
    CardName.LIBRARY: 2,
    CardName.COUNCILROOM: 1,
    CardName.MARKET: 4,  # multi-buy Jardins (audit Bowser : 3 Markets → 3 Jardins/tour)
    CardName.ADVENTURER: 1,
    CardName.VILLAGE: 2,
    CardName.FARMINGVILLAGE: 2,  # tops Toulousain : Witch + FarmingVillage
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

# Fractions de piles (stocks ×5) — green TARDIF comme les tops (~t55–65).
FRAC_STOP_ACTIONS = 0.15
FRAC_DUCHY = 0.18
FRAC_GARDENS = 0.75
FRAC_ESTATE = 0.10
FRAC_COLONY_GREEN = 0.22
# Sous ces ratios, on FORCE le green même si l'éco est moyenne.
FRAC_COLONY_FORCE_GREEN = 0.22  # ~22% Colonies restantes (audit : tops ~t58+)
FRAC_PROVINCE_FORCE_GREEN = 0.25
# Ancien seuil Province-en-course-Colonie (conservé pour compat).
FRAC_PROVINCE_OK_WITH_COLONY = 0.40

# Éco minimale avant conversion VP.
# Audit défaites G5 2026-12-08 : tops ~8 Or + 10–13 Col ; G5 ~3–4 Col + Provinces tôt.
# eco_power = Or + 2×Platine + (silver-2)//2
GOLD_MIN_FOR_GREEN = 6
GOLD_MIN_BM_GREEN = 5
# Densité $11 avant Provinces mortes (Empire Remake ~8 Or / 11 Col).
GOLD_TARGET_COLONY = 8
# Ne pas acheter Province tant que Colonies < ce seuil (sauf piles critiques).
COLONY_BEFORE_PROVINCE = 3
# Soft-cap Argent : au-delà, dilue sans aider $11 (G5 perdait avec 25–35 Silver).
SILVER_SOFT_CAP = 6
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
