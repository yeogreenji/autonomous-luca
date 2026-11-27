"""모의 LLM으로 신규 제작 → 수정 재시도 → 공개 → 중복 방지 → 헬스체크·롤백까지 확인."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _copy(tmp: Path) -> Path:
    dst = tmp / "repo"
    shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    for p in (dst / "site" / "tools").glob("*"):
        if p.is_dir():
            shutil.rmtree(p)
    (dst / "state" / "memory.json").write_text(json.dumps({"version": 1, "mode": "normal", "consecutive_failures": 0, "tools": [], "rejected_ideas": [], "cycles": 0}), encoding="utf-8")
    shutil.rmtree(dst / "state" / "tools", ignore_errors=True)
    (dst / "state" / "quota.json").unlink(missing_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=dst, check=True)
    return dst


def _run(root: Path, cmd: str) -> str:
    env = {**os.environ, "LUCA_ROOT": str(root), "PYTHONPATH": f"{root}:{root / 'tests'}"}
    r = subprocess.run([sys.executable, str(root / "tests" / "fake_run.py"), cmd], cwd=root, env=env, capture_output=True, text=True, timeout=240)
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout


def _git(root, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=root, check=True, capture_output=True)


def test_full_cycle(tmp_path):
    root = _copy(tmp_path)
    out = _run(root, "cycle")
    assert "공개: /tools/discount-price-calculator/" in out, out
    assert "불일치 1개 제외" in out, out
    page = root / "site" / "tools" / "discount-price-calculator" / "index.html"
    assert page.exists()
    mem = json.loads((root / "state" / "memory.json").read_text(encoding="utf-8"))
    assert mem["tools"][0]["status"] == "live" and mem["tools"][0]["quality"] == 8.0
    assert mem["consecutive_failures"] == 0
    assert "discount-price-calculator" in (root / "site" / "sitemap.xml").read_text(encoding="utf-8")
    assert "할인가 계산기" in (root / "site" / "index.html").read_text(encoding="utf-8")
    assert "신규 제작 사이클" in (root / "state" / "journal.md").read_text(encoding="utf-8")

    # 같은 아이디어만 나오면 중복으로 걸러지고 실패 1회로 기록
    out2 = _run(root, "cycle")
    assert "유효한 후보 없음" in out2, out2
    mem = json.loads((root / "state" / "memory.json").read_text(encoding="utf-8"))
    assert mem["consecutive_failures"] == 1 and len(mem["tools"]) == 1

    # 헬스체크: 정상 버전 커밋 → 페이지를 깨뜨려 커밋 → 헬스체크가 이전 버전으로 롤백
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "good")
    good = page.read_text(encoding="utf-8")
    page.write_text(good.replace("Math.round", "Math.floor"), encoding="utf-8")
    _git(root, "commit", "-qam", "broken")
    out3 = _run(root, "health")
    assert "롤백" in out3, out3
    assert page.read_text(encoding="utf-8") == good
