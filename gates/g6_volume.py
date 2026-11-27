"""G6 발행량: 주간 신규 도구 수 제한(scaled content abuse 방지)."""
from __future__ import annotations

from .base import GateResult


def check(new_this_week: int, cfg: dict) -> GateResult:
    cap = cfg["publishing"]["max_new_tools_per_week"]
    ok = new_this_week < cap
    return GateResult("G6 발행량", ok, [] if ok else [f"이번 주 신규 {new_this_week}개 = 한도 {cap}개"])
