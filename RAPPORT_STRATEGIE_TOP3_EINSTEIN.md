# RAPPORT_STRATEGIE_TOP3_EINSTEIN — Étape A (audit sans modification stratégique)

Date : 2026-03-08  
Version auditée : **`a33eb93`**  
Branche : `einstein/audit-top3`  
Rollback : `reference/pre-vpplan-e4355bf` / `reference/a33eb93-audit`  
Ricardo : **non modifié, non déployé**  
Déploiement automatique : **aucun**

---

## 1. État initial

| Indicateur | Valeur (classement live / échantillon) |
|------------|----------------------------------------|
| Elo Einstein | ~1193 (11ᵉ) |
| Elo Ricardo | ~1262 (8ᵉ) — **au-dessus d’Einstein** |
| TOP 3 | Bowser ~1559 · Befre ~1529 · Alves ~1497 |
| WR échantillon audit | **25,6 %** (11/43) |
| 2ᵉ place | **18/43 ≈ 42 %** |
| Erreurs API | **0** |

Outils produits (lecture seule / analyse) :
- `tools/audit_defeats_vs_tops.py` → `defeat_audit.json`
- `tools/audit_einstein_losses.py` (déjà existant)

---

## 2. Données réellement récupérées

### Source
Page publique https://dopynion.lecalamar.fr/ → liens `games/game__*.html` → JSON `#dop-game-data`.

### Disponible
- Joueurs, scores finaux, stock initial, tours, actions `A`/`B`, erreurs `X`.
- Ordre chronologique des achats et premier tour d’achat par carte.

### **Non disponible** (limites — ne pas inventer)
- Argent exact de la main à chaque tour.
- Piles restantes tour par tour.
- Contenu de la main / pioche / défausse.
- Raison de fin de partie (texte).
- Siège / seed.

**Proxy utilisé** : un achat de coût catalogue ≥ 6 / 8 / 11 prouve qu’Einstein avait **au moins** ce montant ce tour (`hits6/8/11`). Ce n’est pas le nombre de tours où le seuil était atteignable.

---

## 3. Vérification des règles (code dopynion 0.10.2)

