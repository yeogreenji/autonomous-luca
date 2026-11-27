"""기획 → 명세 → 테스트 교차 검증 → 구현 → 게이트 → 수정."""
from __future__ import annotations

import json
import re

from gates import runner
from gates.g2_behavior import norm

from . import config
from .site import render

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class BuildFailed(Exception):
    def __init__(self, stage: str, reason: str, results=None):
        super().__init__(f"{stage}: {reason}")
        self.stage, self.reason, self.results = stage, reason, results or []


def plan(llm, mem: dict, signals: dict, journal: str) -> dict:
    cfg = config.load()
    existing = [f"{t['slug']} ({t['title']})" for t in mem["tools"]]
    user = config.prompt("plan").format(
        existing="\n".join(existing) or "없음",
        rejected="\n".join(mem.get("rejected_ideas", [])[-20:]) or "없음",
        journal=journal or "없음",
        evergreen="\n".join(cfg["topics"]["evergreen"]),
        signals=json.dumps(signals, ensure_ascii=False)[:3000],
        banned=", ".join(cfg["topics"]["banned_keywords"]),
    )
    r = llm.generate("light", config.prompt("luca_system"), user, temperature=0.9)
    taken = {t["slug"] for t in mem["tools"]} | {x.split(" ")[0] for x in mem.get("rejected_ideas", [])}
    banned = cfg["topics"]["banned_keywords"]
    cands = []
    for c in r.get("candidates", []):
        slug = str(c.get("slug", "")).strip()
        text = f"{c.get('title','')} {c.get('target_query','')} {c.get('why','')}"
        if not SLUG.match(slug) or slug in taken or any(b in text for b in banned):
            continue
        try:
            c["score"] = float(c["demand"]) + float(c["competition_gap"]) + float(c["feasibility"]) * 1.2
        except (KeyError, TypeError, ValueError):
            continue
        cands.append(c)
    if not cands:
        raise BuildFailed("plan", "유효한 후보 없음")
    return max(cands, key=lambda c: c["score"])


def make_spec(llm, idea: dict) -> dict:
    cfg = config.load()
    system = config.prompt("luca_system")
    user = config.prompt("spec").format(
        title=idea["title"], target_query=idea.get("target_query", ""), why=idea.get("why", ""),
        slug=idea["slug"], min_cases=cfg["gates"]["min_test_cases"] + 2,
    )
    spec = llm.generate("light", system, user, temperature=0.3)
    spec["slug"] = idea["slug"]
    spec["target_query"] = idea.get("target_query", "")
    _validate_spec(spec)

    # 같은 계산 규칙으로 독립 계산을 한 번 더 시켜서, 답이 일치하는 케이스만 남긴다
    cases_inputs = [{"name": c["name"], "inputs": c["inputs"]} for c in spec["test_cases"]]
    v = llm.generate(
        "light", system,
        config.prompt("verify").format(
            formula=spec["formula"],
            outputs=json.dumps(spec["outputs"], ensure_ascii=False),
            cases=json.dumps(cases_inputs, ensure_ascii=False),
        ),
        temperature=0.0,
    )
    second = {r.get("name"): r.get("expect", {}) for r in v.get("results", [])}
    kept = []
    for c in spec["test_cases"]:
        other = second.get(c["name"], {})
        if c["expect"] and all(norm(other.get(k, "")) == norm(val) for k, val in c["expect"].items()):
            kept.append(c)
    spec["test_cases"] = kept
    spec["dropped_cases"] = len(cases_inputs) - len(kept)
    if len(kept) < cfg["gates"]["min_test_cases"]:
        raise BuildFailed("spec", f"교차 검증 후 케이스 {len(kept)}개(불일치 {spec['dropped_cases']}개)")
    return spec


def _validate_spec(spec: dict) -> None:
    ids = re.compile(r"^(in|out|btn)-[a-z0-9-]+$")
    if not spec.get("inputs") or not spec.get("outputs") or not spec.get("formula"):
        raise BuildFailed("spec", "입력·출력·계산 규칙 누락")
    for el in spec["inputs"] + spec["outputs"]:
        if not ids.match(str(el.get("id", ""))):
            raise BuildFailed("spec", f"잘못된 id: {el.get('id')}")
    if spec.get("action_id") and not ids.match(spec["action_id"]):
        raise BuildFailed("spec", "잘못된 action_id")
    known = {i["id"] for i in spec["inputs"]}
    outs = {o["id"] for o in spec["outputs"]}
    spec["test_cases"] = [
        c for c in spec.get("test_cases", [])
        if isinstance(c.get("inputs"), dict) and isinstance(c.get("expect"), dict)
        and set(c["inputs"]) <= known and c["expect"] and set(c["expect"]) <= outs
    ]


def build(llm, spec: dict, existing: list[str], prior: dict | None = None, problems: list[str] | None = None):
    """구현하고 게이트를 돌린다. 실패하면 피드백을 주고 최대 N회 다시 쓴다. 통과 시 (impl, html, results)."""
    cfg = config.load()
    system = config.prompt("luca_system")
    spec_for_model = {k: v for k, v in spec.items() if k not in ("dropped_cases",)}
    feedback = ""
    results = []
    for attempt in range(cfg["publishing"]["max_fix_attempts"] + 1):
        if prior is not None and attempt == 0:
            user = config.prompt("improve").format(
                spec=json.dumps(spec_for_model, ensure_ascii=False),
                current=json.dumps(prior, ensure_ascii=False)[:12000],
                problems="\n".join(problems or []) or "없음",
            )
        else:
            user = config.prompt("build").format(spec=json.dumps(spec_for_model, ensure_ascii=False), feedback=feedback)
        impl = llm.generate("strong", system, user, temperature=0.4)
        missing = [k for k in ("title", "description", "tool_html", "tool_js", "explainer_html") if not impl.get(k)]
        if missing:
            feedback = f"직전 응답에 필드가 빠졌다: {', '.join(missing)}"
            continue
        page = render(spec, impl)
        results = runner.run(
            page, spec, impl, cfg, llm=llm, existing=existing,
            review_prompt=config.prompt("review"), system="너는 엄격한 심사위원이다. JSON만 출력한다.",
        )
        if runner.passed(results):
            return impl, page, results
        feedback = runner.feedback(results)
    raise BuildFailed("gates", "수정 후에도 탈락", results)
