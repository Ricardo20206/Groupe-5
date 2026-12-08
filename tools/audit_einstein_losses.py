"""Audit wins vs losses Einstein à partir des historiques publics."""

from __future__ import annotations

import json
import re
import urllib.request
from collections import Counter, defaultdict

BASE = "https://dopynion.lecalamar.fr/"
UA = {"User-Agent": "EinsteinAudit/1.0"}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def list_urls(limit: int = 200) -> list[str]:
    html = fetch(BASE)
    urls: list[str] = []
    seen: set[str] = set()
    for name in re.findall(r'href="(games/game__[^"]+\.html)"', html):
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
    return json.loads(m.group(1))


def main() -> None:
    urls = list_urls(200)
    placements: Counter[int] = Counter()
    copy_w: dict[str, list[int]] = defaultdict(list)
    copy_l: dict[str, list[int]] = defaultdict(list)
    act_w: Counter[str] = Counter()
    act_l: Counter[str] = Counter()
    first_vp_w: list[int] = []
    first_vp_l: list[int] = []
    score_w: list[int] = []
    score_l: list[int] = []
    gap_l: list[int] = []
    turns_w: list[int] = []
    turns_l: list[int] = []
    errors_w = errors_l = 0
    n = 0

    for i, url in enumerate(urls):
        data = parse_game(fetch(url))
        if not data:
            continue
        players = data.get("players", [])
        scores = data.get("scores", [])
        idx = next((j for j, p in enumerate(players) if "groupe 5" in p.lower()), None)
        if idx is None:
            continue

        ranked = sorted(enumerate(scores), key=lambda x: -x[1])
        place = next(k + 1 for k, (j, _) in enumerate(ranked) if j == idx)
        placements[place] += 1
        our = scores[idx]
        best = max(scores)

        buys: Counter[str] = Counter()
        acts: Counter[str] = Counter()
        first_vp = None
        errs = 0
        for turn in data.get("turns", []):
            if turn.get("p") != idx:
                continue
            tnum = turn.get("turn", 0)
            for a in turn.get("a", []):
                typ = a.get("t")
                if typ == "B":
                    card = a.get("c")
                    if not card:
                        continue
                    buys[card] += 1
                    if card in {"province", "colony", "duchy", "estate", "gardens"}:
                        if first_vp is None:
                            first_vp = tnum
                elif typ == "A":
                    card = a.get("c")
                    if card:
                        acts[card] += 1
                elif typ == "X" and a.get("k") == "error":
                    errs += 1

        won = place == 1
        if won:
            for card, qty in buys.items():
                copy_w[card].append(qty)
            act_w.update(acts)
            score_w.append(our)
            turns_w.append(len(data.get("turns", [])))
            if first_vp is not None:
                first_vp_w.append(first_vp)
            errors_w += errs
        else:
            for card, qty in buys.items():
                copy_l[card].append(qty)
            act_l.update(acts)
            score_l.append(our)
            gap_l.append(our - best)
            turns_l.append(len(data.get("turns", [])))
            if first_vp is not None:
                first_vp_l.append(first_vp)
            errors_l += errs
        n += 1
        if (i + 1) % 50 == 0:
            print(f"... {i+1}/{len(urls)}")

    def avg(d: dict[str, list[int]]) -> dict[str, float]:
        return {k: round(sum(v) / len(v), 2) for k, v in d.items() if v}

    aw, al = avg(copy_w), avg(copy_l)
    print(f"Einstein games={n}")
    print(f"placements={dict(sorted(placements.items()))}")
    print(f"WR={placements[1]/n:.1%}" if n else "WR=n/a")
    print(f"avg score win={sum(score_w)/len(score_w):.1f}" if score_w else "")
    print(f"avg score loss={sum(score_l)/len(score_l):.1f}" if score_l else "")
    print(f"avg gap loss (our-best)={sum(gap_l)/len(gap_l):.1f}" if gap_l else "")
    print(
        "1stVP win="
        + (f"{sum(first_vp_w)/len(first_vp_w):.1f}" if first_vp_w else "n/a")
        + " loss="
        + (f"{sum(first_vp_l)/len(first_vp_l):.1f}" if first_vp_l else "n/a")
    )
    print(
        "turns win="
        + (f"{sum(turns_w)/len(turns_w):.0f}" if turns_w else "n/a")
        + " loss="
        + (f"{sum(turns_l)/len(turns_l):.0f}" if turns_l else "n/a")
    )
    print(f"API errors win={errors_w} loss={errors_l}")
    keys = sorted(set(aw) | set(al), key=lambda k: -(aw.get(k, 0) + al.get(k, 0)))[:18]
    print("AVG COPIES win vs loss:")
    for k in keys:
        dw = aw.get(k, 0.0)
        dl = al.get(k, 0.0)
        print(f"  {k:15} win={dw:6.2f} loss={dl:6.2f} delta={dw-dl:+6.2f}")
    print("actions win:", act_w.most_common(8))
    print("actions loss:", act_l.most_common(8))


if __name__ == "__main__":
    main()
