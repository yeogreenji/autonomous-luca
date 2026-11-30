"""페이지 렌더링, 목록·sitemap 갱신. 광고 슬롯과 고지 문구는 템플릿이 고정으로 넣는다."""
from __future__ import annotations

import html
import json
import re

from . import config
from .state import now_kst

SOURCES = config.STATE / "tools"


def _ads(cfg: dict) -> tuple[str, str]:
    ads = cfg["ads"]
    if ads.get("adfit_unit"):
        unit = html.escape(ads["adfit_unit"], quote=True)
        tag = (
            f'<ins class="kakao_ad_area" style="display:none;" data-ad-unit="{unit}" '
            'data-ad-width="320" data-ad-height="100"></ins>'
            '<script async src="https://t1.daumcdn.net/kas/static/ba.min.js"></script>'
        )
        return tag, tag
    if ads.get("adsense_client") and ads.get("adsense_slot"):
        client = html.escape(ads["adsense_client"], quote=True)
        slot = html.escape(ads["adsense_slot"], quote=True)
        tag = (
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={client}" '
            'crossorigin="anonymous"></script>'
            f'<ins class="adsbygoogle" style="display:block" data-ad-client="{client}" data-ad-slot="{slot}" '
            'data-ad-format="auto" data-full-width-responsive="true"></ins>'
            "<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script>"
        )
        return "", tag
    if ads.get("adsense_client"):
        # 광고 단위가 없을 때는 자동 광고 스크립트만 넣는다(승인 전에도 무해).
        client = html.escape(ads["adsense_client"], quote=True)
        return "", (
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={client}" '
            'crossorigin="anonymous"></script>'
        )
    return "", ""


def _analytics(cfg: dict) -> str:
    token = cfg["ads"].get("cf_analytics_token")
    if not token:
        return ""
    t = html.escape(json.dumps({"token": token}), quote=True)
    return f"<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon=\"{t}\"></script>"


def _related(tools: list[dict]) -> str:
    if not tools:
        return ""
    items = "".join(
        f'<li><a href="../{html.escape(t["slug"], quote=True)}/">{html.escape(t["title"])}</a></li>' for t in tools[:6]
    )
    return f'<section class="related"><h2>다른 생활 도구</h2><ul>{items}</ul></section>'


def rerender_all(mem: dict) -> int:
    """공개된 모든 도구 페이지를 다시 렌더링해 서로 링크한다(내부 링크, 광고 설정 반영)."""
    live = [t for t in mem["tools"] if t.get("status") == "live"]
    n = 0
    for t in live:
        src = load_source(t["slug"])
        out = config.TOOLS / t["slug"] / "index.html"
        if not src or not out.exists():
            continue
        others = [o for o in live if o["slug"] != t["slug"]]
        out.write_text(render(src["spec"], src["impl"], related=others), encoding="utf-8")
        n += 1
    return n


def _fill(template: str, values: dict[str, str]) -> str:
    # 한 번에 치환해서, 모델이 쓴 내용 안의 {{...}}가 다시 치환되지 않게 한다.
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), ""), template)


