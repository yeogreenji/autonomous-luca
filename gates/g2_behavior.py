"""G2 동작 테스트: 실제 브라우저에서 테스트 케이스를 입력하고 출력을 비교한다."""
from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from .base import GateResult


def norm(s: str) -> str:
    return re.sub(r"[\s,]", "", str(s)).lower()


def _launch(p):
    path = os.environ.get("CHROMIUM_PATH")
    kw = {"executable_path": path} if path else {}
    return p.chromium.launch(args=["--no-sandbox"], **kw)


def check(page_html: str, spec: dict, cfg: dict) -> GateResult:
    from playwright.sync_api import sync_playwright

    problems: list[str] = []
    cases = spec.get("test_cases", [])
    if len(cases) < cfg["gates"]["min_test_cases"]:
        return GateResult("G2 동작", False, [f"테스트 케이스 {len(cases)}개 < {cfg['gates']['min_test_cases']}"])

    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "index.html"
        f.write_text(page_html, encoding="utf-8")
        url = f.as_uri()
        with sync_playwright() as p:
            browser = _launch(p)
            ctx = browser.new_context(viewport={"width": 375, "height": 800})
            # 외부 요청은 전부 차단: 도구가 네트워크 없이 동작하는지 확인
            ctx.route(re.compile(r"^https?://"), lambda route: route.abort())
            page = ctx.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(f"pageerror: {str(e)[:120]}"))
            page.on(
                "console",
                lambda m: errors.append(f"console: {m.text[:120]}") if m.type == "error" and "net::" not in m.text else None,
            )
            page.goto(url)
            page.wait_for_timeout(200)
            width = page.evaluate("document.documentElement.scrollWidth")
            if width > 376:
                problems.append(f"모바일 가로 스크롤 {width}px")

            passed = 0
            types = {i["id"]: i.get("type", "text") for i in spec.get("inputs", [])}
            for case in cases:
                try:
                    page.goto(url)
                    for el_id, value in case.get("inputs", {}).items():
                        loc = page.locator(f"#{el_id}")
                        if types.get(el_id) == "select" or loc.evaluate("e => e.tagName") == "SELECT":
                            try:
                                loc.select_option(value=str(value), timeout=2000)
                            except Exception:  # noqa: BLE001
                                loc.select_option(label=str(value), timeout=2000)
                        else:
                            loc.fill(str(value), timeout=2000)
                    if spec.get("action_id"):
                        page.locator(f"#{spec['action_id']}").click(timeout=2000)
                    page.wait_for_timeout(150)
                    ok = True
                    for out_id, expected in case.get("expect", {}).items():
                        actual = page.locator(f"#{out_id}").inner_text(timeout=2000)
                        if norm(expected) not in norm(actual):
                            ok = False
                            problems.append(f"'{case.get('name','')}' {out_id}: 기대 '{expected}' / 실제 '{actual[:60]}'")
                    passed += ok
                except Exception as e:  # noqa: BLE001
                    problems.append(f"'{case.get('name','')}' 실행 오류: {type(e).__name__}")
            browser.close()
    if errors:
        problems.extend(sorted(set(errors))[:5])
    score = round(100 * passed / len(cases), 1)
    return GateResult("G2 동작", not problems, problems, score)
