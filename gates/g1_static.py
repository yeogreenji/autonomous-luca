"""G1 정적 검사: 구조, 보안, 명세 id 존재."""
from __future__ import annotations

import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from .base import GateResult

BANNED_JS = [
    (r"\bfetch\s*\(", "fetch"),
    (r"XMLHttpRequest", "XMLHttpRequest"),
    (r"WebSocket", "WebSocket"),
    (r"EventSource", "EventSource"),
    (r"\beval\s*\(", "eval"),
    (r"\bnew\s+Function\b|\bFunction\s*\(", "Function 생성자"),
    (r"document\.cookie", "cookie"),
    (r"\bimport\s*\(|^\s*import\s", "import"),
    (r"sendBeacon", "sendBeacon"),
    (r"window\.open\s*\(", "window.open"),
    (r"\blocation\s*(\.href)?\s*=", "페이지 이동"),
    (r"\.src\s*=", "외부 리소스 로드"),
    (r"</script", "</script 문자열"),
    (r"<!--", "HTML 주석 문자열"),
    (r"setTimeout\s*\(\s*['\"]|setInterval\s*\(\s*['\"]", "문자열 타이머"),
]
BANNED_TAGS = ["script", "style", "iframe", "object", "embed", "html", "head", "body", "link", "meta", "base"]


def check(page_html: str, spec: dict, impl: dict, cfg: dict) -> GateResult:
    problems: list[str] = []
    g = cfg["gates"]
    size_kb = len(page_html.encode("utf-8")) / 1024
    if size_kb > g["max_page_kb"]:
        problems.append(f"페이지 {size_kb:.0f}KB > {g['max_page_kb']}KB")

    js = impl.get("tool_js", "")
    for pat, label in BANNED_JS:
        if re.search(pat, js, re.M):
            problems.append(f"JS 금지 패턴: {label}")

    frag = BeautifulSoup(impl.get("tool_html", "") + impl.get("explainer_html", ""), "lxml")
    for tag in BANNED_TAGS:
        # lxml이 html/head/body를 자동으로 만들기 때문에 원문 문자열로 확인
        if re.search(rf"<\s*{tag}\b", impl.get("tool_html", "") + impl.get("explainer_html", ""), re.I):
            problems.append(f"본문 금지 태그: <{tag}>")
    for f in frag.find_all("form"):
        if f.get("action"):
            problems.append("form action 사용")
    for a in frag.find_all("a", href=True):
        if urlparse(a["href"]).scheme in ("http", "https", "javascript", "data"):
            problems.append(f"외부 링크 금지: {a['href'][:60]}")
    if re.search(r"\son\w+\s*=", impl.get("explainer_html", ""), re.I):
        problems.append("설명문에 이벤트 속성")

    soup = BeautifulSoup(page_html, "lxml")
    allowed = set(g["allowed_script_hosts"])
    for s in soup.find_all("script", src=True):
        host = urlparse(s["src"] if "//" in s["src"] else "https:" + s["src"]).hostname or ""
        if host not in allowed:
            problems.append(f"허용 안 된 스크립트: {host}")
    if re.search(r"@import|url\s*\(\s*['\"]?https?:", impl.get("tool_css", ""), re.I):
        problems.append("CSS 외부 리소스")
    if re.search(r"</style", impl.get("tool_css", ""), re.I):
        problems.append("CSS에 </style")

    ids = {el.get("id") for el in soup.find_all(id=True)}
    need = [i["id"] for i in spec.get("inputs", [])] + [o["id"] for o in spec.get("outputs", [])]
    if spec.get("action_id"):
        need.append(spec["action_id"])
    missing = [i for i in need if i not in ids]
    if missing:
        problems.append(f"명세 id 누락: {', '.join(missing)}")
    dup = [i for i in ids if i and len(soup.find_all(id=i)) > 1]
    if dup:
        problems.append(f"id 중복: {', '.join(dup)}")

    return GateResult("G1 정적", not problems, problems)
