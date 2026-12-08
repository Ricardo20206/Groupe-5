# Rapport — Plan stratégique Einstein (achats + fin de partie)

Date : 2026-03-08  
Branche : `einstein/vp-plan-rebuild`  
Baseline : `reference/pre-vpplan-e4355bf` (= `e4355bf`)  
Ricardo / `origin` : **non modifié dans cette mission**

---

## A. Diagnostic (confirmé)

Classement au moment du travail : Bowser 1570 · Alves 1549 · Befre 1518 · Einstein **1217** · Ricardo 1198.

Échantillon public (audit pertes + analyse 150 parties) :
- WR Einstein ~24–33 %, souvent **2ᵉ** (~50 %).
- 1er VP ~**t29** vs tops ~**t50–60**.
- Wins : plus d’Or et de Colonies ; losses : trop de Domaines, Colonie trop rare.
- Erreurs API : **0** → `action.py` **conservé**.

Cause principale : **plan d’achat / timing VP**, pas l’exécution des actions.

---

## B. Analyse concurrentielle (public)

| Bot | WR (échantillon) | 1er VP | Signature |
|-----|------------------|--------|-----------|
| Bowser | élevé | ~t50 | Magpie tôt, Colonie×13, Or×12 |
| Toulousain | ~73 % | ~t59 | Colonie + Jardins, green tardif |
| MarioLuigi | élevé | ~t59 | Colonie×12, Hireling |
| Einstein | ~33 % | ~t29 | Province trop tôt, Or insuffisant en loss |

Nouvelles cartes vérifiées dans dopynion :
- **CursedGold** : $3, curse à chaque utilisation (`_buy`).
- **Magpie** : +1 carte/+1 action ; trésor → main, sinon regagne Magpie.
- **Port** : +1/+2 ; **2 exemplaires par achat** (`player.buy`).
- **Harvest** : révèle 4, pioche = nb de types distincts (~2–3).

---

## C. Nouvelle stratégie

Phases (`engine/endgame.py`) : DEVELOP → CONVERT → FINISH / STALL.  
Plans : COLONY / GARDENS / BM selon royaume.

Règles clés :
1. **Pas de Province** tant que l’éco (`eco_power`) < seuil, sauf piles critiques.
2. **Or prioritaire** pour atteindre ~3+ Or utiles avant green.
3. **Colonie** dès $11 ; Platine en course.
4. **Domaines** quasi interdits hors Jardins convert / finish.
5. **Magpie / Port** hard-path $4 ; Harvest évalué ; Jardins seulement si plan gardens.

`action.py` : inchangé.

---

## D. Fichiers

| Fichier | Action |
|---------|--------|
| `engine/endgame.py` | **Nouveau** — phases / plans / lead |
| `engine/buy.py` | Réécrit (achats) |
| `engine/evaluate.py` | Scores Or/VP/Magpie/Port/Harvest |
| `engine/config.py` | Seuils green tardifs + caps |
| `engine/state.py` | Port = +2 à l’achat |
| `test_strategy.py` | Attentes green retardé |
| `action.py` / `hooks.py` / `main.py` | **Conservés** |

---

## E. Tests

- `python test_strategy.py` : OK
- Bench local vs BM : voir commit / sortie shell

Limite : bench local ≠ Elo serveur (adversaires faibles).

---

## F. Déploiement

1. Push **`test`** (Einstein) uniquement.
2. Alwaysdata Einstein : `git pull` + restart.
3. **Pas de push `origin` / Ricardo** sans OK explicite.
4. Rollback : `git checkout reference/pre-vpplan-e4355bf` puis `git push test main --force-with-lease` (avec prudence) ou revert.