def render(spec: dict, impl: dict, robots: str = "index,follow", related: list[dict] | None = None) -> str:
    cfg = config.load()
    base = cfg["site"]["base_url"].rstrip("/")
    canonical = f"{base}/tools/{spec['slug']}/"
    faq = impl.get("faq") or []
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": impl["title"],
            "description": impl["description"],
            "url": canonical,
            "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Any",
            "inLanguage": "ko",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
        }
    ]
    if faq:
        jsonld.append(
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                    for f in faq
                ],
            }
        )
    ad_mid, ad_bottom = _ads(cfg)
    esc = lambda s: html.escape(str(s), quote=True)  # noqa: E731
    values = {
        "title": esc(impl["title"]),
        "description": esc(impl["description"]),
        "h1": esc(impl.get("h1") or impl["title"]),
        "site_name": esc(cfg["site"]["name"]),
        "canonical": esc(canonical),
        "robots": robots,
        "jsonld": json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/"),
        "tool_css": impl.get("tool_css", ""),
        "tool_html": impl["tool_html"],
        "explainer_html": impl.get("explainer_html", ""),
        "faq_html": "\n".join(f"<dt>{esc(f['q'])}</dt><dd>{esc(f['a'])}</dd>" for f in faq),
        "tool_js": impl.get("tool_js", ""),
        "ad_mid": ad_mid,
        "ad_bottom": ad_bottom,
        "analytics": _analytics(cfg),
        "updated": now_kst().strftime("%Y-%m-%d"),
        "related_html": _related(related or []),
    }
    template = (config.TEMPLATES / "base.html").read_text(encoding="utf-8")
    return _fill(template, values)


def save_source(spec: dict, impl: dict) -> None:
    SOURCES.mkdir(parents=True, exist_ok=True)
    (SOURCES / f"{spec['slug']}.json").write_text(
        json.dumps({"spec": spec, "impl": impl}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def load_source(slug: str) -> dict | None:
    p = SOURCES / f"{slug}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def publish(spec: dict, impl: dict, page_html: str) -> str:
    out = config.TOOLS / spec["slug"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page_html, encoding="utf-8")
    save_source(spec, impl)
    return f"/tools/{spec['slug']}/"


def rebuild_index(mem: dict) -> None:
    rerender_all(mem)
    cfg = config.load()
    base = cfg["site"]["base_url"].rstrip("/")
    live = [t for t in mem["tools"] if t.get("status") == "live"]
    live.sort(key=lambda t: t.get("created_at", ""), reverse=True)
    items = "\n".join(
        f'<li><a href="tools/{html.escape(t["slug"])}/">{html.escape(t["title"])}</a>'
        f'<p>{html.escape(t.get("summary", ""))}</p></li>'
        for t in live
    ) or "<li>첫 도구를 준비하고 있습니다.</li>"
    name = html.escape(cfg["site"]["name"])
    page = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} | 생활에 바로 쓰는 무료 계산기와 변환기</title>
<meta name="description" content="설치 없이 브라우저에서 바로 쓰는 무료 생활 계산기, 변환기, 체크리스트 모음입니다. 입력값은 저장·전송되지 않습니다.">
<link rel="canonical" href="{base}/">
<style>
:root{{--bg:#fbfaf7;--ink:#1c1b19;--muted:#5f5b53;--line:#dcd8cf;--accent:#1f5fbf}}
@media (prefers-color-scheme:dark){{:root{{--bg:#15161a;--ink:#ecebe7;--muted:#a7a39a;--line:#34363d;--accent:#7fa8ff}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all}}
.wrap{{max-width:720px;margin:0 auto;padding:16px}} ul{{list-style:none;padding:0}} li{{border-bottom:1px solid var(--line);padding:12px 0}}
a{{color:var(--accent);font-weight:600}} li p{{margin:4px 0 0;color:var(--muted)}} footer{{font-size:.85rem;color:var(--muted);padding:24px 0}} footer a{{color:var(--muted);font-weight:400}}
</style></head><body><div class="wrap">
<h1>{name}</h1>
<p>설치 없이 브라우저에서 바로 쓰는 무료 생활 도구 모음입니다.</p>
<ul>
{items}
</ul>
<footer><a href="about.html">소개</a> · <a href="privacy.html">개인정보처리방침</a></footer>
</div></body></html>
"""
    (config.SITE / "index.html").write_text(page, encoding="utf-8")
    urls = [f"{base}/"] + [f"{base}/tools/{t['slug']}/" for t in live]
    sm = "\n".join(f"  <url><loc>{html.escape(u)}</loc></url>" for u in urls)
    (config.SITE / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}\n</urlset>\n',
        encoding="utf-8",
    )
    (config.SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
