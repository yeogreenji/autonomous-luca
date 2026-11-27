from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class GateResult:
    name: str
    passed: bool
    details: list[str] = field(default_factory=list)
    score: float | None = None

    def summary(self) -> str:
        mark = "통과" if self.passed else "탈락"
        extra = f" ({self.score:g})" if self.score is not None else ""
        why = f": {'; '.join(self.details[:4])}" if self.details and not self.passed else ""
        return f"{self.name} {mark}{extra}{why}"
