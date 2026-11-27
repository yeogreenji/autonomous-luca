"""게이트 실행기. 앞 게이트가 하나라도 탈락하면 LLM을 쓰는 G4는 건너뛴다(쿼터 절약)."""
from __future__ import annotations

from . import g1_static, g2_behavior, g3_seo, g4_review, g5_policy
from .base import GateResult


def run(page_html: str, spec: dict, impl: dict, cfg: dict, *, llm=None, existing=None, review_prompt="", system="", with_review=True) -> list[GateResult]:
    results = [
        g1_static.check(page_html, spec, impl, cfg),
        g5_policy.check(page_html, impl, cfg),
        g3_seo.check(page_html, impl, cfg),
    ]
    # 정적 검사에서 금지 코드가 나오면 브라우저로 실행하지 않는다
    if results[0].passed:
        results.append(g2_behavior.check(page_html, spec, cfg))
    else:
        results.append(GateResult("G2 동작", False, ["G1 탈락으로 실행 생략"]))
    if with_review and llm is not None and all(r.passed for r in results):
        results.append(g4_review.check(page_html, spec, impl, existing or [], llm, cfg, review_prompt, system))
    return results


def passed(results: list[GateResult]) -> bool:
    return all(r.passed for r in results)


def feedback(results: list[GateResult]) -> str:
    lines = [f"- {r.name}: {d}" for r in results if not r.passed for d in r.details[:6]]
    return "직전 시도가 자동 검수에서 탈락했다. 아래 문제를 모두 고쳐라:\n" + "\n".join(lines) if lines else ""
