"""Audit scores élevés + wins Jardins (données publiques)."""

from __future__ import annotations

import json
import re
import urllib.request
from collections import Counter, defaultdict

BASE = "https://dopynion.lecalamar.fr/"
UA = {"User-Agent": "EinsteinGardensAudit/1.0"}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as resp:
        return resp.read().decode("utf-8", "replace")


def list_urls(limit: int = 220) -> list[str]:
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


def parse(url: str) -> dict | None:
    m = re.search(r'id="dop-game-data">(.*?)</script>', fetch(url), re.S)
    return json.loads(m.group(1)) if m else None


def fam(name: str) -> str | None:
    low = name.lower()
    if "groupe 5" in low:
        return "einstein"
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
    if "ricardo" in low:
        return "ricardo"
    return None


def main() -> None:
    urls = list_urls(220)
    hi: list[dict] = []
    gwin: dict[str, list[dict]] = defaultdict(list)
    ein: list[dict] = []
    triple_garden_turns = 0

    for i, url in enumerate(urls):
        data = parse(url)
        if not data:
            continue
        players = data["players"]
        scores = data["scores"]
        stock = data.get("stock", {})
        has_g = "gardens" in stock
        ranked = sorted(zip(players, scores), key=lambda x: -x[1])
        mx = max(scores) if scores else 0
        if mx >= 400:
            hi.append(
                {
                    "id": url.rsplit("/", 1)[-1],
                    "scores": list(zip(players, scores)),
                    "max": mx,
                    "n_turns": len(data.get("turns", [])),
                    "gardens_board": has_g,
                }
            )

        buys: dict[str, Counter] = defaultdict(Counter)
        first_vp: dict[str, int] = {}
        # détecter tours avec 3+ gardens achetés/gagnés par un joueur
        turn_gains: dict[tuple[int, int], int] = defaultdict(int)
        for turn in data.get("turns", []):
            pi = turn.get("p")
            if pi is None or pi >= len(players):
                continue
            tnum = turn.get("turn", 0)
            for a in turn.get("a", []):
                if a.get("t") == "B" and a.get("c"):
                    card = a["c"]
                    buys[players[pi]][card] += 1
                    if card in {"province", "colony", "duchy", "estate", "gardens"}:
                        first_vp.setdefault(players[pi], tnum)
                    if card == "gardens":
                        turn_gains[(pi, tnum)] += 1
                # gains via effets parfois typés autrement? souvent B seulement
        for (_pi, _t), n in turn_gains.items():
            if n >= 3:
                triple_garden_turns += 1

        for p, s in zip(players, scores):
            f = fam(p)
            if not f:
                continue
            b = buys[p]
            won = p == ranked[0][0]
            row = {
                "score": s,
                "won": won,
                "gold": b.get("gold", 0),
                "colony": b.get("colony", 0),
                "province": b.get("province", 0),
                "gardens": b.get("gardens", 0),
                "workshop": b.get("workshop", 0),
                "woodcutter": b.get("woodcutter", 0),
                "magpie": b.get("magpie", 0),
                "port": b.get("port", 0),
                "hireling": b.get("hireling", 0),
                "first_vp": first_vp.get(p),
                "has_gardens_board": has_g,
                "n_turns": len(data.get("turns", [])),
                "id": url.rsplit("/", 1)[-1],
            }
            if f == "einstein":
                ein.append(row)
            if won and b.get("gardens", 0) >= 5:
                gwin[f].append(row)
        if (i + 1) % 50 == 0:
            print(f"... {i+1}/{len(urls)}")

    print("HIGH SCORES >=400:", len(hi))
    for h in sorted(hi, key=lambda x: -x["max"])[:10]:
        print(
            h["max"],
            "turns",
            h["n_turns"],
            "gardens_board",
            h["gardens_board"],
            h["scores"][:3],
            h["id"][:45],
        )
    print("triple_garden_buy_turns_observed:", triple_garden_turns)
    print("\nGARDENS WINS (>=5 gardens):")
    for f, rows in sorted(gwin.items(), key=lambda x: -len(x[1])):
        n = len(rows)
        print(
            f,
            "n",
            n,
            "avgG",
            round(sum(r["gardens"] for r in rows) / n, 1),
            "avgScore",
            round(sum(r["score"] for r in rows) / n, 1),
            "ws",
            round(sum(r["workshop"] for r in rows) / n, 2),
            "wc",
            round(sum(r["woodcutter"] for r in rows) / n, 2),
            "magpie",
            round(sum(r["magpie"] for r in rows) / n, 2),
            "colony",
            round(sum(r["colony"] for r in rows) / n, 2),
        )
    ew = [r for r in ein if r["won"]]
    el = [r for r in ein if not r["won"]]
    print("\nEINSTEIN", len(ein), "WR", round(len(ew) / len(ein), 3) if ein else 0)
    if ew:
        print(
            "win gardens/colony/gold/score",
            round(sum(r["gardens"] for r in ew) / len(ew), 2),
            round(sum(r["colony"] for r in ew) / len(ew), 2),
            round(sum(r["gold"] for r in ew) / len(ew), 2),
            round(sum(r["score"] for r in ew) / len(ew), 1),
        )
    if el:
        print(
            "loss gardens/colony/gold",
            round(sum(r["gardens"] for r in el) / len(el), 2),
            round(sum(r["colony"] for r in el) / len(el), 2),
            round(sum(r["gold"] for r in el) / len(el), 2),
        )


if __name__ == "__main__":
    main()
