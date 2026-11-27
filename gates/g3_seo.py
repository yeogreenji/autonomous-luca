"""G3 검색·접근성 품질: 메타, 구조, 라벨, 본문 분량을 100점 만점으로 채점."""
from __future__ import annotations

from bs4 import BeautifulSoup

from .base import GateResult


def check(page_html: str, impl: dict, cfg: dict) -> GateResult:
    soup = BeautifulSoup(page_html, "lxml")
    checks: list[tuple[str, int, bool]] = []
    add = lambda label, w, ok: checks.append((label, w, bool(ok)))  # noqa: E731

    t = impl.get("title", "")
    d = impl.get("description", "")
    add("제목 5~30자", 10, 5 <= len(t) <= 30)
    add("설명문 60~160자", 10, 60 <= len(d) <= 160)
    add("h1 정확히 1개", 10, len(soup.find_all("h1")) == 1)
    add("lang=ko", 5, (soup.html or {}).get("lang") == "ko")
    add("viewport", 5, soup.find("meta", attrs={"name": "viewport"}) is not None)
    add("canonical", 5, soup.find("link", rel="canonical") is not None)

    tool = soup.find(id="tool")
    fields = tool.find_all(["input", "select", "textarea"]) if tool else []
    labelled = 0
    for f in fields:
        fid = f.get("id")
        if f.get("aria-label") or (fid and soup.find("label", attrs={"for": fid})) or f.find_parent("label"):
            labelled += 1
    add("모든 입력에 라벨", 15, fields and labelled == len(fields))
    buttons = tool.find_all("button") if tool else []
    add("버튼에 텍스트", 5, buttons and all(b.get_text(strip=True) or b.get("aria-label") for b in buttons))
    imgs = soup.find_all("img")
    add("이미지 alt", 5, all(i.get("alt") for i in imgs))

    ex = BeautifulSoup(impl.get("explainer_html", ""), "lxml")
    text_len = len(ex.get_text(" ", strip=True))
    add("설명 400자 이상", 15, text_len >= 400)
    add("설명 h2 2개 이상", 5, len(ex.find_all("h2")) >= 2)
    add("FAQ 3개 이상", 10, len(impl.get("faq") or []) >= 3)

    score = sum(w for _, w, ok in checks if ok)
    failed = [label for label, _, ok in checks if not ok]
    return GateResult("G3 검색·접근성", score >= cfg["gates"]["min_seo_score"], failed, score)
