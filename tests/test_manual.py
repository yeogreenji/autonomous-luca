"""Claude 예약 작업 경로: check/submit이 게이트를 지키는지."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import fixtures
from test_cycle import _copy


def _run(root, *args):
    env = {**os.environ, "LUCA_ROOT": str(root), "PYTHONPATH": str(root)}
    return subprocess.run([sys.executable, "-m", "agent.manual", *args], cwd=root, env=env, capture_output=True, text=True, timeout=240)


def _work(tmp, review=None, **impl):
    w = {"kind": "new", "idea": {"slug": "discount-price-calculator", "title": "할인가 계산기", "target_query": "할인가 계산기", "why": "t"},
         "spec": fixtures.spec(), "impl": fixtures.impl(**impl),
         "review": review if review is not None else {"usefulness": 8, "accuracy": 9, "originality": 7, "clarity": 8, "duplicate": False, "problems": []}}
    p = tmp / "work.json"
    p.write_text(json.dumps(w, ensure_ascii=False), encoding="utf-8")
    return p


def test_submit_publishes_good_work(tmp_path):
    root = _copy(tmp_path)
    r = _run(root, "submit", str(_work(tmp_path)))
    assert "PUBLISHED" in r.stdout, r.stdout + r.stderr
    assert (root / "site/tools/discount-price-calculator/index.html").exists()
    # 같은 slug 재제출은 중복으로 탈락
    r2 = _run(root, "check", str(_work(tmp_path)))
    assert "FAIL" in r2.stdout


def test_low_review_is_quarantined(tmp_path):
    root = _copy(tmp_path)
    bad = {"usefulness": 5, "accuracy": 9, "originality": 4, "clarity": 6, "duplicate": False, "problems": ["얇음"]}
    r = _run(root, "submit", str(_work(tmp_path, review=bad)))
    assert "QUARANTINED" in r.stdout, r.stdout + r.stderr
    assert not (root / "site/tools/discount-price-calculator").exists()


def test_missing_review_fails(tmp_path):
    root = _copy(tmp_path)
    r = _run(root, "check", str(_work(tmp_path, review={})))
    assert "FAIL" in r.stdout


def test_broken_math_fails(tmp_path):
    root = _copy(tmp_path)
    r = _run(root, "check", str(_work(tmp_path, tool_js=fixtures.IMPL["tool_js"].replace("Math.round", "Math.floor"))))
    assert "FAIL" in r.stdout and "큰 수" in r.stdout
