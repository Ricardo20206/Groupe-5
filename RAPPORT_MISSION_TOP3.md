# Rapport mission stratégique — Einstein → TOP 3 Dopynion

Date : 2026-03-07  
Branche de référence : `reference/stable-d7d87e5` (commit `d7d87e5`)  
Version candidate : commit suivant sur `main` / remote `test` uniquement  
Ricardo (`origin` / Groupe-5) : **non modifié**

---

## A. État initial

### Architecture
- FastAPI (`main.py`) + façade `strategy.py` + moteur modulaire `engine/`
  - `state.py` : mémoire par `game_id` (thread-safe)
  - `buy.py` / `action.py` / `hooks.py` / `evaluate.py` / `config.py`
- Déploiement Alwaysdata : pull + venv + restart
- Remotes : `origin` = Ricardo (officiel), `test` = Einstein (expérimental)

### Stratégie initiale (`d7d87e5`)
- Course Colonie / Platine, Hireling ×2, Jardins ×12, greening fractionnel (stocks ×5)
- Chapelle surtout à $2 ; Silver prioritaire à $3
- Witch / Militia via score, sans hard-path assez tôt

### Opérationnel
- Endpoints API stables, isolation par partie, arbitre local, outil `tools/analyze_public_games.py`

### Problèmes identifiés (historique public ~200 parties)
- Einstein WR réel ≈ **28 %** (échantillon 50 parties) vs Toulousain ≈ **91 %**
- Elo Einstein ≈ **1162** (loin de 1600)
- Witch trop tardive (~t35 vs Bowser ~t7)
- Chapelle trop tardive (~t85 vs Toulousain ~t7)
- Hireling sous-cappé (cap 2 vs tops ~3.1)
- Jardins sous-achetés (~0.9 / win vs ~12.7 Toulousain)
- Skip Province trop agressif en course Colonie

---

## B. Analyse concurrentielle

Sources : historiques publics Dopynion uniquement (`analysis_report.json`).

| Famille | Parties | WR | Score moy. | Signature wins |
|---------|---------|-----|------------|----------------|
| Toulousain | 59 | 91.5 % | 312 | Colony×14, Gardens×13, Hireling×3, Chapel tôt |
| Bowser | 31 | 74 % | 247 | Witch/Militia très tôt, Hireling, Lab |
| Empire Remake | 30 | 57 % | 236 | Mixe attaque + VP |
| Einstein | 50 | 28 % | 169 | Trop d’Or/Province, Witch/Chapel tard |

Tendances gagnantes : Colonie + engraissement Jardins, Hireling permanent, attaque précoce, Chapelle d’ouverture, greening tardif.

Limites : échantillon limité, corrélation ≠ causalité, royaumes variables, pas d’accès au code adverse.

---

## C. Modifications réalisées

### Fichiers
- `engine/config.py` — caps & fractions
- `engine/buy.py` — priorités dures & Jardins/Estates
- `engine/evaluate.py` — scores Hireling/Witch/Chapel/Distantshore/Artificer/Magnate/Poacher
- `test_strategy.py` — attentes Chapelle $3 ouverture attaque
- `RAPPORT_MISSION_TOP3.md` — ce rapport

### Conservé
- Contrats endpoints, `main.py`, isolation `game_id`, façade `strategy.py`, remote Ricardo

### Nouvelles décisions clés
1. **Witch hard $5** si malédictions restantes
2. **Militia hard $4** sur plateau attaque
3. **Chapelle $3** en ouverture (pas d’éco encore) si attaque/Jardins
4. **Hireling** dès 1 Argent, cap **4**, priorité jusqu’à 3
5. **Province** assouplie si éco solide (Or+Platine ≥ 3 ou Colonies ≥ 2) ; seuil fraction 0.48
6. **Jardins** plus tôt (FRAC 0.70, seuil Silver×3) + Domaines pour engraisser
7. Boost **Distantshore / Artificer / Magnate / Poacher**

---

## D. Résultats des tests

### Tests unitaires
`python test_strategy.py` → **tous OK**, 0 crash.

### Bench local vs Big Money (arbitre dopynion réel)

| Version | Config | Parties | WR | VP moyen | Crashes |
|---------|--------|---------|-----|----------|---------|
| Baseline `d7d87e5` | 2p vs BM | 100 | 98.0 % | 234.6 | 0 |
| Baseline `d7d87e5` | 3p vs BM | 100 | 91.0 % | 176.8 | 0 |
| Candidate | 2p vs BM | 100 | 97.0 % | **251.9** | 0 |
| Candidate | 3p vs BM | 100 | **94.0 %** | **201.2** | 0 |
| Candidate | 2p vs BM | 500 | **97.6 %** | **257.6** | 0 |
| Candidate | 3p vs BM | 500 | **95.0 %** | **206.1** | 0 |

Verdict local : gain clair de **VP** (+17 à +30) et WR 3p ; WR 2p stable (~97–98 %).  
Contre BM seulement — pas une preuve Elo serveur.

---

## E. Déploiement

### Einstein
- Push vers remote `test` (`test-groupe-5`) uniquement
- Après push : sur Alwaysdata Einstein → `git pull` + restart process

### Ricardo
- **Aucun push `origin`**, aucune modification Alwaysdata Ricardo

### Transfert Ricardo (si validation Elo Einstein)
1. Observer Elo / WR Einstein ≥ quelques jours / ≥ 50–100 parties serveur
2. Si gain net vs pré-candidate : `git push origin main` (ou PR)
3. Alwaysdata Ricardo : pull + restart
4. Documenter le commit hash déployé

### Retour arrière
```bash
git checkout reference/stable-d7d87e5
# ou
git revert <commit-candidate>
git push test main   # Einstein seulement
```

---

## F. Recommandations

### Top 3 leviers de cette itération
1. Witch / Militia / Chapelle **beaucoup plus tôt**
2. Hireling multi-copies + déclenchement plus tôt
3. Course Colonie mieux calibrée (moins de skip Province suicidaire) + Jardins

### Prochaines pistes
1. Observer Elo Einstein post-déploiement (critère de transfert Ricardo)
2. Bench 2–5k parties + analyse des decks gagnants candidats
3. Paramètres conditionnels par type de royaume (Gardens-heavy vs Attack-heavy)
4. Distantshore / Magnate : hard-path si présents (Toulousain)
5. Ne pas promettre 1600 tant que le WR serveur n’a pas remonté durablement
