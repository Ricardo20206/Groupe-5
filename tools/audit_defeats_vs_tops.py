"""
Audit approfondi des parties Einstein vs tops (données publiques Dopynion).

Ne simule aucune décision manquante. L'argent par tour n'est PAS dans le JSON public
→ on estime seulement ce qui est observable (achats, tours, scores, piles initiales).
"""

from __future__ import annotations

import json
import re
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

BASE = "https://dopynion.lecalamar.fr/"
UA = {"User-Agent": "EinsteinDefeatAudit/1.0"}

TOP_NEEDLES = {
    "bowser": ["bowser"],
    "befre": ["befre"],
    "alves": ["alves", "toulousain"],  # alves souvent Toulousain
    "empire": ["4ème empire", "4eme empire"],
    "empire_remake": ["remake"],
    "marioluigi": ["koopa", "mario"],
    "vincent_bm": ["vincent_bm", "vincent bm", "big money"],
    "ricardo": ["ricardo"],
}

VP = {"province", "colony", "duchy", "estate", "gardens"}
COST = {
    "copper": 0,
    "silver": 3,
    "gold": 6,
    "platinum": 9,
    "estate": 2,
    "duchy": 5,
    "province": 8,
    "colony": 11,
    "gardens": 4,
    "chapel": 2,
    "militia": 4,
    "witch": 5,
    "hireling": 6,
    "magpie": 4,
    "port": 4,
    "harvest": 5,
    "laboratory": 5,
    "festival": 5,
    "market": 5,
    "smithy": 4,
    "woodcutter": 3,
    "workshop": 3,
    "library": 5,
    "bandit": 5,
    "artificer": 5,
    "poacher": 4,
    "distantshore": 6,
    "village": 3,
    "farmingvillage": 4,
    "councilroom": 5,
    "mine": 5,
    "moneylender": 4,
}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as resp:
        return resp.read().decode("utf-8", "replace")


def list_urls(limit: int = 300) -> list[str]:
    html = fetch(BASE)
    out: list[str] = []
    seen: set[str] = set()
    for name in re.findall(r'href="(games/game__[^"]+\.html)"', html):
        if name in seen:
            continue
        seen.add(name)
        out.append(BASE + name)
        if len(out) >= limit:
            break
    return out


