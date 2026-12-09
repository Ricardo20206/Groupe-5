# Rapport d’évolution Einstein — 9 décembre 2026

## 1. Classement actuel (Dopynion)

| Rang | Bot | Elo | Remarque |
|------|-----|-----|----------|
| 1 | Befre | **1601** | Leader |
| 2 | 4ème Empire | 1555 | |
| 3 | Bowser | 1554 | |
| 4 | Empire Remake | 1512 | |
| 5 | Alves | 1477 | |
| 6 | MarioLuigi | 1395 | |
| 10 | Ricardo | 1183 | Officiel (non touché) |
| **11** | **Einstein** | **1132** | Test — en baisse |

Écart Einstein → #1 : **≈ 469 Elo**.  
Firmware déployé sur test au moment de l’audit live : `1e18a91` (greening tardif).  
Correctifs de cette session : **locaux, non poussés** (en attente d’autorisation).

---

## 2. Évolution d’Einstein (historique récent)

| Commit | Contenu | Effet observé |
|--------|---------|----------------|
| `a33eb93` | Plans DEVELOP/CONVERT + Or | Base challenger |
| `6d81b59` | Fix FINISH prématuré (scores API nuls) | Moins de green absurde |
| `68fb078` | Cadence Colonie / densifier Or | +Or mais trop peu de $11 |
| `d4c1b94` | Sélecteur Jardins / Market multi-buy | Outil Jardins, peu utilisé vs tops |
| `1e18a91` | Province interdite avant 3 Col, Or cible 8 | **Colonie G5 ↑** (~3→5–8) mais Elo ↓ |
| *(local)* | Hireling-first, Jardins si Woodcutter, flood VP, Adventurer | Bench local VP moyen **315** (vs ~259–283) |

### Elo
- Relève antérieure : Einstein ~1216–1218 (≈ 8ᵉ–10ᵉ).
- Aujourd’hui : **1132 (11ᵉ)**, sous Ricardo.
- Interprétation : le retard Province a réduit certaines erreurs, mais **sans Hireling / Jardins / flood VP**, Einstein perd encore fort en Elo contre les tops (chaque défaite coûte cher).

---

## 3. Audit défaites récentes vs forts (29 parties)

Échantillon public homepage, Groupe 5 battu par un top.

### Écarts moyens (tops vs G5)
| Métrique | Top gagnant | G5 | Delta |
|----------|-------------|-----|-------|
| Or | 8,6 | **11,5** | G5 a **trop d’Or** |
| Colonies | **9,3** | 5,6 | −3,7 Col |
| Provinces | 6,4 | **9,6** | G5 trop de Prov |
| Jardins | **4,7** | 0,5 | plan Jardins manqué |
| Estates | **6,1** | 0,5 | pas de flood VP |
| Duchés | **6,2** | 1,6 | idem |
| Hireling | **1,6** (Toulousain **4,1**) | 0,9 | assemblage $11 faible |

### Timing
- 1er VP tops : ~**t57–74**
- 1er VP G5 : encore souvent **t36–46** (mieux qu’avant ~t30, encore tôt vs Mario/Bowser)
- 1er Or tops : ~**t38–51** ; G5 : ~**t7–17** (Or trop tôt, Hireling trop tard)

### Ce que jouent les forts pour gagner
1. **Colonie dense** (9–16) via Hireling / Adventurer / multi-buy — pas via 12 Or morts.
2. **Hireling ×3–5** (Toulousain) pour piocher les Or ensemble.
3. **Jardins massifs** (30–48) + Estates/Cuivre quand le plateau le permet (Mario/KOOPA).
4. **Artificer / Festival / Market** pour gains et multi-achats.
5. **Flood Duché/Estate** en fin de partie longue (400+ tours).
6. Green **tardif** : Colony d’abord, Provinces ensuite.

### Exemples concrets
- KOOPA **652 vs 223** (Jardins board + Woodcutter) : 48 Gardens ; G5 **0 Garden**, 20 Duchés — bug sélecteur (Woodcutter seul = plan Colonie pur).
- Toulousain **209 vs 69** : Hireling×5 + Artificer ; G5 17 Or / 4 Col.
- Bowser **325 vs 199** : 14 Col + flood Prov/Duché/Estate ; G5 Province dès t14.

---

## 4. Audit code — ce qui empêchait de monter

| Blocage | Preuve | Correctif (cette session) |
|---------|--------|---------------------------|
| Trop d’Or, pas assez de $11 | 11,5 Or / 5,6 Col | Hireling prioritaire dès 3 Or (cap **5**) |
| Jardins ignorés si seul Woodcutter | engine=2 &lt; 3 → COLONY | `strong_gain` dès engine ≥ **2** |
| Province dès 3 Col | encore trop de Prov | `COLONY_BEFORE_PROVINCE = 5` |
| Pas de flood Estate/Duché | tops +6 Estates | allow_estate/duchy après 5 Col |
| Adventurer sous-utilisé | Mario spam | cap 2 + achat $6 |
| Artificer faible | Toulousain | achat $5 prioritaire, cap 3 |

**Conservé** : cadence Colonie à $11, Magpie seul ≠ plan Jardins, pas d’achat de tout le royaume, Ricardo intact.

---

## 5. Tests locaux (après correctifs)

- `test_strategy.py` : OK  
- Tests late-green / Jardins : OK  
- Bench 40 parties vs BM : **39/40**, score moyen **314,5 VP** (max **758**)

Limite : pas d’Alves/Bowser/Empire en local → l’Elo réel se verra après déploiement test.

---

## 6. Fichiers modifiés (local, non poussés)

- `engine/config.py` — caps Hireling/Adventurer/Artificer, seuils Col/Or  
- `engine/buy.py` — Hireling-first, Adventurer, Artificer  
- `engine/endgame.py` — Jardins si Woodcutter, flood VP  
- `engine/evaluate.py` — scores Adventurer/Artificer/Magnate  
- `test_strategy.py`, `tools/_test_late_green.py`

---

## 7. Recommandations

1. **Pousser sur `test-groupe-5`** + pull/restart Alwaysdata Einstein.  
2. Surveiller 50–100 parties : Colonies moyennes, Hireling, Jardins, Elo vs Befre/Empire/Bowser.  
3. Si Elo remonte mais Jardins encore faibles : pousser Magnate/Festival plus tôt sur HYBRID.  
4. **Ne pas** pousser sur Ricardo/`origin` sans ordre explicite.  
5. Objectif intermédiaire : repasser **au-dessus de Ricardo puis 1200+**, puis TOP6.

---

## 8. Synthèse

Einstein a progressé techniquement (moins de Provinces suicidaires, meilleure structure de plans), mais le classement a **reculé** parce que les tops gagnent encore sur **assemblage $11 (Hireling)** et **scoring parallèle (Jardins + flood VP)** — exactement ce que le firmware `1e18a91` ne couvrait pas assez. Les correctifs locaux de cette session attaquent ces trois causes ; il reste à les déployer sur le dépôt test pour mesurer l’Elo.
