"""Analyse défaites Groupe 5 / Einstein vs bots forts : achats, timing, fin."""

from __future__ import annotations

import json
import re
import urllib.request
from collections import Counter, defaultdict

BASE = "https://dopynion.lecalamar.fr/"
UA = {"User-Agent": "EinsteinStrongAudit/1.0"}

STRONG = {
    "bowser",
    "befre",
    "empire",
    "empire_remake",
    "alves",
    "toulousain",
    "marioluigi",
    "koopa",
}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read().decode("utf-8", "replace")


def list_urls(limit: int = 280) -> list[str]:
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
    if "groupe 5" in low or "einstein" in low:
        return "g5"
    if "bowser" in low:
        return "bowser"
    if "befre" in low:
        return "befre"
    if "alves" in low or "toulousain" in low:
        return "toulousain"
    if "remake" in low:
        return "empire_remake"
    if "4eme" in low or "4ème" in low or "empire of" in low:
        return "empire"
    if "mario" in low or "koopa" in low:
        return "marioluigi"
    if "ricardo" in low:
        return "ricardo"
    return None


def end_trigger(data: dict) -> str:
    stock = data.get("stock", {})
    # piles à 0 en fin
    empty = [k for k, v in stock.items() if isinstance(v, int) and v == 0]
    if "province" in empty:
        return "provinces_empty"
    if "colony" in empty:
        return "colonies_empty"
    if len(empty) >= 3:
        return f"multi_pile:{','.join(sorted(empty)[:5])}"
    return "other:" + ",".join(sorted(empty)[:6])


def analyze(data: dict, url: str) -> dict | None:
    players = data["players"]
    scores = data["scores"]
    families = [fam(p) for p in players]
    if "g5" not in families:
        return None
    g5_i = families.index("g5")
    ranked = sorted(range(len(players)), key=lambda i: -scores[i])
    winner_i = ranked[0]
    g5_won = winner_i == g5_i
    # focus défaites vs fort
    winner_f = families[winner_i]
    if g5_won:
        return None
    if winner_f not in STRONG and winner_f != "ricardo":
        # garder quand même si score winner élevé
        if scores[winner_i] < 200:
            return None

    buys: dict[int, Counter] = defaultdict(Counter)
    first_vp: dict[int, tuple[str, int]] = {}
    first_gold: dict[int, int] = {}
    multi_buy_turns: dict[int, int] = defaultdict(int)
    gardens_burst: dict[int, int] = defaultdict(int)  # max gardens/turn
    actions_played: dict[int, Counter] = defaultdict(Counter)
    turns_11ish: dict[int, int] = defaultdict(int)  # buy cost proxy via colony/plat

    for turn in data.get("turns", []):
        pi = turn.get("p")
        if pi is None or pi >= len(players):
            continue
        tnum = turn.get("turn", 0)
        turn_buys = []
        g_buys = 0
        for a in turn.get("a", []):
            if a.get("t") == "A" and a.get("c"):
                actions_played[pi][a["c"]] += 1
            if a.get("t") == "B" and a.get("c"):
                c = a["c"]
                buys[pi][c] += 1
                turn_buys.append(c)
                if c == "gardens":
                    g_buys += 1
                if c in {"province", "colony", "duchy", "estate", "gardens"}:
                    first_vp.setdefault(pi, (c, tnum))
                if c == "gold":
                    first_gold.setdefault(pi, tnum)
                if c in {"colony", "platinum"}:
                    turns_11ish[pi] += 1
        if len(turn_buys) >= 2:
            multi_buy_turns[pi] += 1
        if g_buys > gardens_burst[pi]:
            gardens_burst[pi] = g_buys

    stock = data.get("stock", {})
    kingdom = sorted(
        k
        for k in stock
        if k
        not in {
            "copper",
            "silver",
            "gold",
            "estate",
            "duchy",
            "province",
            "colony",
            "platinum",
            "curse",
            "cursedgold",
        }
    )

    def pack(i: int) -> dict:
        b = buys[i]
        return {
            "name": players[i],
            "fam": families[i],
            "score": scores[i],
            "buys": dict(b),
            "gold": b.get("gold", 0),
            "silver": b.get("silver", 0),
            "colony": b.get("colony", 0),
            "province": b.get("province", 0),
            "duchy": b.get("duchy", 0),
            "estate": b.get("estate", 0),
            "gardens": b.get("gardens", 0),
            "market": b.get("market", 0),
            "festival": b.get("festival", 0),
            "workshop": b.get("workshop", 0),
            "woodcutter": b.get("woodcutter", 0),
            "magpie": b.get("magpie", 0),
            "port": b.get("port", 0),
            "hireling": b.get("hireling", 0),
            "lab": b.get("laboratory", 0),
            "chapel": b.get("chapel", 0),
            "witch": b.get("witch", 0),
            "copper": b.get("copper", 0),
            "first_vp": first_vp.get(i),
            "first_gold": first_gold.get(i),
            "multi_buy_turns": multi_buy_turns[i],
            "max_gardens_turn": gardens_burst[i],
            "colony_or_plat_buys": turns_11ish[i],
            "top_actions": actions_played[i].most_common(8),
            "top_buys": b.most_common(12),
        }

    return {
        "id": url.rsplit("/", 1)[-1],
        "n_turns": len(data.get("turns", [])),
        "n_players": len(players),
        "kingdom": kingdom,
        "has_gardens": "gardens" in stock,
        "has_colony": "colony" in stock,
        "end": end_trigger(data),
        "scores": list(zip(players, scores)),
        "winner": pack(winner_i),
        "g5": pack(g5_i),
        "margin": scores[winner_i] - scores[g5_i],
    }


