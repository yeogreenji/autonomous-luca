"""Claude 예약 작업용 진입점. API 키 없이 Claude가 직접 기획·작성하고, 이 스크립트가 게이트·공개·기록을 맡는다.

python -m agent.manual context            # 오늘 판단에 필요한 상태를 JSON으로 출력
python -m agent.manual check  work.json   # 게이트만 실행(공개 안 함). 수정 반복용
python -m agent.manual submit work.json   # 게이트 실행 → 통과 시 공개, 탈락 시 격리. 기억·일지 갱신

work.json 형식:
{
  "kind": "new" | "improve",
  "idea":   {"slug", "title", "target_query", "why"},
  "spec":   {... spec.md 스키마 ...},
  "impl":   {... build.md 스키마 ...},
  "review": {"usefulness", "accuracy", "originality", "clarity", "duplicate", "problems"}   # 별도 서브에이전트 채점
}
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta

from gates import g6_volume, runner
from gates.base import GateResult

from . import builder, config, site, sources, state
from .main import _fail, _quarantine, _result_dicts, _succeed


def _review_gate(review: dict | None, cfg: dict) -> GateResult:
    keys = ["usefulness", "accuracy", "originality", "clarity"]
    try:
        scores = {k: float(review[k]) for k in keys}
    except (KeyError, TypeError, ValueError):
        return GateResult("G4 독립 채점", False, ["채점 결과 없음 또는 형식 오류"])
    avg = round(sum(scores.values()) / len(keys), 2)
    problems = [str(p) for p in (review.get("problems") or [])][:5]
    ok = avg >= cfg["gates"]["min_quality_score"] and scores["accuracy"] >= 6 and not review.get("duplicate")
    if review.get("duplicate"):
        problems.insert(0, "기존 도구와 중복")
    return GateResult("G4 독립 채점", ok, problems, avg)


def context() -> dict:
    cfg = config.load()
    mem = state.load_memory()
    n_week = state.new_tools_this_week(mem)
    cap = cfg["publishing"]["max_new_tools_per_week"]
    cutoff = state.now_kst() - timedelta(days=14)
    improvable = []
    for t in mem["tools"]:
        if t.get("status") != "live" or (t.get("quality") or 0) >= 8.5:
            continue
        last = t.get("improved_at") or t.get("created_at")
        if last and datetime.fromisoformat(last) > cutoff:
            continue
        improvable.append(t["slug"])
    signals, errs = sources.collect()
    return {
        "now_kst": state.now_kst().isoformat(timespec="minutes"),
        "mode": mem.get("mode", "normal"),
        "consecutive_failures": mem.get("consecutive_failures", 0),
        "new_tools_this_week": n_week,
        "weekly_cap": cap,
        "should_do": "new" if mem.get("mode") != "improve_only" and n_week < cap else ("improve" if improvable else "nothing"),
        "improvable": improvable,
        "tools": [{k: t.get(k) for k in ("slug", "title", "quality", "status", "created_at", "improved_at", "problems")} for t in mem["tools"]],
        "rejected_ideas": mem.get("rejected_ideas", [])[-20:],
        "journal_tail": state.journal_tail(2000),
        "evergreen": cfg["topics"]["evergreen"],
        "seasonal": cfg["topics"].get("seasonal", []),
        "banned_keywords": cfg["topics"]["banned_keywords"],
        "min_test_cases": cfg["gates"]["min_test_cases"],
        "signals": signals,
        "signal_errors": errs,
    }


def _gates(work: dict, mem: dict, cfg: dict) -> tuple[list[GateResult], str]:
    spec, impl = work["spec"], work["impl"]
    spec.setdefault("slug", work["idea"]["slug"])
    spec.setdefault("target_query", work["idea"].get("target_query", ""))
    results: list[GateResult] = []
    if work.get("kind", "new") == "new":
        g6 = g6_volume.check(state.new_tools_this_week(mem), cfg)
        results.append(g6)
        if spec["slug"] in {t["slug"] for t in mem["tools"]}:
            results.append(GateResult("중복 slug", False, [f"{spec['slug']} 이미 존재"]))
    try:
        builder._validate_spec(spec)
    except builder.BuildFailed as e:
        results.append(GateResult("명세", False, [e.reason]))
        return results, ""
    page = site.render(spec, impl)
    results += runner.run(page, spec, impl, cfg, with_review=False)
    results.append(_review_gate(work.get("review"), cfg))
    return results, page


def check(path: str) -> int:
    work = json.loads(open(path, encoding="utf-8").read())
    results, _ = _gates(work, state.load_memory(), config.load())
    for r in results:
        print(r.summary())
        if not r.passed:
            for d in r.details[:8]:
                print(f"    - {d}")
    ok = runner.passed(results)
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def submit(path: str) -> int:
    cfg = config.load()
    work = json.loads(open(path, encoding="utf-8").read())
    mem = state.load_memory()
    mem["cycles"] = mem.get("cycles", 0) + 1
    kind = work.get("kind", "new")
    idea = work["idea"]
    lines = [f"[Claude 예약 작업] {kind}: {idea['slug']} · {idea.get('title','')} · {idea.get('why','')}"]
    results, page = _gates(work, mem, cfg)
    lines += [f"  {r.summary()}" for r in results]
    ok = runner.passed(results)
    if ok:
        spec, impl = work["spec"], work["impl"]
        path_url = site.publish(spec, impl, page)
        review = next(r for r in results if r.name.startswith("G4"))
        now = state.now_kst().isoformat(timespec="seconds")
        existing = next((t for t in mem["tools"] if t["slug"] == spec["slug"]), None)
        if existing:
            existing.update(title=impl["title"], quality=review.score, problems=review.details, improved_at=now, status="live")
            lines.append(f"개선 반영: {path_url} ({review.score}점)")
        else:
            mem["tools"].append({
                "slug": spec["slug"], "title": impl["title"], "summary": spec.get("summary", impl["description"]),
                "target_query": spec.get("target_query", ""), "path": path_url, "status": "live",
                "created_at": now, "improved_at": None, "quality": review.score, "problems": review.details,
            })
            lines.append(f"공개: {path_url}")
        _succeed(mem, lines)
    else:
        if kind == "new":
            mem.setdefault("rejected_ideas", []).append(f"{idea['slug']} (게이트 탈락)")
            mem["rejected_ideas"] = mem["rejected_ideas"][-50:]
        _quarantine(idea["slug"], {"work": work, "gates": _result_dicts(results)})
        lines.append("탈락 → 격리")
        _fail(mem, lines)
    lines.append(f"모드 {mem.get('mode')}, 연속 실패 {mem.get('consecutive_failures', 0)}회")
    mem["last_run"] = state.now_kst().isoformat(timespec="seconds")
    site.rebuild_index(mem)
    state.save_memory(mem)
    state.append_journal("Claude 사이클", lines)
    print("\n".join(lines))
    print("RESULT:", "PUBLISHED" if ok else "QUARANTINED")
    return 0


def note(text: str) -> int:
    """아무 것도 만들지 않은 사이클도 일지에 남긴다."""
    state.append_journal("Claude 사이클", [text])
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "context"
    if cmd == "context":
        print(json.dumps(context(), ensure_ascii=False, indent=2))
        sys.exit(0)
    if cmd == "note":
        sys.exit(note(" ".join(sys.argv[2:])))
    sys.exit({"check": check, "submit": submit}[cmd](sys.argv[2]))
