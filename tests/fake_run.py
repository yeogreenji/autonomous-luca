"""모의 LLM으로 실제 사이클 코드를 끝까지 실행한다(API 키·네트워크 없이). LUCA_ROOT의 복사본에서 실행할 것."""
import json
import sys

import fixtures
from agent import llm as llm_mod
from agent import main, sources


class FakeGemini:
    def __init__(self, *a, **k):
        self.calls = []
        self.strong_calls = 0

    def generate(self, tier, system, user, want_json=True, temperature=0.7):
        self.calls.append(tier)
        if tier == "light" and "후보 3개" in user:
            return {"candidates": [
                {"slug": "discount-price-calculator", "title": "할인가 계산기", "target_query": "할인가 계산기",
                 "why": "세일 시즌 수요", "demand": 8, "competition_gap": 5, "feasibility": 9},
                {"slug": "BAD SLUG", "title": "x", "demand": 9, "competition_gap": 9, "feasibility": 9},
                {"slug": "stock-pick", "title": "투자 추천 계산기", "demand": 9, "competition_gap": 9, "feasibility": 9},
            ]}
        if tier == "light" and "명세와 테스트 케이스" in user:
            s = fixtures.spec()
            # 교차 검증에서 걸러질 틀린 케이스 하나 추가
            s["test_cases"].append({"name": "틀린 케이스", "inputs": {"in-price": "100", "in-rate": "50"}, "expect": {"out-final": "60원"}})
            return s
        if tier == "light" and "직접 계산하라" in user:
            res = [{"name": c["name"], "expect": c["expect"]} for c in fixtures.SPEC["test_cases"]]
            res.append({"name": "틀린 케이스", "expect": {"out-final": "50원"}})
            return {"results": res}
        if tier == "strong":
            self.strong_calls += 1
            if self.strong_calls == 1:  # 첫 시도는 버그(내림) → 게이트 탈락 → 수정 재시도
                return fixtures.impl(tool_js=fixtures.IMPL["tool_js"].replace("Math.round", "Math.floor"))
            return fixtures.impl()
        if tier == "judge":
            return {"usefulness": 8, "accuracy": 9, "originality": 7, "clarity": 8, "duplicate": False, "problems": ["예시 계산을 하나 더"]}
        raise AssertionError(f"예상 못 한 호출: {tier} {user[:80]}")


llm_mod.Gemini = FakeGemini
main.Gemini = FakeGemini
sources.collect = lambda: ({}, ["offline-test"])
main.sources.collect = sources.collect

cmd = sys.argv[1]
if cmd == "cycle":
    main.run_cycle()
else:
    main.run_health()
