"""G5 정책: 금지 주제, 개인정보 수집, 필수 고지, 광고 슬롯 규격."""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from .base import GateResult

PII_WORDS = ["주민등록번호", "주민번호", "전화번호를 입력", "이메일을 입력", "비밀번호", "계좌번호", "카드번호"]


def check(page_html: str, impl: dict, cfg: dict) -> GateResult:
    problems: list[str] = []
    soup = BeautifulSoup(page_html, "lxml")
    content = " ".join(
        [impl.get("title", ""), impl.get("description", ""), BeautifulSoup(impl.get("tool_html", "") + impl.get("explainer_html", ""), "lxml").get_text(" ")]
        + [f.get("q", "") + " " + f.get("a", "") for f in impl.get("faq") or []]
    )
    for w in cfg["topics"]["banned_keywords"]:
        if w in content:
            problems.append(f"금지 주제어: {w}")
    for w in PII_WORDS:
        if w in content:
            problems.append(f"개인정보 관련 문구: {w}")
    tool = soup.find(id="tool")
    if tool and tool.find("input", attrs={"type": re.compile("^(email|tel|password)$", re.I)}):
        problems.append("개인정보 입력 필드")
    notice = soup.find(class_="notice")
    if not notice or "AI가 작성" not in notice.get_text():
        problems.append("AI 생성 고지 없음")
    if not soup.find("a", href=lambda h: bool(h) and h.endswith("privacy.html")):
        problems.append("개인정보처리방침 링크 없음")
    slots = {d.get("data-slot") for d in soup.find_all(class_="ad-slot")}
    if not {"mid", "bottom"} <= slots:
        problems.append("광고 슬롯 규격 불일치")
    if "참고용" not in content and "참고" not in content:
        problems.append("참고용 안내 없음")
    return GateResult("G5 정책", not problems, problems)
