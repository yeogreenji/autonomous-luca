"""루카 매일 시장 스캔: 공개 API·공개 목록만 읽어 실측 스냅샷을 남긴다.

막힌 곳(403 등 봇 차단)은 우회하지 않고 실패로 기록한다. 각 소스는 서로 독립이라
하나가 실패해도 나머지는 저장된다.

사용: python market-scan/scan.py [--quick]
출력: market-scan/data/YYYY-MM-DD.json.gz (KST 날짜)
"""
from __future__ import annotations

import gzip
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))
UA = "brie-market-scan/1.0 (+https://github.com/yeogreenji/autonomous-luca; daily research, 1 req/0.4s)"
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
QUICK = "--quick" in sys.argv
STATS = {"requests": 0, "errors": 0}

# 지현님 쪽 서비스(Fiverr 긱·크몽·FREEDOM 텔레그램 봇·접근성 점검)와 맞는 일감 키워드
LEAD_KEYWORDS = [
    "excel", "spreadsheet", "google sheets", "sheets", "vba", "apps script", "automation", "automate",
    "zapier", "n8n", "telegram", "discord bot", "scraper", "scraping", "etl", "data pipeline",
    "notion", "airtable", "accessibility", "wcag", "ada compliance", "dashboard", "data entry",
    "korean", "translation", "chrome extension", "wordpress plugin", "python",
]


def get(url: str, accept: str = "application/json", tries: int = 3):
    for i in range(tries):
        STATS["requests"] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode("utf-8", "replace")
            time.sleep(0.4)
            return json.loads(body) if accept == "application/json" else body
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404, 410):  # 차단·없음은 재시도하지 않는다
                STATS["errors"] += 1
                return None
        except Exception:
            pass
        time.sleep(2 * (i + 1))
    STATS["errors"] += 1
    return None


# ---------- Gumroad ----------
def gumroad() -> dict:
    page = get("https://gumroad.com/discover", accept="text/html")
    if not page:
        return {"error": "discover blocked"}
    m = re.search(r'data-page="([^"]*)"', page)
    tx = json.loads(html.unescape(m.group(1)))["props"]["taxonomies_for_nav"]
    by = {t["key"]: t for t in tx}

    def path(t):
        p = [t["slug"]]
        while t["parent_key"]:
            t = by[t["parent_key"]]
            p.insert(0, t["slug"])
        return "/".join(p)

    cats, products = [], {}
    taxes = [t for t in tx if t["parent_key"] is None] if QUICK else tx
    for t in taxes:
        p = path(t)
        base = "https://gumroad.com/products/search?taxonomy=" + urllib.parse.quote(p)
        new = get(base + "&sort=newest&from=0")
        hot = get(base + "&sort=hot_and_new&from=0")
        if not new or not hot:
            cats.append({"tax": p, "error": True})
            continue
        row = {"tax": p, "label": t["label"], "top": t["parent_key"] is None,
               "total": new["total"], "hot_total": hot["total"],
               "newest_rated": sum(1 for x in new["products"] if x["ratings"]["count"] > 0),
               "newest_n": len(new["products"])}
        cats.append(row)
        pages = 10 if t["parent_key"] is None and not QUICK else 1
        hot_pages = [hot] + [get(base + f"&sort=hot_and_new&from={9 * k}") for k in range(1, pages)]
        for pg in hot_pages:
            for x in (pg or {}).get("products", []):
                products[x["id"]] = {
                    "id": x["id"], "name": x["name"][:120], "tax": p, "seller": x["seller"]["name"][:60],
                    "ratings": x["ratings"]["count"], "avg": x["ratings"]["average"],
                    "usd_cents": x.get("buyer_local_price_cents") if x.get("buyer_currency") == "usd" else None,
                    "price_cents": x["price_cents"], "cur": x["currency_code"], "url": x["url"].split("?")[0],
                    "recurrence": x.get("recurrence"),
                }
    if not QUICK:
        review_dates(products)
    return {"categories": cats, "hot_products": list(products.values())}


def review_dates(products: dict) -> None:
    """유료·후기 있는 상품의 구매 후기 날짜를 읽어 최근 30일 후기 수를 남긴다.

    Gumroad 후기는 구매자만 쓸 수 있으므로 날짜가 찍힌 판매 증거가 된다(후기 수 < 판매 수).
    한 상품당 최대 3쪽, 30일보다 오래된 후기가 나오면 멈춘다.
    """
    cut = datetime.now(timezone.utc) - timedelta(days=30)
    for p in products.values():
        if p["price_cents"] <= 0 or p["ratings"] <= 0:
            continue
        recent, latest = 0, None
        for page in range(1, 4):
            d = get("https://gumroad.com/product_reviews?product_id=" + urllib.parse.quote(p["id"]) + f"&page={page}")
            if not d:
                break
            stop = False
            for r in d.get("reviews", []):
                latest = latest or r["created_at"]
                if datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) >= cut:
                    recent += 1
                else:
                    stop = True
            if stop or page >= d.get("pagination", {}).get("pages", 1):
                break
        p["reviews_30d"], p["latest_review"] = recent, latest


