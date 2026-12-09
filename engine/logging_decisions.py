"""Journalisation locale des décisions — DÉSACTIVÉE par défaut.

Sur Alwaysdata, écrire un JSONL à chaque BUY consomme I/O/disque et peut
ralentir les réponses. Activer seulement en debug local :
  EINSTEIN_DECISION_LOG=1
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

_lock = threading.Lock()
_LOG_PATH = Path(os.environ.get("EINSTEIN_DECISION_LOG_PATH", "games_bench/decisions.jsonl"))


def log_decision(payload: dict) -> None:
    # Opt-in uniquement (évite I/O en production)
    if os.environ.get("EINSTEIN_DECISION_LOG", "").lower() not in ("1", "true", "yes"):
        return
    try:
        _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        row = {"ts": datetime.now(tz=timezone.utc).isoformat(), **payload}
        line = json.dumps(row, ensure_ascii=False, default=str)
        with _lock:
            with _LOG_PATH.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
    except Exception:
        # Ne jamais casser le bot pour un log
        return