| Carte | Effet réel dans Dopynion | Divergence / note |
|-------|--------------------------|-------------------|
| **Or maudit** | Départ : 6 Cuivre + **1 CursedGold** + 3 Domaines (`player.py`). Vaut $3 ; à chaque utilisation → Malédiction (`CursedGold._buy`). | Confirmé. |
| **Magpie** | +1 carte, +1 action ; si trésor → main ; sinon **remet sur la pioche** + gagne une Magpie si stock. | Pas « défausse » stricte : `deck.prepend`. |
| **Port** | +1 carte / +2 actions ; **2 Ports pour 1 achat** (`player.buy`). | Correctement noté dans `register_buy` (+2). |
| **Harvest** | Révèle 4, défausse, **pioche N = nb de types distincts**. | **≠ Dominion Cornucopia** (là-bas : +$ par nom). Chez nous c’est une **carte de pioche variable**, pas un générateur de $`. |

---

## 4. Défaites analysées vs tops

Échantillon : 43 parties Einstein dans les ~280 dernières parties listées.

| Adversaire (famille) | Pertes Einstein observées dans l’échantillon |
|----------------------|-----------------------------------------------|
| Toulousain (Alves/Befre) | 12 |
| MarioLuigi | 6 |
| Empire Remake | 5 |
| Vincent BM | 5 |
| Bowser | 4 |
| Empire | 4 |

### Agrégats Einstein

| Métrique | Wins | Losses |
|----------|------|--------|
| Or moyen | **13,9** | **10,4** |
| Colonie moyenne | **6,2** | **3,5** |
| hits11 (= Colonies ici) | **6,2** | **3,5** |
| 1er VP | t28 | t31 |
| Domaines moyens (loss) | — | **1,7** (cet échantillon) |

**Note Domaines** : l’échantillon précédent (~8 Domaines en loss) n’est **pas** reproduit ici (1,7). L’accumulation Domaines est **situationnelle** (surtout plan Jardins / fin longue), pas systématique. Heuristique « ≥5 Domaines » : **4** pertes seulement.

### Preuves concrètes (parties réelles)

#### A. Course Colonie perdue malgré un Or correct  
[game__2026_12_08__11_59_55_281492](https://dopynion.lecalamar.fr/games/game__2026_12_08__11_59_55_281492.html)  
Einstein 226 vs adversaire 289 (**2ᵉ**, −63).  
- Or : 7 vs **14** · Colonie : 6 vs **13**  
- Premiers $11 : adversaire dès **t75,87,95…** ; Einstein seulement **t104,124…**  
- Domaines Einstein : 10, tous **tardifs** (t308–372) → remplissage de fin, pas ouverture.  
**Lecture** : l’adversaire atteint $11 plus tôt et plus souvent ; Einstein rate la densité de tours Colonie.

#### B. 2ᵉ place serrée, green plus tôt que l’adversaire  
[game__2026_12_08__11_59_58_810092](https://dopynion.lecalamar.fr/games/game__2026_12_08__11_59_58_810092.html)  
Einstein 217 vs 242 (−25).  
- Colonie 6 vs 5, Or 10 vs 11 — quasi à égalité économique.  
- 1er VP Einstein **t45** vs adversaire **t74**.  
**Lecture** : Einstein convertit trop tôt ; l’adversaire développe plus longtemps puis gagne la fin (Domaines adverses ×24).

#### C. Beaucoup d’Or, peu de Colonies  
[game__2026_12_08__12_00_34_530794](https://dopynion.lecalamar.fr/games/game__2026_12_08__12_00_34_530794.html)  
Einstein 152 (3ᵉ), Or **16**, Colonie **2**, hits11=2 (t61, t145).  
**Lecture** : l’éco Or existe mais **ne se convertit pas** en fréquents $11 (mains diluées / VP / Magpie / mauvaises phases).

Fichier détaillé : `defeat_audit.json`.

---

## 5. Tableau des erreurs stratégiques (classées par impact)

| Erreur stratégique | Fréquence (heuristique / 32 losses) | Coût estimé | Conséquence VP | Correction proposée (à tester, pas encore codée) |
|--------------------|--------------------------------------|-------------|----------------|--------------------------------------------------|
| **FINISH/CONVERT trop tôt** (scores API≈0 → lead≈0) | Structurel + 1er VP~t30 quasi toujours | 15–30 tours d’éco perdus | Rate Colonie / Or ; 2ᵉ places | Ne pas traiter lead=0 comme « devant » ; exiger piles + éco + scores fiables |
| **Sous-investissement Or** (<12 board Colonie) | 21/32 | −2 à −4 Or | Moins de tours à $11 | Prioriser Or vs Magpie/moteur tant que P($11) bas |
| **Peu de tours à $11 / Colonies** | 21/32 ; hits11_loss=3,5 | −3 à −8 Colonies | −30 à −80 VP | Mesurer P($11) ; réduire dilution ; Colonie opportuniste si $11 |
| **2ᵉ place / fin mal jouée** | 18/43 parties | Fin manquée | −20 à −60 VP | Finish seulement si lead **et** piles critiques **et** confiance scores |
| **Plan Jardins force CONVERT dès 2 Or** | Dès que Gardens+Magpie/Port… | Green précoce | Domaines/VP tôt | Gardens ≠ abandon Colonie ; CONVERT Jardins plus strict |
| **Domaines ≥5** | 4/32 (échantillon) | Dilution tardive | Faible si tardif | OK tardif en Jardins ; interdire si plan Colonie |
| **Mauvaise gestion actions** | 0 erreur API | — | — | **Ne pas retoucher `action.py`** sans preuve |

---

## 6. Pourquoi `a33eb93` ne livre pas les résultats attendus

### Bug / biais de décision n°1 — scores visibles à 0
`lead_estimate` : si tous les scores API valent 0, `lead ≈ 0` avec `conf ≈ 0,7`.  
Dans `decide_phase` plan Colonie : dès `eco_power ≥ 4` (≈ 4 Or) et `lead ≥ 0` → **`Phase.FINISH`**.

**Preuve locale** (repro code) : 4 Or, piles pleines, scores 0 → `Phase.FINISH`.  
→ Explique le 1er VP ~t28–32 malgré l’intention « green tardif ».

### Biais n°2 — plan Jardins écrase plan Colonie
`select_plan` : si Gardens **et** (Magpie|Port|Workshop|Woodcutter) → **toujours GARDENS**, même si Colonie est en jeu.  
Puis : `goldish ≥ 2` → **CONVERT** ; avec 4 Jardins → `allow_estate=True`.

### Biais n°3 — la Colonie adverse force notre green
`col_frac ≤ 0,40` → CONVERT même avec peu d’Or.  
Quand les tops achètent des Colonies, Einstein **passe en points** au lieu de monter son éco pour contester $11.

### Biais n°4 — hits11 = colonies en practice
`avg_hits11 ≈ avg_colony` : dès qu’il a $11 il achète Colonie (bon).  
Le vrai déficit : **atteindre $11 trop rarement** en loss (3,5×), pas un refus d’acheter Colonie à $11.

### Magpie
Présente dans les achats (~t16). Utile en rotation, mais en hard-path $4 elle **concurrence Argent/économie** et dilue le deck — hypothèse forte pour le manque de $11, à tester isolément.

### Harvest
Mal cadré conceptuellement si on le traite comme « argent » : en Dopynion c’est de la **pioche**. Impact actuel limité (cap 1, rarement prioritaire).

---

## 7. Modifications réalisées (Étape C — après preuves étape A)

Branche : `einstein/fix-finish-v1`  
**Ricardo / `origin` : non poussé. Déploiement Alwaysdata : manuel uniquement.**

| Fichier | Pourquoi |
|---------|----------|
| `engine/endgame.py` | #1 scores nuls ≠ lead ; #2 plan HYBRID ; #3–4 CONVERT/FINISH plus stricts |
| `engine/buy.py` | Magpie soft-cap ; Jardins/hybrid ; Chapelle ; log décisions |
| `engine/hooks.py` | Épuration Chapelle contextuelle (garder Cuivres utiles) |
| `engine/evaluate.py` | plan hybrid |
| `engine/logging_decisions.py` | JSONL local sans toucher l’API |
| `test_strategy.py` | attentes alignées |

`action.py` / `main.py` : **inchangés**.

Repro fix #1 : 4 Or + scores 0 → **CONVERT** (plus **FINISH**).  
Plan Gardens+Magpie+Colonie → **HYBRID** (plus GARDENS exclusif).

Chapelle : `trash_value` conserve des Cuivres si Or encore faible ; ne trash plus Domaine si Jardins.

---

## 8. Étape B — Hypothèses (statut)

| # | Changement | Statut |
|---|------------|--------|
| 1 | lead/FINISH scores nuls | **Implémenté** |
| 2 | Plan hybride Colonie/Jardins | **Implémenté** |
| 3 | CONVERT Jardins strict | **Implémenté** |
| 4 | col_frac adverse ≠ CONVERT auto | **Implémenté** |
| 5 | Magpie soft-cap early | **Implémenté** |
| 6 | P($8)/P($11) approx | Reporté (prochaine itération) |
| 7 | Logging décisions | **Implémenté** |
| 8 | Suite A–E Colonie seedée | Partiel (bench BM seulement) |

---

## 9. Résultats avant/après (local vs BM)

| Version | 2p WR / VP moy. | 3p WR / VP moy. | Crashes |
|---------|-----------------|-----------------|---------|
| `a33eb93` (réf. mission) | ~94,5 % / ~233 | ~93 % / ~167 | 0 |
| `fix-finish-v1` (200+200) | **97,0 % / 255** | **93,5 % / 177** | 0 |

Unitaires : OK.  
**Limite** : adversaire = Big Money local ≠ Bowser/Befre. Elo serveur à mesurer après pull Einstein manuel.

---

## 10. Limites statistiques

- Audit public : ~43 parties Einstein.
- Pas d’argent par tour dans le JSON public (d’où le logger pour la suite).
- Bench local ≠ TOP 3.
- Harvest Dopynion = **pioche**, pas +$ classique.

---

## 11. Recommandation finale

1. **Conserver** les correctifs #1–#5 : ils attaquent les causes prouvées du green ~t30.  
2. **Pousser sur `test` (Einstein)** pour observation Elo / 1er VP / hits11 — **pas Ricardo**.  
3. Alwaysdata : `git pull` + restart **manuel**.  
4. Si Elo/WR ne montent pas sous 100+ parties réelles : ajuster Magpie encore / ajouter estimateur P($11).  
5. Ne pas annuler : pas de régression locale détectée.

---

## 12. Critères de validation

- [x] IDs parties + décisions observées (étape A)
- [x] hits11 / Colonie analysés
- [x] Harvest / CursedGold / Magpie vérifiés
- [x] Comparaison locale vs comportement `a33eb93` (FINISH bug)
- [ ] Elo serveur post-déploiement Einstein (à faire après pull)
- [x] Aucun push Ricardo / pas de déploiement auto