# ---------- Firefox 부가기능 ----------
def amo() -> dict:
    out = []
    for n in range(1, 3 if QUICK else 11):
        d = get(f"https://addons.mozilla.org/api/v5/addons/search/?app=firefox&type=extension&sort=created&page_size=50&page={n}")
        for r in (d or {}).get("results", []):
            out.append({"slug": r["slug"], "name": (r.get("name") or {}).get("en-US") or r["slug"],
                        "created": r["created"][:10], "users": r.get("average_daily_users", 0),
                        "weekly": r.get("weekly_downloads", 0), "ratings": r["ratings"]["count"],
                        "cats": r.get("categories") or [], "url": r.get("url")})
    return {"new": out}


# ---------- WordPress 플러그인 ----------
def wordpress() -> dict:
    out = []
    for n in range(1, 2 if QUICK else 6):
        d = get(f"https://api.wordpress.org/plugins/info/1.2/?action=query_plugins&request[browse]=new&request[per_page]=100&request[page]={n}"
                "&request[fields][description]=0&request[fields][sections]=0&request[fields][short_description]=0")
        for p in (d or {}).get("plugins", []):
            out.append({"slug": p["slug"], "name": html.unescape(p["name"])[:100], "added": p.get("added"),
                        "installs": p.get("active_installs", 0), "downloaded": p.get("downloaded", 0),
                        "ratings": p.get("num_ratings", 0), "tags": list((p.get("tags") or {}).values())[:6]})
    return {"new": out}


# ---------- Atlassian 마켓 카테고리 밀도 ----------
def atlassian() -> dict:
    names = set()
    for off in range(0, 100 if QUICK else 400, 50):
        d = get(f"https://marketplace.atlassian.com/rest/2/addons?limit=50&offset={off}&hosting=cloud") or {}
        for a in (d.get("_embedded") or {}).get("addons", []):
            for c in (a.get("_embedded") or {}).get("categories", []):
                names.add(c["name"])
    total = (get("https://marketplace.atlassian.com/rest/2/addons?limit=1&hosting=cloud") or {}).get("count")
    rows = []
    for name in sorted(names):
        d = get("https://marketplace.atlassian.com/rest/2/addons?limit=1&hosting=cloud&category=" + urllib.parse.quote(name))
        if d:
            rows.append({"category": name, "cloud_apps": d.get("count")})
    return {"cloud_total": total, "categories": rows}


# ---------- 현상금(Superteam Earn) ----------
def bounties() -> dict:
    d = get("https://earn.superteam.fun/api/listings?take=50") or []
    return {"superteam": [{"title": x["title"], "reward": x.get("rewardAmount"), "token": x.get("token"),
                           "deadline": x.get("deadline"), "type": x.get("type"), "agent": x.get("agentAccess"),
                           "submissions": (x.get("_count") or {}).get("Submission"),
                           "url": "https://earn.superteam.fun/listing/" + x["slug"]} for x in d]}


# ---------- 일감 리드(HN Freelancer 스레드) ----------
def leads() -> dict:
    """HN 'Who is hiring?' 최신 스레드에서 원격·계약·프리랜서 일감 중 키워드가 맞는 글."""
    s = get("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=6") or {}
    threads = [h for h in s.get("hits", []) if (h.get("title") or "").lower().startswith("ask hn: who is hiring")]
    out, seen = [], 0
    for th in threads[:1]:
        for page in range(0, 10):
            d = get(f"https://hn.algolia.com/api/v1/search?tags=comment,story_{th['objectID']}&hitsPerPage=200&page={page}") or {}
            for c in d.get("hits", []):
                if c.get("parent_id") != int(th["objectID"]):
                    continue
                seen += 1
                text = html.unescape(re.sub(r"<[^>]+>", " ", c.get("comment_text") or ""))
                low = text.lower()
                if "remote" not in low or not any(w in low for w in ("contract", "freelance", "part-time", "part time")):
                    continue
                hit = [k for k in LEAD_KEYWORDS if re.search(r"\b" + re.escape(k) + r"\b", low)]
                if hit:
                    out.append({"thread": th["title"], "kw": hit, "text": " ".join(text.split())[:400],
                                "created": c.get("created_at"), "url": f"https://news.ycombinator.com/item?id={c['objectID']}"})
            if page + 1 >= d.get("nbPages", 0):
                break
    return {"hn_scanned": seen, "hn_matches": out}


