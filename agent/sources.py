"""무료 수요 신호 수집. 어느 하나가 막혀도 사이클은 계속된다."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import requests

UA = {"User-Agent": "autonomous-luca/1.0 (static tool site research bot)"}


def _get(url: str, **kw):
    r = requests.get(url, headers=UA, timeout=20, **kw)
    r.raise_for_status()
    return r


def google_trends_kr(limit: int = 15) -> list[str]:
    """구글 트렌드 한국 일간 인기 검색어 RSS(공개 피드)."""
    root = ET.fromstring(_get("https://trends.google.com/trending/rss?geo=KR").content)
    return [i.findtext("title") for i in root.iter("item")][:limit]


def wikipedia_ko_top(limit: int = 25) -> list[str]:
    """위키미디어 공식 조회수 API, 한국어 위키 어제 상위 문서."""
    d = datetime.now(timezone.utc) - timedelta(days=2)
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/ko.wikipedia/all-access/"
        f"{d:%Y/%m/%d}"
    )
    arts = _get(url).json()["items"][0]["articles"]
    skip = ("특수:", "위키백과:", "대문", "파일:", "분류:")
    return [a["article"].replace("_", " ") for a in arts if not a["article"].startswith(skip)][:limit]


def hackernews_top(limit: int = 15) -> list[str]:
    """HN Algolia 공개 API, 프론트페이지 제목(도구 아이디어 참고)."""
    hits = _get("https://hn.algolia.com/api/v1/search", params={"tags": "front_page"}).json()["hits"]
    return [h["title"] for h in hits][:limit]


def collect() -> tuple[dict[str, list[str]], list[str]]:
    signals: dict[str, list[str]] = {}
    errors: list[str] = []
    for name, fn in (
        ("google_trends_kr", google_trends_kr),
        ("wikipedia_ko_top", wikipedia_ko_top),
        ("hackernews_top", hackernews_top),
    ):
        try:
            signals[name] = fn()
        except Exception as e:  # noqa: BLE001 - 수집 실패는 기록만 하고 넘어간다
            errors.append(f"{name}: {type(e).__name__}")
    return signals, errors
