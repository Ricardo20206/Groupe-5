"""Journalisation locale des décisions (n'altère pas les réponses API)."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

_lock = threading.Lock()
_LOG_PATH = Path(os.environ.get("EINSTEIN_DECISION_LOG", "games_bench/decisions.jsonl"))


def log_decision(payload: dict) -> None:
    if os.environ.get("EINSTEIN_DECISION_LOG_DISABLE", "").lower() in ("1", "true"):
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
