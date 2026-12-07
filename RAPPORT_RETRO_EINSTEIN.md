# Rapport rétro-ingénierie & optimisation Einstein

Date : 2026-12-07 — échantillon : **200 dernières parties** publiques (page d’accueil Dopynion).

## 1. Classement actuel (référence)

| Rang | Elo | Bot |
|------|-----|-----|
| 1 | **1604** | Alves (Toulousain V8) |
| 2 | 1540 | Bowser |
| 3 | 1465 | Befre |
| 4 | 1395 | MarioLuigi |
| … | … | … |
| **8** | **1254** | **Einstein** |

Écart Alves − Einstein ≈ **350 Elo**. Objectif 1600 = niveau Alves.

## 2. Comportements gagnants (données réelles)

Outil : `tools/analyze_public_games.py` → `analysis_report.json`.

### Toulousain / Alves (42 parties, WR 78,6 %, avg VP 301)
- Wins : **Colonie ×12,3** + **Jardins ×11,6** + Domaines
- 1er VP très tard (~tour **65**)
- Ouverture : Woodcutter / Militia / Silver / Chapel
- Beaucoup moins de Provinces que Einstein

### Bowser (29 parties, WR 89,7 %)
- Province ×16 + Colonie ×8,9 + **Hireling ×2,2**
- Hireling ~t22, Or ~t28 → Hireling **avant** d’empiler l’Or
- Witch / Militia / Library

### MarioLuigi (27 parties, WR 59 %)
- Province ×18 + Colonie ×11 + Hireling ×2
- Hireling ~t17

### Einstein dans le même échantillon (57 parties, WR 45,6 %)
- Province ×**24** + Colonie ×**6,8** (trop de Provinces, pas assez de Colonies)
- Hireling trop tard (~t34)
- VP moyen 176 ≪ Alves 301

**Corrélation ≠ causalité**, mais le pattern Colony/Gardens/Hireling précoce est **commun aux wins tops**.

## 3. Faiblesses Einstein

1. Spam Province à $8 pendant la course Colonie.
2. Hireling trop tardif.
3. Jardins sous-exploités vs Alves.
4. Greening Duché un peu tôt vs méta Colonie longue.

## 4. Modifications code (cette itération)

Fichiers : `engine/buy.py`, `engine/config.py`, `engine/evaluate.py`, `test_strategy.py`  
Outil nouveau : `tools/analyze_public_games.py`

- Colonie prioritaire ; Platine à $9 ; Province retardée si course Colonie.
- Hireling dès 2 Argents / 1 Or (caps ×2).
- Jardins plus agressifs (cap 12).
- Library / Adventurer / Woodcutter (si Jardins) mieux scorés.
- Duché un peu plus tard si Colonie.

## 5. Tests avant / après (local vs BM)

| Version | 2j WR | 3j WR | Crashes | VP moy 2j |
|---------|-------|-------|---------|-----------|
| Réf. 432f8ed (approx.) | 90 % | 92 % | 0 | ~166 |
| **Nouvelle** | **90 %** | **90 %** | **0** | **~195** |

WR stable vs BM, **VP moyen ↑** (plus de Colonies / Jardins).  
Pas de preuve directe vs Alves en local (API adverse non utilisée).

## 6. Reste à faire

- Collecter >200 parties (relancer l’outil à plusieurs heures).
- Séparer Alves vs Befre (tous deux « Toulousain » dans les replays).
- Bench 1000+ parties + variantes de `config.py`.
- Analyser défaites Einstein vs Alves spécifiquement.

## 7. Recommandation

**DÉPLOYER sur einstein (test) uniquement** pour valider l’Elo live.  
Ne pas pousser ricardo tant que einstein n’a pas repris une tendance haussière ≥48 h.

1600 **non prouvé** expérimentalement contre le top.