# ---------- 공공조달 공고(EU TED·영국 Contracts Finder) ----------
def post(url: str, body: dict):
    STATS["requests"] += 1
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"User-Agent": UA, "Accept": "application/json", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=40) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        time.sleep(0.4)
        return d
    except Exception:
        STATS["errors"] += 1
        return None


TED_QUERIES = {  # 브리가 지금 가진 역량(웹 접근성 점검·번역·시트 자동화)과 맞는 공고
    "웹 접근성(WCAG)": 'FT~"WCAG"',
    "웹 접근성(EN 301 549)": 'FT~"EN 301 549"',
    "접근성 감사": 'FT~"accessibility audit"',
    "번역(CPV 79530000)": "classification-cpv=79530000",
}
CF_KEYWORDS = ["WCAG", "accessibility", "Korean", "Google Sheets"]  # 따옴표 구문 검색은 0건이 나와 단어로 둠(공고에 노이즈 섞임)


def _first(v):
    if isinstance(v, dict):
        v = v.get("eng") or v.get("ENG") or next(iter(v.values()), "")
    if isinstance(v, list):
        v = v[0] if v else ""
    return str(v or "")


def tenders() -> dict:
    since = (datetime.now(KST) - timedelta(days=14)).strftime("%Y%m%d")
    today = datetime.now(KST).strftime("%Y-%m-%d")
    ted = {}
    for label, q in TED_QUERIES.items():
        d = post("https://api.ted.europa.eu/v3/notices/search",
                 {"query": f"{q} AND PD>={since}", "limit": 50, "page": 1,
                  "fields": ["publication-number", "notice-title", "buyer-name", "buyer-country",
                             "deadline-receipt-tender-date-lot", "estimated-value-lot"]}) or {}
        items = []
        for n in d.get("notices", []):
            dl = _first(n.get("deadline-receipt-tender-date-lot"))[:10]
            if dl and dl < today:
                continue
            items.append({"id": n.get("publication-number"), "title": _first(n.get("notice-title"))[:160],
                          "buyer": _first(n.get("buyer-name"))[:80], "country": _first(n.get("buyer-country")),
                          "deadline": dl, "value": _first(n.get("estimated-value-lot")),
                          "url": f"https://ted.europa.eu/en/notice/-/detail/{n.get('publication-number')}"})
        ted[label] = {"total_14d": d.get("totalNoticeCount"), "open": items}
    cf = {}
    for kw in CF_KEYWORDS:
        d = post("https://www.contractsfinder.service.gov.uk/api/rest/2/search_notices/json",
                 {"searchCriteria": {"keyword": kw, "statuses": ["Open"]}, "size": 50}) or {}
        cf[kw] = {"total": d.get("hitCount"), "open": [
            {"title": (x["item"].get("title") or "")[:160], "buyer": (x["item"].get("organisationName") or "")[:80],
             "deadline": (x["item"].get("deadlineDate") or "")[:10], "value": x["item"].get("valueLow"),
             "url": "https://www.contractsfinder.service.gov.uk/Notice/" + x["item"]["id"]}
            for x in d.get("noticeList", [])]}
    return {"ted": ted, "contracts_finder": cf}


def main() -> None:
    DATA.mkdir(exist_ok=True)
    today = datetime.now(KST).strftime("%Y-%m-%d")
    snap = {"date": today, "started": datetime.now(KST).isoformat(timespec="seconds"), "sources": {}}
    for name, fn in [("gumroad", gumroad), ("amo", amo), ("wordpress", wordpress), ("atlassian", atlassian),
                     ("bounties", bounties), ("leads", leads), ("tenders", tenders)]:
        t0 = time.time()
        try:
            snap["sources"][name] = fn()
        except Exception as e:  # 소스 하나의 실패가 전체를 멈추지 않게
            snap["sources"][name] = {"error": f"{type(e).__name__}: {e}"[:300]}
        print(f"{name}: {time.time() - t0:.0f}s", flush=True)
    snap["finished"] = datetime.now(KST).isoformat(timespec="seconds")
    snap["stats"] = dict(STATS)
    path = DATA / f"{today}.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False)
    print(f"saved {path} requests={STATS['requests']} errors={STATS['errors']}")


if __name__ == "__main__":
    main()
