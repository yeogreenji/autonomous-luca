"""장기 기억: memory.json, journal.md, quota.json."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from . import config

MEMORY = config.STATE / "memory.json"
JOURNAL = config.STATE / "journal.md"

KST = timezone(timedelta(hours=9))


def now_kst() -> datetime:
    return datetime.now(KST)


def load_memory() -> dict:
    if MEMORY.exists():
        return json.loads(MEMORY.read_text(encoding="utf-8"))
    return {
        "version": 1,
        "mode": "normal",
        "consecutive_failures": 0,
        "tools": [],
        "rejected_ideas": [],
        "cycles": 0,
        "next_plan": "",
    }


def save_memory(mem: dict) -> None:
    MEMORY.write_text(json.dumps(mem, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def journal_tail(chars: int = 3000) -> str:
    if not JOURNAL.exists():
        return ""
    return JOURNAL.read_text(encoding="utf-8")[-chars:]


def append_journal(title: str, lines: list[str]) -> None:
    stamp = now_kst().strftime("%Y-%m-%d %H:%M KST")
    body = "\n".join(f"- {l}" for l in lines)
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(f"\n## {stamp} · {title}\n\n{body}\n")


def new_tools_this_week(mem: dict) -> int:
    cutoff = now_kst() - timedelta(days=7)
    n = 0
    for t in mem["tools"]:
        try:
            if datetime.fromisoformat(t["created_at"]) >= cutoff:
                n += 1
        except (KeyError, ValueError):
            continue
    return n
