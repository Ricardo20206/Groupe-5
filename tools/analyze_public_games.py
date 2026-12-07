"""
Collecte et analyse les historiques publics Dopynion (page d'accueil + JSON #dop-game-data).

Usage:
  python tools/analyze_public_games.py
  python tools/analyze_public_games.py --limit 200 --out analysis_report.json
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

BASE = "https://dopynion.lecalamar.fr/"
UA = {"User-Agent": "EinsteinAnalyzer/1.0 (academic)"}

# Noms observés dans les replays / sites
TOP_NEEDLES = {
    "alves": ["toulousain", "alves"],
    "bowser": ["bowser"],
    "marioluigi": ["koopa", "mario"],
    "empire": ['4ème empire "vrai"', "4eme empire \"vrai\"", "le 4ème empire \"vrai\""],
    "empire_remake": ["remake"],
    "befre": ["befre", "toulousain"],  # befre se présente souvent Toulousain
    "einstein": ["groupe 5"],
}


def fetch(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def list_recent_game_urls(limit: int = 200) -> list[str]:
    html = fetch(BASE)
    names = re.findall(r'href="(games/game__[^"]+\.html)"', html)
    # dédup en gardant l'ordre
    seen: set[str] = set()
    urls: list[str] = []
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        urls.append(BASE + name)
        if len(urls) >= limit:
            break
    return urls


def parse_game(html: str) -> dict | None:
    m = re.search(r'id="dop-game-data">(.*?)</script>', html, re.S)
    if not m:
        return None
    data = json.loads(m.group(1))
    players: list[str] = data.get("players", [])
    scores: list[int] = data.get("scores", [])
    stock = data.get("stock", {})
    kingdom = [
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
    ]
    buys: dict[str, Counter] = defaultdict(Counter)
    actions: dict[str, Counter] = defaultdict(Counter)
    first_buy_turn: dict[str, dict[str, int]] = defaultdict(dict)
    vp_first_turn: dict[str, int | None] = {p: None for p in players}
    errors = 0
    for turn in data.get("turns", []):
        pi = turn.get("p")
        if pi is None or pi >= len(players):
            continue
        pname = players[pi]
        tnum = turn.get("turn", 0)
        for a in turn.get("a", []):
            typ = a.get("t")
            if typ == "B":
                card = a.get("c")
                if not card:
                    continue
                buys[pname][card] += 1
                if card not in first_buy_turn[pname]:
                    first_buy_turn[pname][card] = tnum
                if card in {"province", "colony", "duchy", "estate", "gardens"}:
                    if vp_first_turn[pname] is None:
                        vp_first_turn[pname] = tnum
            elif typ == "A":
                card = a.get("c")
                if card:
                    actions[pname][card] += 1
            elif typ == "X" and a.get("k") == "error":
                errors += 1
    ranked = sorted(zip(players, scores), key=lambda x: -x[1])
    winner = ranked[0][0] if ranked else None
    return {
        "date": data.get("date"),
        "players": players,
        "scores": scores,
        "kingdom": kingdom,
        "buys": {p: dict(buys[p]) for p in players},
        "actions": {p: dict(actions[p]) for p in players},
        "first_buy_turn": {p: first_buy_turn[p] for p in players},
        "vp_first_turn": vp_first_turn,
        "winner": winner,
        "ranked": ranked,
        "n_turns": len(data.get("turns", [])),
        "errors": errors,
        "stock_start": stock,
    }


def match_family(name: str) -> str | None:
    low = name.lower()
    # remake avant empire
    if "remake" in low:
        return "empire_remake"
    if "4ème empire" in low or "4eme empire" in low:
        return "empire"
    if "bowser" in low:
        return "bowser"
    if "koopa" in low or "mario" in low:
        return "marioluigi"
    if "groupe 5" in low:
        return "einstein"
    if "befre" in low:
        return "befre"
    # Toulousain : alves (V8) et befre — on tague toulousain générique
    if "toulousain" in low:
        return "toulousain"
    return None


def analyze(games: list[dict]) -> dict:
    by_family: dict[str, list[dict]] = defaultdict(list)
    buy_freq_win: dict[str, Counter] = defaultdict(Counter)
    buy_freq_all: dict[str, Counter] = defaultdict(Counter)
    buy_sum_win: dict[str, Counter] = defaultdict(Counter)
    games_played: Counter = Counter()
    wins: Counter = Counter()
    score_sum: dict[str, float] = defaultdict(float)
    first_vp: dict[str, list[int]] = defaultdict(list)
    first_card: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    combo_wins: dict[str, Counter] = defaultdict(Counter)

    for g in games:
        for p, s in zip(g["players"], g["scores"]):
            fam = match_family(p)
            if fam is None:
                continue
            games_played[fam] += 1
            score_sum[fam] += s
            won = p == g["winner"]
            if won:
                wins[fam] += 1
            buys = g["buys"].get(p, {})
            for card, n in buys.items():
                buy_freq_all[fam][card] += 1
                buy_sum_win[fam][card] += 0  # ensure key
                if won:
                    buy_freq_win[fam][card] += 1
                    buy_sum_win[fam][card] += n
            if won:
                # combo = frozenset des actions achetées
                acts = frozenset(
                    c
                    for c in buys
                    if c
                    not in {
                        "copper",
                        "silver",
                        "gold",
                        "platinum",
                        "estate",
                        "duchy",
                        "province",
                        "colony",
                        "curse",
                    }
                )
                if acts:
                    combo_wins[fam][tuple(sorted(acts))] += 1
            vpt = g["vp_first_turn"].get(p)
            if vpt is not None:
                first_vp[fam].append(vpt)
            for card, t in g["first_buy_turn"].get(p, {}).items():
                first_card[fam][card].append(t)
            by_family[fam].append(
                {
                    "won": won,
                    "score": s,
                    "buys": buys,
                    "actions": g["actions"].get(p, {}),
                    "kingdom": g["kingdom"],
                    "n_turns": g["n_turns"],
                }
            )

    report: dict = {"families": {}, "n_games_parsed": len(games)}
    for fam, n in games_played.items():
        w = wins[fam]
        avg_buys_win = {}
        if w:
            for card, total in buy_sum_win[fam].items():
                if buy_freq_win[fam][card]:
                    avg_buys_win[card] = round(total / w, 2)
        top_buys_win = buy_freq_win[fam].most_common(15)
        top_combos = combo_wins[fam].most_common(8)
        avg_first_vp = (
            round(sum(first_vp[fam]) / len(first_vp[fam]), 1) if first_vp[fam] else None
        )
        avg_first = {
            card: round(sum(ts) / len(ts), 1)
            for card, ts in first_card[fam].items()
            if len(ts) >= max(3, n // 10)
        }
        # trier avg_first par tour moyen
        avg_first_sorted = dict(sorted(avg_first.items(), key=lambda x: x[1])[:20])
        report["families"][fam] = {
            "games": n,
            "wins": w,
            "winrate": round(w / n, 3) if n else 0,
            "avg_score": round(score_sum[fam] / n, 1) if n else 0,
            "avg_first_vp_turn": avg_first_vp,
            "cards_in_winning_games_freq": top_buys_win,
            "avg_copies_in_wins": dict(
                sorted(avg_buys_win.items(), key=lambda x: -x[1])[:20]
            ),
            "avg_first_buy_turn": avg_first_sorted,
            "top_winning_combos": [
                {"cards": list(cards), "count": c} for cards, c in top_combos
            ],
        }
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--out", type=Path, default=Path("analysis_report.json"))
    parser.add_argument("--sleep", type=float, default=0.05)
    args = parser.parse_args()

    urls = list_recent_game_urls(args.limit)
    print(f"URLs trouvées: {len(urls)}")
    games: list[dict] = []
    for i, url in enumerate(urls, 1):
        try:
            html = fetch(url)
            g = parse_game(html)
            if g:
                g["url"] = url
                games.append(g)
        except Exception as exc:
            print(f"FAIL {url}: {exc}")
        if i % 25 == 0:
            print(f"  … {i}/{len(urls)} parsés={len(games)}")
        time.sleep(args.sleep)

    report = analyze(games)
    # focus tops
    print("\n=== RÉSUMÉ PAR FAMILLE ===")
    for fam, data in sorted(
        report["families"].items(), key=lambda x: -x[1]["games"]
    ):
        print(
            f"{fam:15} games={data['games']:3} wins={data['wins']:3} "
            f"WR={data['winrate']:.1%} avgVP={data['avg_score']} "
            f"1stVP@t={data['avg_first_vp_turn']}"
        )
        print("  top win cards:", data["cards_in_winning_games_freq"][:8])
        print("  avg copies wins:", list(data["avg_copies_in_wins"].items())[:8])
        print("  first buys:", list(data["avg_first_buy_turn"].items())[:10])

    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRapport écrit: {args.out}")


if __name__ == "__main__":
    main()