def avg(rows: list[dict], key: str) -> float:
    if not rows:
        return 0.0
    return sum(r[key] for r in rows) / len(rows)


def main() -> None:
    urls = list_urls(280)
    losses: list[dict] = []
    by_opp: dict[str, list[dict]] = defaultdict(list)

    for i, url in enumerate(urls):
        try:
            m = re.search(r'id="dop-game-data">(.*?)</script>', fetch(url), re.S)
            if not m:
                continue
            data = json.loads(m.group(1))
        except Exception:
            continue
        row = analyze(data, url)
        if row:
            losses.append(row)
            wf = row["winner"]["fam"] or "other"
            by_opp[wf].append(row)
        if (i + 1) % 40 == 0:
            print(f"... {i+1}/{len(urls)} losses_so_far={len(losses)}")

    print("\n=== DEFAITES G5 vs FORTS:", len(losses), "===")
    print(
        "margin_avg",
        round(sum(r["margin"] for r in losses) / len(losses), 1) if losses else 0,
    )

    print("\n--- Par adversaire ---")
    for fam_name, rows in sorted(by_opp.items(), key=lambda x: -len(x[1])):
        w = [r["winner"] for r in rows]
        g = [r["g5"] for r in rows]
        n = len(rows)
        print(
            f"\n{fam_name} n={n} "
            f"avgW_score={avg(w,'score'):.0f} avgG5={avg(g,'score'):.0f} "
            f"margin={sum(r['margin'] for r in rows)/n:.0f}"
        )
        print(
            f"  WINNER avg: gold={avg(w,'gold'):.1f} col={avg(w,'colony'):.1f} "
            f"prov={avg(w,'province'):.1f} duch={avg(w,'duchy'):.1f} "
            f"est={avg(w,'estate'):.1f} gard={avg(w,'gardens'):.1f} "
            f"mkt={avg(w,'market'):.1f} fest={avg(w,'festival'):.1f} "
            f"ws={avg(w,'workshop'):.1f} wc={avg(w,'woodcutter'):.1f} "
            f"mag={avg(w,'magpie'):.1f} port={avg(w,'port'):.1f} "
            f"hir={avg(w,'hireling'):.1f} lab={avg(w,'lab'):.1f} "
            f"chapel={avg(w,'chapel'):.1f} witch={avg(w,'witch'):.1f} "
            f"copper={avg(w,'copper'):.1f}"
        )
        print(
            f"  G5     avg: gold={avg(g,'gold'):.1f} col={avg(g,'colony'):.1f} "
            f"prov={avg(g,'province'):.1f} duch={avg(g,'duchy'):.1f} "
            f"est={avg(g,'estate'):.1f} gard={avg(g,'gardens'):.1f} "
            f"mkt={avg(g,'market'):.1f} fest={avg(g,'festival'):.1f} "
            f"ws={avg(g,'workshop'):.1f} hir={avg(g,'hireling'):.1f} "
            f"lab={avg(g,'lab'):.1f} mag={avg(g,'magpie'):.1f}"
        )
        print(
            f"  timing WIN first_vp_turn={sum((r['winner']['first_vp'] or (None,0))[1] for r in rows)/n:.0f} "
            f"first_gold={sum((r['winner']['first_gold'] or 0) for r in rows)/n:.0f} "
            f"multi_buy_turns={avg(w,'multi_buy_turns'):.1f} "
            f"maxG/turn={avg(w,'max_gardens_turn'):.1f} "
            f"col/plat_buys={avg(w,'colony_or_plat_buys'):.1f}"
        )
        print(
            f"  timing G5  first_vp_turn={sum((r['g5']['first_vp'] or (None,0))[1] for r in rows)/n:.0f} "
            f"first_gold={sum((r['g5']['first_gold'] or 0) for r in rows)/n:.0f} "
            f"multi_buy={avg(g,'multi_buy_turns'):.1f}"
        )
        # top buy cards aggregated
        agg = Counter()
        act = Counter()
        for r in rows:
            for c, nbuy in r["winner"]["buys"].items():
                if c not in {
                    "copper",
                    "silver",
                    "gold",
                    "estate",
                    "duchy",
                    "province",
                    "colony",
                    "curse",
                }:
                    agg[c] += nbuy
            for c, nact in r["winner"]["top_actions"]:
                act[c] += nact
        print("  kingdom buys (sum):", agg.most_common(10))
        print("  actions played (sum):", act.most_common(8))
        ends = Counter(r["end"] for r in rows)
        print("  fins:", ends.most_common(4))
        gardens_boards = sum(1 for r in rows if r["has_gardens"])
        print(f"  plateaux Jardins: {gardens_boards}/{n}")

    # Exemples concrets top margins
    print("\n=== EXEMPLES CONCRETS (plus gros écarts) ===")
    for r in sorted(losses, key=lambda x: -x["margin"])[:8]:
        w, g = r["winner"], r["g5"]
        print(
            f"\n{r['id'][:42]} turns={r['n_turns']} margin={r['margin']} "
            f"end={r['end']} gardens_board={r['has_gardens']}"
        )
        print(f"  W {w['name']} ({w['fam']}) {w['score']} VP | buys {w['top_buys']}")
        print(f"    first_vp={w['first_vp']} first_gold={w['first_gold']} "
              f"multi_buy={w['multi_buy_turns']} acts={w['top_actions'][:5]}")
        print(f"  G5 {g['score']} VP | buys {g['top_buys']}")
        print(f"    first_vp={g['first_vp']} first_gold={g['first_gold']} "
              f"col={g['colony']} gard={g['gardens']} gold={g['gold']}")
        print(f"  kingdom: {r['kingdom']}")

    # Patterns récurrents
    print("\n=== PATTERNS GAGNANTS RECURRENTS ===")
    patterns = Counter()
    for r in losses:
        w = r["winner"]
        tags = []
        if w["gardens"] >= 8:
            tags.append("gardens_engine")
        if w["colony"] >= 6:
            tags.append("colony_dense")
        if w["market"] + w["festival"] >= 2:
            tags.append("multibuy")
        if w["workshop"] + w["woodcutter"] >= 1:
            tags.append("gainers")
        if w["estate"] + w["duchy"] >= 15:
            tags.append("vp_flood")
        if w["hireling"] >= 2:
            tags.append("hireling")
        if w["chapel"] >= 1:
            tags.append("chapel")
        if w["witch"] >= 1:
            tags.append("witch")
        if w["gold"] >= 10 and w["colony"] >= 5:
            tags.append("classic_bm_colony")
        if not tags:
            tags.append("other")
        for t in tags:
            patterns[t] += 1
    print(patterns.most_common())

    out = {
        "n_losses": len(losses),
        "by_opp": {k: len(v) for k, v in by_opp.items()},
        "examples": [
            {
                "id": r["id"],
                "margin": r["margin"],
                "winner": r["winner"]["name"],
                "w_score": r["winner"]["score"],
                "g5_score": r["g5"]["score"],
                "w_buys": r["winner"]["top_buys"],
                "g5_buys": r["g5"]["top_buys"],
            }
            for r in sorted(losses, key=lambda x: -x["margin"])[:15]
        ],
    }
    with open("tools/strong_vs_g5_summary.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\nWrote tools/strong_vs_g5_summary.json")


if __name__ == "__main__":
    main()
