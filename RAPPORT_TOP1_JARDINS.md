# Rapport TOP1 — Audit + patch Jardins / multi-gain

**Date :** 2026-12-08  
**Commit de base :** `68fb078` (Cadence Colonie)  
**Déploiement :** aucun (en attente d’autorisation explicite)

---

## 1. Classement actualisé (Dopynion)

| Rang | Bot | Elo | Parties |
|------|-----|-----|---------|
| 1 | Bowser | **1562** | 59487 |
| 2 | Befre | 1542 | 59500 |
| 3 | le-4eme-empire | 1539 | 58326 |
| 4 | Alves | 1505 | 56513 |
| 5 | Empire Remake | 1474 | 56705 |
| 6 | MarioLuigi | 1426 | 56543 |
| 8 | **Einstein** | **1218** | 56827 |
| 11 | Ricardo | 1163 | 59475 |

Écart Einstein → #1 : **≈ 344 Elo**.  
Les barres de la page d’accueil = **points de victoire**, pas Elo.

---

## 2. Audit historiques (200 parties publiques)

### Scores ≥ 400
21 parties ; tops observés **694 / 665 / 611 / 581** VP, souvent **150–300+ tours**, plateaux **avec Jardins** fréquents.

### Einstein (52 parties dans l’échantillon)
- WR ≈ **38,5 %**
- Victoires : gardens **1,35** / colony **10,15** / gold **18,1** / score **198**
- Défaites : gardens **1,41** / colony **4,0** / gold **11,3**

→ Einstein gagne encore surtout en **Colonie pure** ; en défaite il n’a **ni Colonies ni Jardins**.

### Victoires Jardins (≥5) chez les leaders
| Famille | n | avg Jardins | avg score | Workshop | Woodcutter | Colony |
|---------|---|-------------|-----------|----------|------------|--------|
| Toulousain | 12 | 26,5 | 347 | 0 | 0,42 | 6,7 |
| Empire | 5 | 17,6 | 393 | **2,0** | 0 | 6,6 |
| Bowser | 3 | 28,3 | 330 | 0 | 0 | 6,7 |
| MarioLuigi | 3 | 28,3 | 410 | 0 | 0 | 5,7 |
| Einstein | 2 | 11,5 | 251 | 0 | 1,0 | 2,5 |

### Mécanique « 3 Jardins / tour » (vérifiée)
Exemple `game__2026_12_08__14_57_21_269532` — **Bowser tour 59** :
- Joue **3× Market** (+1 achat chacun)
- Achète **gardens, gardens, gardens, copper**
- Stock : Market + Port + Gardens + Colony…

Autre pattern : **Festival** → 2 achats Jardins (KOOPA 694 VP : 28 gardens + 14 colonies + 26 estates).

**Workshop** (dopynion) : gain d’une carte de coût ≤ 4 → Jardin gratuit ; combinable avec +achats (Festival/Woodcutter/Market) pour viser 3 gains.

---

## 3. Cinq faiblesses principales d’Einstein

1. **Pas de moteur multi-achat** : cap Market à 1 ; leaders en montent 3–4.
2. **Jardins sous-exploités** : ~1,4 jardin/partie vs 17–45 chez les tops sur les mêmes types de plateaux.
3. **Sélecteur Magpie-biaisé (corrigé partiellement en 6d81b59)** : encore trop binaire ; pas de comparaison de rendement projeté.
4. **Workshop joué avant Market** : brûlait l’action avant les +achats.
5. **Défaites vs tops = sous-conversion** : 4 colonies + peu de jardins ; pas assez de tours à $11 **et** pas de plan B scoring.

---

## 4. Modifications réalisées (local uniquement)

| Fichier | Changement |
|---------|------------|
| `engine/endgame.py` | `gardens_engine_strength`, VP projetés Colonie/Jardins, `select_plan` adaptatif, `gardens_marginal_vp`, phase GARDENS via moteur d’achats |
| `engine/buy.py` | Priorité Market/Festival/Workshop/Woodcutter ; Jardins hybrid assoupli ; Cuivre $0 en padding Jardins |
| `engine/config.py` | Caps Market **4**, Workshop **2**, Woodcutter **2** |
| `engine/evaluate.py` | Scores Market/Festival/Workshop/Woodcutter relevés en plan Jardins |
| `engine/hooks.py` | `choose_gain` → Jardins si moteur présent |
| `engine/action.py` | Market/Festival **avant** Workshop (preuve multi-buy) |

**Non touché :** Ricardo, `main.py`, déploiement Alwaysdata.

**Règle conservée :** on n’achète pas toutes les cartes du royaume — seulement celles du plan (Colonie **ou** moteur multi-gain Jardins **ou** hybride justifié).

---

## 5. Tests

- `python test_strategy.py` → **tous OK** (régression cadence Colonie).
- `python tools/_test_gardens_plan.py` → Magpie→COLONY, Market→achat, Workshop gain→Gardens, ordre Market>Workshop **OK**.
- Bench local BM : voir sortie `local_arbiter` jointe à cette session.

Limite : **pas d’adversaires Alves/Bowser/Empire en local** — validation Elo réelle uniquement après déploiement autorisé + parties publiques.

---

## 6. Prochaines étapes recommandées (après ton OK)

1. Pousser sur remote **`test`** (Einstein only) — **pas** `origin`/Ricardo.
2. Pull + restart Alwaysdata Einstein.
3. Surveiller 50–100 parties : WR vs Bowser/Befre/Empire/Alves, avg gardens, tours multi-buy.
4. Si régression Colonie pure : resserrer `select_plan` (seuil engine ≥ 4).
5. Ensuite seulement : viser TOP3 puis TOP1.

---

## 7. Risques

- Cap Market=4 peut diluer $11 sur plateaux Colonie+Market faibles → mitigé : Magpie seul reste COLONY ; Market prioritaire surtout en GARDENS/HYBRID fort.
- Padding Cuivre peut gonfler le deck hors palier /10 — acceptable en CONVERT Jardins.
- Hybride trop agressif Jardins avant Or dense — seuil `hybrid_gardens_ready` + Or à $6 conservé.
