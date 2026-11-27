"""설정과 경로."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("LUCA_ROOT", Path(__file__).resolve().parent.parent))
SITE = ROOT / "site"
TOOLS = SITE / "tools"
STATE = ROOT / "state"
QUARANTINE = STATE / "quarantine"
TEMPLATES = ROOT / "templates"
PROMPTS = ROOT / "agent" / "prompts"


@lru_cache(maxsize=1)
def load() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
