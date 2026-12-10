# Einstein — stratégie dopynion 0.10+ (objectif Elo 1600+)

## 1. Diagnostic (avant)

- Elo ~1142 (loin du top ~1490 Bowser / Empire).
- Code monolithique dans `strategy.py` : priorités d’achat figées.
- **Colonie interdite** alors que dopynion 0.10 l’utilise (11$, 10 VP, fin de partie).
- Greening calé sur des seuils absolus (3–8 Provinces) **incompatibles** avec les piles ×5 (40 Provinces en 2j).
- Dépendance locale `dopynion==0.9.3` obsolète.

## 2. Nouvelle stratégie

Phases dynamiques selon la **fraction** de Provinces/Colonies restantes :

| Phase | Fraction pile | Focus |
|-------|---------------|--------|
| Early | > 75 % | Argent, Chapelle@$2, Witch/Militia, Or |
| Mid | 40–75 % | Or, Hireling, Lab/Festival, Platine |
| Late | ≤ 40 % | Colonie ≥11$, Province ≥8$, Duchés |

Modes plateau :

1. **Attaque** (Witch/Militia/Bandit) : pression + Chapelle + Hireling après 1 Or.
2. **Calme** : Big Money + Duchés ; splash minimal.
3. **Jardins** : complément (pas un remplacement de l’attaque).

## 3. Architecture

```
main.py                 # API FastAPI (inchangée)
strategy.py             # facade decide_play + réexports
engine/
  config.py             # poids / fractions / caps
  state.py              # GameMemory par game_id (thread-safe)
  evaluate.py           # scores dynamiques
  buy.py                # choose_buy
  action.py             # choose_action
  hooks.py              # trash/discard/gain/mine
  statistics.py         # log d’achats
local_arbiter.py        # bench VP exacts
test_strategy.py        # tests unitaires
```

Pas d’état global partagé entre parties : clé = `X-Game-Id`.

## 4. Dépendances

```
dopynion>=0.10.2
```

## 5. Déploiement Alwaysdata (einstein)

```bash
ssh einstein@ssh-einstein.alwaysdata.net
cd ~/www/dopynion
git pull origin main
source ~/venv-dopynion/bin/activate   # si venv
pip install -r requirements.txt
git log -1 --oneline
```

Puis **Web > Sites > einstein.alwaysdata.net > Redémarrer**.

Noms :
- **Ricardo (officiel)** : défaut code = **`Groupe 5`** → https://ricardo2026.alwaysdata.net/name
- **Einstein (test)** : sur Alwaysdata Einstein, définir `PLAYER_NAME=groupe 5 test` puis redémarrer
  → https://einstein.alwaysdata.net/name doit afficher **`groupe 5 test`**

## 6. GitHub

Remote test : `test-groupe-5` (einstein).  
Officiel ricardo : seulement si einstein monte durablement.

## 7. Bench local (après sync kingdom)

Contre Big Money local (dopynion 0.10.2) :

| Match | Victoires | Crashes |
|-------|-----------|---------|
| 2 joueurs ×40 | **90 %** | 0 |
| 3 joueurs ×40 | **92,5 %** | 0 |

Ce n’est **pas** l’Elo serveur (Bowser/Empire sont plus forts que le BM local).

## 8. Objectif Elo

1600 n’est **pas garanti**. Méthode : itérer sur einstein, analyser les replays `game__*.html`, ajuster `engine/config.py`, re-bench local, redéployer.
