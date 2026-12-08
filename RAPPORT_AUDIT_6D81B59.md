# RAPPORT_AUDIT_6D81B59 — Course aux Colonies

Date : 2026-03-08  
Référence auditée : `6d81b59`  
Correctif proposé : branche `einstein/colony-cadence` (commit ci-dessous)  
Ricardo : **non modifié** · Déploiement auto : **non**

---

## 1. Commit réellement déployé (Alwaysdata)

| Couche | État | Preuve |
|--------|------|--------|
| GitHub `test/main` (avant ce patch) | `6d81b59` | `git fetch test` → `6d81b59` |
| Serveur live `/name` | Répond `"Groupe 5"` | HTTP OK |
| **Commit exact sur Alwaysdata** | **Non vérifié depuis ici** (pas d’accès SSH agent) | À confirmer : `cd ~/www/dopynion && git log -1 --oneline` |

Commandes à lancer sur Einstein :

```bash
ssh einstein@ssh-einstein.alwaysdata.net
cd ~/www/dopynion
git log -1 --oneline
git status
# Attendu si déployé 6d81b59 : 6d81b59 Corrige FINISH...
```

**Ne pas déclarer `6d81b59` actif sur Alwaysdata sans cette preuve SSH.**  
Les stats publiques ci-dessous peuvent encore mélanger pré/post-déploiement.

---

## 2. Historiques (63 parties Einstein, publics)

Source : `defeat_audit.json` / `tools/audit_defeats_vs_tops.py`.

| | Valeur |
|--|--------|
| WR | 25,4 % (16/63) |
| 2ᵉ | 27 |
| Or win / loss | 14,5 / 10,8 |
| Colonie win / loss | 6,6 / 3,9 |
| hits11 win / loss | **6,6 / 3,9** (= colonies) |
| 1er VP | ~t28–32 |

Pertes vs tops : Toulousain 15, Mario 11, Bowser 7, Empire 7…

**Limite données** : pas d’argent de main tour par tour → `hits11` = achats coût ≥11 (preuve d’avoir eu ≥$11).

---

## 3. Diagnostic Or → Colonie (priorité)

### Ce que montrent les parties
- Dès qu’Einstein a $11, il **achète Colonie** (`hits11 ≈ colonies`).
- En défaite il n’a que **~4 tours à $11** vs souvent le double chez les tops.
- Exemple type : 18 Or / 3 Colonies / VP t13 vs adversaire 12 Or / 11 Colonies / VP t38  
  → **posséder l’Or ≠ piocher plusieurs Or le même tour ≠ atteindre $11**.

### Où la cadence casse
1. **Assemblage** : deck dilué (Magpie, VP tôt, trop d’actions) → Or isolés.  
2. **Timing** : 1er VP ~t30 alors que tops ~t55–60.  
3. **Province/$8** qui remplace un cycle économique.  
4. Pas un refus de Colonie à $11.

### FINISH/DEVELOP (`6d81b59`)
- Fix scores nuls → plus de FINISH fantôme : **correct et à conserver**.
- Mais `GOLD_MIN_FOR_GREEN=3` + Magpie/hybrid laissaient encore un green trop tôt et un deck trop large pour assembler $11.

---

## 4. Correctif mis en place (sans casser l’existant)

Fichiers : `engine/config.py`, `endgame.py`, `buy.py`, `hooks.py` (+ tests).

| Mesure | But |
|--------|-----|
| `GOLD_MIN_FOR_GREEN=5`, `GOLD_TARGET_COLONY=6` | DEVELOP plus long avant VP |
| Province bloquée en course Colonie tant que Or < 6 | Sauver les $8 pour Or/Platine |
| Or prioritaire jusqu’à densité, puis Hireling | Stock + **assemblage** $11 |
| Lab après 2 Or | +2 cartes pour croiser les Or |
| Magpie ≤1 en course Colonie / skip COLONY pur early | Moins de dilution |
| Jardins hybrid seulement si Or dense + CONVERT | Colonie d’abord |
| Witch max 1 tant que Or < cible | Moins de dilution |
| Chapelle : trash Cuivre plus agressif si Or ≥2–3 | Deck plus mince |

`action.py` / API / isolation parties : **inchangés**.  
Fix FINISH scores nuls de `6d81b59` : **conservé**.

---

## 5. Tests locaux (vs BM — pas vs vrais tops)

| Version | 2p WR / VP | 3p WR / VP |
|---------|------------|------------|
| `6d81b59` | 97 % / 255 | 93,5 % / 177 |
| **colony-cadence** | **98,5 % / 254** | **90 % / 180** |

Unitaires OK, 0 crash.  
3p légèrement plus bas vs BM (attendu : green plus tardif). **Pas une preuve vs Bowser.**

---

## 6. Chapelle / Jardins

- Chapelle : épuration Cuivre renforcée pour assembler $11 ; Domaines protégés si Jardins.  
- Jardins : plan pur OK ; en HYBRID **après** densité Or — pas de substitution à la Colonie.

---

## 7. Recommandation

1. **Pousser** le patch cadence sur `test` (fait si commit poussé).  
2. Sur Alwaysdata Einstein : `git pull` + restart **manuel**, vérifier `git log -1`.  
3. Mesurer sur 50–100 parties réelles : `hits11`, 1er VP, Colonies vs tops.  
4. **Ne pas** toucher Ricardo tant que Elo/WR vs forts ne remontent pas.  
5. Prochaine itération si besoin : adversaire local « style Colonie tardive » pour bench hits11.

**Priorité respectée** : pas « plus d’Or pour faire joli », mais **plus de tours à $11 → plus de Colonies → battre les forts**.
