"""루카 한 사이클 실행.

python -m agent.main cycle   # 하루 2회: 신규 제작 또는 기존 개선
python -m agent.main health  # 매일: 공개된 페이지 재검사, 실패 시 롤백
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta

import requests

from gates import g6_volume, runner

from . import builder, config, site, sources, state
from .llm import Gemini, LLMError, QuotaExhausted


def _quarantine(name: str, payload: dict) -> None:
    config.QUARANTINE.mkdir(parents=True, exist_ok=True)
    stamp = state.now_kst().strftime("%Y%m%d-%H%M")
    (config.QUARANTINE / f"{stamp}-{name}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8"
    )
    # 격리 파일은 최근 30개만 보관
    files = sorted(config.QUARANTINE.glob("*.json"))
    for old in files[:-30]:
        old.unlink()


def _result_dicts(results) -> list[dict]:
    return [{"gate": r.name, "passed": r.passed, "score": r.score, "details": r.details[:6]} for r in results]


def _fail(mem: dict, lines: list[str]) -> None:
    cfg = config.load()
    mem["consecutive_failures"] = mem.get("consecutive_failures", 0) + 1
    if mem["consecutive_failures"] >= cfg["publishing"]["kill_switch_consecutive_failures"]:
        if mem.get("mode") != "improve_only":
            lines.append(f"킬 스위치 작동: {mem['consecutive_failures']}회 연속 실패, 신규 제작 중단하고 개선 모드로 전환")
        mem["mode"] = "improve_only"


def _succeed(mem: dict, lines: list[str]) -> None:
    if mem.get("mode") == "improve_only":
        lines.append("개선 성공으로 정상 모드 복귀")
    mem["consecutive_failures"] = 0
    mem["mode"] = "normal"


def cycle_new(llm, mem: dict, lines: list[str]) -> bool:
    signals, errs = sources.collect()
    if errs:
        lines.append(f"수집 실패(무시): {', '.join(errs)}")
    idea = builder.plan(llm, mem, signals, state.journal_tail())
    lines.append(f"선택: {idea['slug']} · {idea['title']} (점수 {idea['score']:.1f}) · {idea.get('why','')}")
    try:
        spec = builder.make_spec(llm, idea)
        lines.append(f"명세: 케이스 {len(spec['test_cases'])}개 확정, 교차 검증 불일치 {spec['dropped_cases']}개 제외")
        existing = [f"{t['slug']} ({t['title']})" for t in mem["tools"] if t.get("status") == "live"]
        impl, page, results = builder.build(llm, spec, existing)
    except builder.BuildFailed as e:
        mem.setdefault("rejected_ideas", []).append(f"{idea['slug']} ({e.stage}: {e.reason})")
        mem["rejected_ideas"] = mem["rejected_ideas"][-50:]
        _quarantine(idea["slug"], {"idea": idea, "stage": e.stage, "reason": e.reason, "gates": _result_dicts(e.results)})
        lines.append(f"탈락 → 격리: {e}")
        lines += [f"  {r.summary()}" for r in e.results]
        return False
    path = site.publish(spec, impl, page)
    review = next((r for r in results if r.name.startswith("G4")), None)
    mem["tools"].append(
        {
            "slug": spec["slug"],
            "title": impl["title"],
            "summary": spec.get("summary", impl["description"]),
            "target_query": spec.get("target_query", ""),
            "path": path,
            "status": "live",
            "created_at": state.now_kst().isoformat(timespec="seconds"),
            "improved_at": None,
            "quality": review.score if review else None,
            "problems": review.details if review else [],
        }
    )
    lines.append(f"공개: {path}")
    lines += [f"  {r.summary()}" for r in results]
    return True


def cycle_improve(llm, mem: dict, lines: list[str]) -> bool | None:
    """개선할 가치가 있는 도구가 없으면 None(아무 것도 안 함)."""
    cutoff = state.now_kst() - timedelta(days=14)
    cands = []
    for t in mem["tools"]:
        if t.get("status") != "live" or (t.get("quality") or 0) >= 8.5:
            continue
        last = t.get("improved_at") or t.get("created_at")
        if last and datetime.fromisoformat(last) > cutoff:
            continue
        cands.append(t)
    if not cands:
        lines.append("개선 대상 없음(모두 14일 이내 작업 또는 8.5점 이상). 쿼터 아끼고 종료")
        return None
    t = min(cands, key=lambda x: x.get("quality") or 0)
    src = site.load_source(t["slug"])
    if not src:
        lines.append(f"{t['slug']} 원본 없음, 건너뜀")
        return None
    lines.append(f"개선 대상: {t['slug']} (현재 {t.get('quality')}점)")
    existing = [f"{x['slug']} ({x['title']})" for x in mem["tools"] if x.get("status") == "live" and x["slug"] != t["slug"]]
    t["improved_at"] = state.now_kst().isoformat(timespec="seconds")
    try:
        impl, page, results = builder.build(llm, src["spec"], existing, prior=src["impl"], problems=t.get("problems"))
    except builder.BuildFailed as e:
        _quarantine(f"improve-{t['slug']}", {"slug": t["slug"], "reason": e.reason, "gates": _result_dicts(e.results)})
        lines.append(f"개선안 탈락, 기존 버전 유지: {e}")
        return False
    review = next((r for r in results if r.name.startswith("G4")), None)
    new_q = review.score if review else 0
    if new_q < (t.get("quality") or 0):
        lines.append(f"개선안 점수 {new_q} < 기존 {t.get('quality')}, 기존 유지")
        return True  # 실패는 아님
    site.publish(src["spec"], impl, page)
    t.update(title=impl["title"], quality=new_q, problems=review.details if review else [])
    lines.append(f"개선 반영: {t['slug']} {new_q}점")
    return True


def run_cycle() -> int:
    cfg = config.load()
    mem = state.load_memory()
    mem["cycles"] = mem.get("cycles", 0) + 1
    lines: list[str] = []
    title = "사이클"
    try:
        llm = Gemini()
        vol = g6_volume.check(state.new_tools_this_week(mem), cfg)
        if mem.get("mode") == "improve_only" or not vol.passed:
            title = "개선 사이클"
            if not vol.passed:
                lines.append(vol.summary())
            ok = cycle_improve(llm, mem, lines)
        else:
            title = "신규 제작 사이클"
            ok = cycle_new(llm, mem, lines)
        if ok is True:
            _succeed(mem, lines)
        elif ok is False:
            _fail(mem, lines)
    except QuotaExhausted as e:
        lines.append(f"쿼터 소진으로 중단(실패로 세지 않음): {e}")
    except (LLMError, builder.BuildFailed, requests.RequestException) as e:
        lines.append(f"오류: {e}")
        _fail(mem, lines)
    lines.append(f"모드 {mem.get('mode')}, 연속 실패 {mem.get('consecutive_failures', 0)}회")
    mem["last_run"] = state.now_kst().isoformat(timespec="seconds")
    site.rebuild_index(mem)
    state.save_memory(mem)
    state.append_journal(title, lines)
    print("\n".join(lines))
    return 0


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=config.ROOT, capture_output=True, text=True, check=False).stdout


def run_health() -> int:
    cfg = config.load()
    mem = state.load_memory()
    lines: list[str] = []
    changed = False
    for t in mem["tools"]:
        if t.get("status") != "live":
            continue
        rel = f"site/tools/{t['slug']}/index.html"
        src = site.load_source(t["slug"])
        f = config.ROOT / rel
        if not src or not f.exists():
            t["status"] = "removed"
            lines.append(f"{t['slug']}: 파일 없음 → 목록에서 제외")
            changed = True
            continue
        results = runner.run(f.read_text(encoding="utf-8"), src["spec"], src["impl"], cfg, with_review=False)
        if runner.passed(results):
            continue
        lines.append(f"{t['slug']}: 재검사 탈락 → " + "; ".join(r.summary() for r in results if not r.passed))
        # 직전 커밋 버전으로 되돌려 본다
        restored = False
        for commit in _git("log", "--format=%H", "-n", "6", "--", rel).split()[1:]:
            old = _git("show", f"{commit}:{rel}")
            if old and runner.passed(runner.run(old, src["spec"], src["impl"], cfg, with_review=False)):
                f.write_text(old, encoding="utf-8")
                lines.append(f"  롤백: {commit[:7]} 버전 복원")
                restored = True
                break
        if not restored:
            shutil.rmtree(f.parent, ignore_errors=True)
            t["status"] = "removed"
            lines.append("  통과하는 이전 버전 없음 → 비공개 처리")
        changed = True

    base = cfg["site"]["base_url"].rstrip("/")
    live = [t for t in mem["tools"] if t.get("status") == "live"]
    if live:
        try:
            down = [t["slug"] for t in live if requests.get(f"{base}{t['path']}", timeout=15).status_code != 200]
            if down:
                lines.append(f"실서버 응답 이상(배포 확인 필요): {', '.join(down)}")
        except requests.RequestException as e:
            lines.append(f"실서버 확인 불가: {type(e).__name__}")

    if changed:
        site.rebuild_index(mem)
        state.save_memory(mem)
    if lines:
        state.append_journal("헬스체크", lines)
    print("\n".join(lines) or f"헬스체크 정상: {len(live)}개")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "cycle"
    sys.exit(run_health() if cmd == "health" else run_cycle())
