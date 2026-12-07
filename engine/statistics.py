"""Collecte légère des achats (debug / tuning)."""

from __future__ import annotations

from collections import Counter

from engine.state import GameMemory


def summarize_buys(mem: GameMemory) -> dict[str, int]:
    return dict(Counter(mem.buys_log))
