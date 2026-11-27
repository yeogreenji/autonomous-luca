"""G4 독립 채점: 코드를 쓰지 않은 모델이 쓸모·정확성·고유성·명료성을 채점."""
from __future__ import annotations

from bs4 import BeautifulSoup

from .base import GateResult


def check(page_html: str, spec: dict, impl: dict, existing: list[str], llm, cfg: dict, prompt_tpl: str, system: str) -> GateResult:
    soup = BeautifulSoup(page_html, "lxml")
    main = soup.find("main")
    text = (main or soup).get_text("\n", strip=True)[:6000]
    page = f"{text}\n\n[계산 규칙]\n{spec.get('formula','')}\n\n[JS 앞부분]\n{impl.get('tool_js','')[:1500]}"
    user = prompt_tpl.format(
        target_query=spec.get("target_query", spec.get("title", "")),
        existing=", ".join(existing) or "없음",
        page=page,
    )
    r = llm.generate("judge", system, user, want_json=True, temperature=0.2)
    keys = ["usefulness", "accuracy", "originality", "clarity"]
    try:
        scores = {k: float(r[k]) for k in keys}
    except (KeyError, TypeError, ValueError):
        return GateResult("G4 독립 채점", False, ["채점 응답 형식 오류"])
    avg = round(sum(scores.values()) / len(keys), 2)
    problems = [str(p) for p in (r.get("problems") or [])][:5]
    ok = avg >= cfg["gates"]["min_quality_score"] and scores["accuracy"] >= 6 and not r.get("duplicate")
    if r.get("duplicate"):
        problems.insert(0, "기존 도구와 중복")
    return GateResult("G4 독립 채점", ok, problems if not ok else problems[:3], avg)
