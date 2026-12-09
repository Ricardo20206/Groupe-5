"""Analyse : que font les tops quand ils battent Groupe 5 ?"""

from __future__ import annotations

import json
import re
import urllib.request
from collections import Counter, defaultdict

BASE = "https://dopynion.lecalamar.fr/"
UA = {"User-Agent": "EinsteinWhyLose/1.0"}

VP = {"province", "colony", "duchy", "estate", "gardens"}
ENGINE = {
    "market",
    "festival",
    "workshop",
    "woodcutter",
    "laboratory",
    "hireling",
    "magpie",
    "port",
    "chapel",
    "witch",
    "library",
    "smithy",
    "adventurer",
}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as resp:
        return resp.read().decode("utf-8", "replace")


def list_urls(limit: int = 250) -> list[str]:
    html = fetch(BASE)
    out, seen = [], set()
    for name in re.findall(r'href="(games/game__[^"]+\.html)"', html):
        if name in seen:
            continue
        seen.add(name)
        out.append(BASE + name)
        if len(out) >= limit:
            break
    return out


def fam(name: str) -> str | None:
    low = name.lower()
    if "groupe 5" in low:
        return "g5"
    if "bowser" in low:
        return "bowser"
    if "befre" in low:
        return "befre"
    if "alves" in low or "toulousain" in low:
        return "toulousain"
    if "remake" in low:
        return "empire_remake"
    if "4eme" in low or "4ème" in low:
        return "empire"
    if "mario" in low or "koopa" in low:
        return "marioluigi"
    return None


STRONG = {"bowser", "befre", "toulousain", "empire", "empire_remake", "marioluigi"}


def parse(url: str) -> dict | None:
    m = re.search(r'id="dop-game-data">(.*?)</script>', fetch(url), re.S)
    return json.loads(m.group(1)) if m else None


def analyze_player(data: dict, pi: int) -> dict:
    buys = Counter()
    first_vp = None
    first_colony = None
    first_gardens = None
    multi_buy_turns = 0
    max_buys_turn = 0
    gardens_in_one = 0
    gold_before_first_vp = 0
    for turn in data.get("turns", []):
        if turn.get("p") != pi:
            continue
        tnum = turn.get("turn", 0)
        turn_buys = []
        for a in turn.get("a", []):
            if a.get("t") != "B" or not a.get("c"):
                continue
            c = a["c"]
            buys[c] += 1
            turn_buys.append(c)
            if c in VP and first_vp is None:
                first_vp = tnum
                gold_before_first_vp = buys.get("gold", 0)
            if c == "colony" and first_colony is None:
                first_colony = tnum
            if c == "gardens" and first_gardens is None:
                first_gardens = tnum
        nbuys = len(turn_buys)
        if nbuys >= 2:
            multi_buy_turns += 1
        max_buys_turn = max(max_buys_turn, nbuys)
        gardens_in_one = max(gardens_in_one, sum(1 for x in turn_buys if x == "gardens"))
    return {
        "buys": buys,
        "first_vp": first_vp,
        "first_colony": first_colony,
        "first_gardens": first_gardens,
        "gold_before_vp": gold_before_first_vp,
        "multi_buy_turns": multi_buy_turns,
        "max_buys_turn": max_buys_turn,
        "gardens_in_one": gardens_in_one,
        "gold": buys.get("gold", 0),
        "colony": buys.get("colony", 0),
        "province": buys.get("province", 0),
        "gardens": buys.get("gardens", 0),
        "estate": buys.get("estate", 0),
        "duchy": buys.get("duchy", 0),
        "market": buys.get("market", 0),
        "festival": buys.get("festival", 0),
        "workshop": buys.get("workshop", 0),
        "woodcutter": buys.get("woodcutter", 0),
        "hireling": buys.get("hireling", 0),
        "lab": buys.get("laboratory", 0),
        "magpie": buys.get("magpie", 0),
        "port": buys.get("port", 0),
        "chapel": buys.get("chapel", 0),
        "witch": buys.get("witch", 0),
        "copper": buys.get("copper", 0),
    }