def parse(html: str) -> dict | None:
    m = re.search(r'id="dop-game-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1)) if m else None


def match_top(name: str) -> str | None:
    low = name.lower()
    if "remake" in low:
        return "empire_remake"
    if "groupe 5" in low:
        return "einstein"
    if "ricardo" in low:
        return "ricardo"
    for fam, needles in TOP_NEEDLES.items():
        if fam in ("alves",):
            continue
        if any(n in low for n in needles):
            return fam
    # Toulousain sans befre/alves explicite
    if "toulousain" in low:
        return "toulousain"
    if "alves" in low:
        return "alves"
    if "befre" in low:
        return "befre"
    if "vincent" in low and "bm" in low:
        return "vincent_bm"
    return None


def analyze_player_timeline(data: dict, idx: int) -> dict:
    buys: list[tuple[int, str]] = []
    actions: list[tuple[int, str]] = []
    errors = 0
    for turn in data.get("turns", []):
        if turn.get("p") != idx:
            continue
        t = turn.get("turn", 0)
        for a in turn.get("a", []):
            typ = a.get("t")
            if typ == "B" and a.get("c"):
                buys.append((t, a["c"]))
            elif typ == "A" and a.get("c"):
                actions.append((t, a["c"]))
            elif typ == "X" and a.get("k") == "error":
                errors += 1

    counts: Counter[str] = Counter(c for _, c in buys)
    first: dict[str, int] = {}
    for t, c in buys:
        first.setdefault(c, t)
    first_vp = None
    for t, c in buys:
        if c in VP:
            first_vp = t
            break
    estate_turns = [t for t, c in buys if c == "estate"]
    # Achats à coût connu ≥6 / ≥8 / ≥11 = preuve d'avoir atteint ce seuil ce tour-là
    hits6 = sum(1 for _, c in buys if COST.get(c, 0) >= 6)
    hits8 = sum(1 for _, c in buys if COST.get(c, 0) >= 8)
    hits11 = sum(1 for _, c in buys if COST.get(c, 0) >= 11)
    # Tours où un achat ≥11 a eu lieu
    turns11 = [t for t, c in buys if COST.get(c, 0) >= 11]
    # Proxies "aurait pu" : après un estate, y avait-il silver/gold/magpie dispo? Inconnu.
    # On note seulement le tour + coût opportunité théorique ($2 = estate)
    return {
        "buys": buys,
        "actions": actions,
        "counts": dict(counts),
        "first": first,
        "first_vp": first_vp,
        "estate_turns": estate_turns,
        "hits6": hits6,
        "hits8": hits8,
        "hits11": hits11,
        "turns11": turns11,
        "errors": errors,
        "n_buys": len(buys),
    }


def main() -> None:
    urls = list_urls(280)
    games_out: list[dict] = []
    vs: dict[str, list[dict]] = defaultdict(list)
    error_rows: Counter[str] = Counter()

    for i, url in enumerate(urls):
        data = parse(fetch(url))
        if not data:
            continue
        players = data.get("players", [])
        scores = data.get("scores", [])
        ein_idx = next(
            (j for j, p in enumerate(players) if "groupe 5" in p.lower()), None
        )
        if ein_idx is None:
            continue
        tops_here = []
        for j, p in enumerate(players):
            if j == ein_idx:
                continue
            fam = match_top(p)
            if fam and fam not in ("einstein",):
                tops_here.append((j, fam, p))
        if not tops_here:
            # garder quand même pour stats globales Einstein
            pass

        ranked = sorted(enumerate(scores), key=lambda x: -x[1])
        place = next(k + 1 for k, (j, _) in enumerate(ranked) if j == ein_idx)
        ein = analyze_player_timeline(data, ein_idx)
        stock = data.get("stock", {})
        has_colony = "colony" in stock
        init_colony = stock.get("colony")
        rec = {
            "url": url,
            "id": url.rsplit("/", 1)[-1],
            "players": players,
            "scores": scores,
            "place": place,
            "einstein": ein,
            "has_colony": has_colony,
            "init_colony_stock": init_colony,
            "kingdom": [
                k
                for k in stock
                if k
                not in {
                    "copper",
                    "silver",
                    "gold",
                    "platinum",
                    "curse",
                    "estate",
                    "duchy",
                    "province",
                    "colony",
                }
            ],
            "n_turns": len(data.get("turns", [])),
            "tops": [{"fam": f, "name": n, "idx": j} for j, f, n in tops_here],
        }
        # adversaires timelines
        opp_stats = []
        for j, fam, name in tops_here:
            ot = analyze_player_timeline(data, j)
            opp_stats.append(
                {
                    "fam": fam,
                    "name": name,
                    "score": scores[j],
                    "first_vp": ot["first_vp"],
                    "gold": ot["counts"].get("gold", 0),
                    "colony": ot["counts"].get("colony", 0),
                    "province": ot["counts"].get("province", 0),
                    "estate": ot["counts"].get("estate", 0),
                    "hits11": ot["hits11"],
                    "turns11": ot["turns11"][:5],
                }
            )
            if place > 1:
                vs[fam].append(
                    {
                        "id": rec["id"],
                        "url": url,
                        "ein_score": scores[ein_idx],
                        "opp_score": scores[j],
                        "gap": scores[ein_idx] - scores[j],
                        "ein_gold": ein["counts"].get("gold", 0),
                        "opp_gold": ot["counts"].get("gold", 0),
                        "ein_colony": ein["counts"].get("colony", 0),
                        "opp_colony": ot["counts"].get("colony", 0),
                        "ein_estate": ein["counts"].get("estate", 0),
                        "opp_estate": ot["counts"].get("estate", 0),
                        "ein_first_vp": ein["first_vp"],
                        "opp_first_vp": ot["first_vp"],
                        "ein_hits11": ein["hits11"],
                        "opp_hits11": ot["hits11"],
                        "ein_turns11": ein["turns11"][:8],
                        "opp_turns11": ot["turns11"][:8],
                        "ein_estate_turns": ein["estate_turns"][:12],
                        "place": place,
                        "has_colony": has_colony,
                    }
                )
        rec["opp_stats"] = opp_stats
        games_out.append(rec)

        # classification d'erreurs observables (heuristiques sur données réelles)
        if place > 1:
            if ein["first_vp"] is not None and ein["first_vp"] < 40:
                error_rows["Achat VP precoce (<t40)"] += 1
            if ein["counts"].get("gold", 0) < 12 and has_colony:
                error_rows["Sous-investissement Or (<12, board Colonie)"] += 1
            if has_colony and ein["counts"].get("colony", 0) <= 5 and ein["hits11"] <= 5:
                error_rows["Peu de Colonies / peu de tours a $11"] += 1
            if ein["counts"].get("estate", 0) >= 5:
                error_rows["Accumulation Domaines (>=5)"] += 1
            if place == 2:
                error_rows["Deuxieme place (course perdue en fin)"] += 1
            if ein["errors"]:
                error_rows["Erreurs API"] += ein["errors"]

        if (i + 1) % 40 == 0:
            print(f"... {i+1}/{len(urls)} einstein_games={len(games_out)}")

    # agrégats
    losses = [g for g in games_out if g["place"] > 1]
    wins = [g for g in games_out if g["place"] == 1]
    seconds = [g for g in games_out if g["place"] == 2]

    def avg(xs):
        return round(sum(xs) / len(xs), 2) if xs else None

    summary = {
        "n_einstein_games": len(games_out),
        "wins": len(wins),
        "seconds": len(seconds),
        "losses": len(losses),
        "wr": round(len(wins) / len(games_out), 3) if games_out else 0,
        "avg_first_vp_win": avg([g["einstein"]["first_vp"] for g in wins if g["einstein"]["first_vp"] is not None]),
        "avg_first_vp_loss": avg([g["einstein"]["first_vp"] for g in losses if g["einstein"]["first_vp"] is not None]),
        "avg_gold_win": avg([g["einstein"]["counts"].get("gold", 0) for g in wins]),
        "avg_gold_loss": avg([g["einstein"]["counts"].get("gold", 0) for g in losses]),
        "avg_colony_win": avg([g["einstein"]["counts"].get("colony", 0) for g in wins]),
        "avg_colony_loss": avg([g["einstein"]["counts"].get("colony", 0) for g in losses]),
        "avg_estate_loss": avg([g["einstein"]["counts"].get("estate", 0) for g in losses]),
        "avg_hits11_win": avg([g["einstein"]["hits11"] for g in wins]),
        "avg_hits11_loss": avg([g["einstein"]["hits11"] for g in losses]),
        "error_heuristics": dict(error_rows.most_common()),
        "vs_tops_loss_counts": {k: len(v) for k, v in vs.items()},
    }

    # exemples concrets : 3 défaites vs bowser/toulousain avec timelines
    examples = []
    for fam in ("bowser", "toulousain", "befre", "alves", "marioluigi", "empire"):
        for row in vs.get(fam, [])[:3]:
            examples.append(row)

    out = {
        "summary": summary,
        "examples_vs_tops": examples[:20],
        "vs_by_family": {k: v[:15] for k, v in vs.items()},
        "data_limitations": [
            "Le JSON public (#dop-game-data) expose turns/actions/buys/scores/stock initial.",
            "Il n'expose PAS l'argent de la main ni les piles restantes tour par tour.",
            "hits6/8/11 = nombre d'achats dont le coût catalogue >= seuil (preuve d'avoir eu au moins ce montant ce tour).",
            "On ne peut pas affirmer qu'Einstein 'aurait pu' acheter Or à la place d'un Domaine sans connaître la main.",
            "Harvest Dopynion: pioche = nb types distincts (PAS +$ comme Dominion Cornucopia classique).",
        ],
    }
    path = Path("defeat_audit.json")
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"Écrit {path} examples={len(examples)}")


if __name__ == "__main__":
    main()