def main() -> None:
    losses: list[dict] = []
    for i, url in enumerate(list_urls(250)):
        data = parse(url)
        if not data:
            continue
        players = data["players"]
        scores = data["scores"]
        fams = [fam(p) for p in players]
        if "g5" not in fams:
            continue
        gi = fams.index("g5")
        ranked = sorted(range(len(players)), key=lambda i: -scores[i])
        if ranked[0] == gi:
            continue  # g5 a gagné
        winner_i = ranked[0]
        wf = fams[winner_i]
        if wf not in STRONG:
            continue
        g5 = analyze_player(data, gi)
        win = analyze_player(data, winner_i)
        losses.append(
            {
                "id": url.rsplit("/", 1)[-1],
                "winner": players[winner_i],
                "wf": wf,
                "score_w": scores[winner_i],
                "score_g5": scores[gi],
                "gap": scores[winner_i] - scores[gi],
                "n_turns": len(data.get("turns", [])),
                "n_players": len(players),
                "gardens_board": "gardens" in data.get("stock", {}),
                "colony_board": "colony" in data.get("stock", {}),
                "stock": sorted(data.get("stock", {}).keys()),
                "g5": g5,
                "win": win,
            }
        )
        if (i + 1) % 50 == 0:
            print(f"... {i+1}")

    print(f"\nDEFAITES G5 vs TOPS: {len(losses)}")
    by = Counter(r["wf"] for r in losses)
    print("par adversaire:", dict(by.most_common()))

    if not losses:
        return

    def avg(rows, key, side="win"):
        return round(sum(r[side][key] for r in rows) / len(rows), 2)

    print("\n=== MOYENNES gagnant vs G5 (sur ces défaites) ===")
    keys = [
        "gold",
        "colony",
        "province",
        "gardens",
        "estate",
        "duchy",
        "market",
        "festival",
        "workshop",
        "hireling",
        "lab",
        "magpie",
        "port",
        "chapel",
        "copper",
        "first_vp",
        "multi_buy_turns",
        "max_buys_turn",
        "gardens_in_one",
    ]
    print(f"{'metric':18s} {'TOP':>8s} {'G5':>8s} {'delta':>8s}")
    for k in keys:
        tw = avg(losses, k, "win")
        tg = avg(losses, k, "g5")
        print(f"{k:18s} {tw:8.2f} {tg:8.2f} {tw-tg:8.2f}")

    print("\n=== PAR ADVERSAIRE (pattern) ===")
    for opp in sorted(by.keys(), key=lambda x: -by[x]):
        rows = [r for r in losses if r["wf"] == opp]
        print(f"\n{opp} ({len(rows)} défaites G5)")
        print(
            "  score moyen",
            round(sum(r["score_w"] for r in rows) / len(rows), 1),
            "vs",
            round(sum(r["score_g5"] for r in rows) / len(rows), 1),
            "gap",
            round(sum(r["gap"] for r in rows) / len(rows), 1),
        )
        print(
            "  gardens_board%",
            round(100 * sum(r["gardens_board"] for r in rows) / len(rows)),
            "avgTurns",
            round(sum(r["n_turns"] for r in rows) / len(rows)),
        )
        print(
            "  TOP gold/col/gard/est/mkt/fest/ws",
            avg(rows, "gold"),
            avg(rows, "colony"),
            avg(rows, "gardens"),
            avg(rows, "estate"),
            avg(rows, "market"),
            avg(rows, "festival"),
            avg(rows, "workshop"),
            "first_vp",
            avg(rows, "first_vp"),
        )
        print(
            "  G5  gold/col/gard/est/mkt",
            avg(rows, "gold", "g5"),
            avg(rows, "colony", "g5"),
            avg(rows, "gardens", "g5"),
            avg(rows, "estate", "g5"),
            avg(rows, "market", "g5"),
            "first_vp",
            avg(rows, "first_vp", "g5"),
        )
        # top 3 exemples
        for r in sorted(rows, key=lambda x: -x["gap"])[:2]:
            print(
                "  ex",
                r["id"][:42],
                r["score_w"],
                ">",
                r["score_g5"],
                "G",
                r["win"]["gardens"],
                "C",
                r["win"]["colony"],
                "Mkt",
                r["win"]["market"],
                "1stVP",
                r["win"]["first_vp"],
                "| G5 G",
                r["g5"]["gardens"],
                "C",
                r["g5"]["colony"],
                "1stVP",
                r["g5"]["first_vp"],
            )

    # Patterns de fin
    print("\n=== COMMENT ILS GAGNENT (classification) ===")
    patterns = Counter()
    for r in losses:
        w = r["win"]
        if w["gardens"] >= 8 and w["colony"] >= 4:
            patterns["HYBRID jardins+colonies"] += 1
        elif w["gardens"] >= 10:
            patterns["JARDINS massifs"] += 1
        elif w["colony"] >= 8:
            patterns["COLONIE dense"] += 1
        elif w["province"] >= 6 and w["colony"] < 4:
            patterns["PROVINCES BM"] += 1
        else:
            patterns["autre / mixte"] += 1
        if w["market"] + w["festival"] >= 2:
            patterns["  + moteur multi-achat"] += 1
        if w["first_vp"] and r["g5"]["first_vp"] and w["first_vp"] > r["g5"]["first_vp"] + 8:
            patterns["  + green plus TARD que G5"] += 1
        if w["colony"] > r["g5"]["colony"] + 2:
            patterns["  + nettement plus de Colonies"] += 1
        if w["gardens"] > r["g5"]["gardens"] + 5:
            patterns["  + nettement plus de Jardins"] += 1
    for k, v in patterns.most_common():
        print(f"  {k}: {v}/{len(losses)}")


if __name__ == "__main__":
    main()
