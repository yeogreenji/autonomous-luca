"""오늘 스냅샷과 직전 스냅샷을 비교해 브리용 일일 리포트(마크다운)를 만든다.

사용: python market-scan/report.py <출력 폴더>
- <출력 폴더>/YYYY-MM-DD.md 와 latest.md 를 쓴다.
- 점수 규칙은 리포트 맨 아래에 그대로 적는다(검산 가능하게).
"""
from __future__ import annotations

import gzip
import json
import math
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
SKIP_FLAGS = {"AI금지", "참가비", "상금없음", "자격제한"}


def days_left(x: dict) -> int | None:
    """D-n, 'n days left', 'about n months left' 등에서 남은 일수 추정. 모르면 None."""
    t = str(x.get("dday") or "")
    m = re.search(r"D-(\d+)", t) or re.search(r"(\d+) days? left", t)
    if m:
        return int(m.group(1))
    if "hours left" in t or "D-day" in t.lower():
        return 0
    if "month" in t:
        m = re.search(r"(\d+) months?", t)
        return 30 * int(m.group(1)) if m else 30
    return None


def load(p: Path) -> dict:
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def usd(p: dict) -> float | None:
    if p.get("usd_cents") is not None:
        return p["usd_cents"] / 100
    if p.get("cur") == "usd":
        return p["price_cents"] / 100
    return None


def fmt_usd(p: dict) -> str:
    x = usd(p)
    if x is None:
        return f"{p['price_cents'] / 100:g} {p['cur'].upper()}"
    return f"${x:,.2f}"


def md_link(title: str, url: str) -> str:
    t = title.replace("|", "/").replace("[", "(").replace("]", ")").strip()
    return f"[{t}]({url})" if url else t


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "market-scan" / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    snaps = sorted((ROOT / "data").glob("*.json.gz"))
    if not snaps:
        sys.exit("스냅샷 없음")
    cur = load(snaps[-1])
    prev = load(snaps[-2]) if len(snaps) > 1 else None
    S = cur["sources"]
    P = prev["sources"] if prev else {}
    L: list[str] = []
    w = L.append

    g = S.get("gumroad", {})
    cats = [c for c in g.get("categories", []) if not c.get("error")]
    hot = g.get("hot_products", [])
    amo = S.get("amo", {}).get("new", [])
    wp = S.get("wordpress", {}).get("new", [])
    at = S.get("atlassian", {})
    leads = S.get("leads", {})
    bnt = S.get("bounties", {}).get("superteam", [])
    radar = json.loads((REPO / "contest-radar/data/latest.json").read_text(encoding="utf-8")) \
        if (REPO / "contest-radar/data/latest.json").exists() else {"items": [], "stats": {}}

    listings_seen = sum(c["total"] for c in cats if c.get("top"))
    scanned = len(hot) + sum(c.get("newest_n", 0) for c in cats) + len(amo) + len(wp) + len(bnt) \
        + leads.get("hn_scanned", 0) + len(radar.get("items", []))
    w(f"# 루카 일일 시장·기회 리포트 {cur['date']}")
    w("")
    w(f"- 수집 {cur['started']} ~ {cur['finished']}, 요청 {cur['stats']['requests']:,}회, 실패 {cur['stats']['errors']:,}회")
    w(f"- 직접 읽은 항목 {scanned:,}개 · Gumroad 카테고리 {len(cats):,}개(전체 상품 {listings_seen:,}개의 밀도 측정)"
      f" · Firefox 신규 {len(amo):,} · WordPress 신규 {len(wp):,} · Atlassian 카테고리 {len(at.get('categories', [])):,}"
      f" · HN 구인글 {leads.get('hn_scanned', 0):,} · 공모전 {len(radar.get('items', [])):,}")
    w(f"- 비교 기준: {prev['date'] if prev else '없음(첫 수집이라 변화량은 내일부터)'}")
    errs = [k for k, v in S.items() if isinstance(v, dict) and v.get("error")]
    if errs:
        w(f"- 실패한 소스: {', '.join(errs)}")
    w("")

    # 1. Gumroad 카테고리 기회
    pc = {c["tax"]: c for c in P.get("gumroad", {}).get("categories", []) if not c.get("error")}
    rows = []
    for c in cats:
        if c["top"] or c["total"] < 300:
            continue
        ratio = c["hot_total"] / c["total"]
        score = ratio * 1000 / math.log10(c["total"])
        d_hot = c["hot_total"] - pc[c["tax"]]["hot_total"] if c["tax"] in pc else None
        d_tot = c["total"] - pc[c["tax"]]["total"] if c["tax"] in pc else None
        rows.append((score, c, ratio, d_hot, d_tot))
    rows.sort(key=lambda r: -r[0])
    w("## 1. Gumroad: 신규 상품이 잘 팔리는 카테고리 (상위 20)")
    w("")
    w("| 순위 | 카테고리 | 전체 상품 | 최근 인기 신상품 | 비율 | 점수 | 하루 변화(인기/전체) |")
    w("|---|---|---:|---:|---:|---:|---|")
    for i, (sc, c, ratio, dh, dt) in enumerate(rows[:20], 1):
        ch = f"{dh:+,} / {dt:+,}" if dh is not None else "-"
        w(f"| {i} | {c['tax']} | {c['total']:,} | {c['hot_total']:,} | {ratio:.1%} | {sc:.1f} | {ch} |")
    w("")

    # 2. 판매 속도: 직전 대비 리뷰(구매 후기) 증가
    prev_hot = {p["id"]: p for p in P.get("gumroad", {}).get("hot_products", [])}
    paid = [p for p in hot if p["price_cents"] > 0]  # 무료 상품 후기는 판매 신호가 아니라 제외
    vel = sorted(((p["ratings"] - prev_hot[p["id"]]["ratings"], p) for p in paid if p["id"] in prev_hot),
                 key=lambda r: -r[0])
    w("## 2. Gumroad: 하루 새 후기가 가장 많이 붙은 유료 상품 (판매 속도 대용치)")
    w("")
    if vel and vel[0][0] > 0:
        w("| 상품 | 카테고리 | 가격 | 후기 증가 | 누적 후기 |")
        w("|---|---|---:|---:|---:|")
        for d, p in vel[:20]:
            if d <= 0:
                break
            w(f"| {md_link(p['name'], p['url'])} | {p['tax']} | {fmt_usd(p)} | +{d} | {p['ratings']:,} |")
    else:
        w("직전 스냅샷이 없거나 변화가 없어 내일부터 계산됩니다. 오늘은 인기 신상품 중 유료 상품의 후기 수 상위를 기록합니다.")
        w("")
        w("| 상품 | 카테고리 | 가격 | 후기 |")
        w("|---|---|---:|---:|")
        for p in sorted(paid, key=lambda x: -x["ratings"])[:15]:
            w(f"| {md_link(p['name'], p['url'])} | {p['tax']} | {fmt_usd(p)} | {p['ratings']:,} |")
    w("")

    # 2-1. 날짜 확인된 최근 30일 구매 후기(scan.py review_dates)
    dated = [p for p in paid if p.get("reviews_30d")]
    if any("reviews_30d" in p for p in paid):
        checked = sum(1 for p in paid if "reviews_30d" in p)
        w(f"## 2-1. Gumroad: 최근 30일 구매 후기 날짜가 확인된 유료 상품 (후기 날짜 {checked:,}개 확인, 30일 후기 있는 상품 {len(dated):,}개)")
        w("")
        agg: dict[str, list] = {}
        for p in dated:
            k = "/".join(p["tax"].split("/")[:2])
            a = agg.setdefault(k, [0, 0])
            a[0] += 1
            a[1] += p["reviews_30d"]
        w("| 카테고리(2단계) | 30일 후기 있는 상품 | 30일 후기 합 |")
        w("|---|---:|---:|")
        for k, a in sorted(agg.items(), key=lambda x: -x[1][1])[:15]:
            w(f"| {k} | {a[0]} | {a[1]} |")
        w("")
        w("| 상품 | 카테고리 | 가격 | 30일 후기 | 누적 후기 | 마지막 후기 |")
        w("|---|---|---:|---:|---:|---|")
        for p in sorted(dated, key=lambda x: -x["reviews_30d"])[:25]:
            w(f"| {md_link(p['name'], p['url'])} | {p['tax']} | {fmt_usd(p)} | {p['reviews_30d']} | {p['ratings']:,} | {(p.get('latest_review') or '')[:10]} |")
        w("")
        w("한 상품당 후기 최대 3쪽까지만 읽으므로 30일 후기가 아주 많은 상품은 실제보다 작게 잡힐 수 있다.")
        w("")

    # 3. 최상위 카테고리별 인기 신상품 가격대
    w("## 3. Gumroad 최상위 카테고리별 인기 신상품 가격대")
    w("")
    w("| 카테고리 | 전체 상품 | 인기 신상품 | 표본 | 중간 가격(USD) | 유료 비율 |")
    w("|---|---:|---:|---:|---:|---:|")
    for c in sorted([c for c in cats if c["top"]], key=lambda c: -c["hot_total"] / max(c["total"], 1)):
        ps = [p for p in hot if p["tax"] == c["tax"] or p["tax"].startswith(c["tax"] + "/")]
        prices = [x for x in (usd(p) for p in ps) if x is not None]
        med = f"{statistics.median(prices):.2f}" if prices else "-"
        paid = f"{sum(1 for x in prices if x > 0) / len(prices):.0%}" if prices else "-"
        w(f"| {c['tax']} | {c['total']:,} | {c['hot_total']:,} | {len(ps)} | {med} | {paid} |")
    w("")

    # 4. 앱·플러그인 마켓 신규 진입자
    def grow(cur_list, prev_list, key, metric):
        pv = {x[key]: x for x in prev_list}
        return sorted(cur_list, key=lambda x: -(x[metric] - pv.get(x[key], {}).get(metric, 0)))
    w("## 4. 신규 확장 프로그램·플러그인 중 사용자가 빨리 붙는 것")
    w("")
    w("Firefox 부가기능(최근 등록, 일일 사용자 순):")
    w("")
    for x in grow(amo, P.get("amo", {}).get("new", []), "slug", "users")[:10]:
        w(f"- {md_link(x['name'], x.get('url') or '')} · 등록 {x['created']} · 일일 사용자 {x['users']:,} · 분류 {', '.join(x['cats'][:3])}")
    w("")
    w("WordPress 플러그인(최근 등록, 다운로드 순):")
    w("")
    for x in grow(wp, P.get("wordpress", {}).get("new", []), "slug", "downloaded")[:10]:
        w(f"- [{x['name']}](https://wordpress.org/plugins/{x['slug']}/) · 등록 {x['added']} · 다운로드 {x['downloaded']:,} · 설치 {x['installs']:,} · {', '.join(x['tags'][:4])}")
    w("")

    # 5. Atlassian 카테고리 밀도
    pa = {c["category"]: c["cloud_apps"] for c in P.get("atlassian", {}).get("categories", [])}
    acs = sorted(at.get("categories", []), key=lambda c: c["cloud_apps"] or 0)
    w(f"## 5. Atlassian 마켓(클라우드 앱 {at.get('cloud_total') or '-'}개) 카테고리 경쟁 밀도")
    w("")
    w("앱 수가 적은 카테고리 = 경쟁이 얇은 곳. 하루 변화는 신규 진입 수.")
    w("")
    w("| 카테고리 | 클라우드 앱 | 하루 변화 |")
    w("|---|---:|---:|")
    for c in acs:
        d = c["cloud_apps"] - pa[c["category"]] if c["category"] in pa else None
        w(f"| {c['category']} | {c['cloud_apps']:,} | {f'{d:+}' if d is not None else '-'} |")
    w("")

    # 6. 공모전·해커톤
    items = [x for x in radar.get("items", []) if not (set(x.get("flags", [])) & SKIP_FLAGS)
             and (days_left(x) is None or days_left(x) >= 3)]
    items.sort(key=lambda x: -x.get("score", 0))
    w(f"## 6. 참가 가능 공모전·해커톤 (레이더 {len(radar.get('items', [])):,}건 중 AI금지·참가비·상금없음·자격제한·마감 3일 미만 제외 {len(items):,}건, 상위 25)")
    w("")
    w("| 점수 | 제목 | 출처 | 기간·마감 | 상금 | 확인할 점 |")
    w("|---:|---|---|---|---|---|")
    for x in items[:25]:
        prize = x.get("first_prize") or (f"${x['prize_usd']:,}" if x.get("prize_usd") else "") or \
            (f"₹{x['prize_inr']:,}" if x.get("prize_inr") else "") or x.get("total_prize", "")
        note = "; ".join(x.get("reasons", []))[:90]
        w(f"| {x.get('score', 0):.0f} | {md_link(x['title'][:70], x['url'])} | {x['source']} | {x.get('dday') or x.get('period', '')} | {prize} | {note} |")
    w("")

    # 7. 현상금
    w("## 7. 현상금(Superteam Earn, 진행 중)")
    w("")
    for x in sorted(bnt, key=lambda x: -(x.get("reward") or 0)):
        w(f"- {md_link(x['title'], x['url'])} · {x.get('reward') or '-'} {x.get('token') or ''} · 마감 {str(x.get('deadline'))[:10]} · 제출 {x.get('submissions')}건 · AI 에이전트 참가 {'불가' if x.get('agent') == 'HUMAN_ONLY' else '가능'}")
    w("")

    # 8. 일감 리드
    hm = leads.get("hn_matches", [])
    w(f"## 8. 원격 계약·프리랜서 일감 리드 (HN 구인글 {leads.get('hn_scanned', 0):,}건 중 키워드 일치 {len(hm)}건)")
    w("")
    w("연락은 지현님 명의 외부 메시지라 승인 후에만 합니다. 여기서는 목록만 남깁니다.")
    w("")
    for x in hm[:15]:
        w(f"- [{x['text'][:90]}]({x['url']}) · 키워드 {', '.join(x['kw'][:5])}")
    w("")

    # 9. 공공조달 공고
    td = S.get("tenders", {})
    w("## 9. 공공조달 공고(EU TED 최근 14일 · 영국 Contracts Finder 접수 중)")
    w("")
    w("EU는 GPA 가입국인 한국 사업자도 입찰 자격이 있습니다(EU 지침 2014/24 제25조). 입찰·문의는 지현님 명의 외부 행위라 목록만 남깁니다.")
    w("")
    for label, v in (td.get("ted") or {}).items():
        w(f"- TED {label}: 14일간 {v.get('total_14d') or 0}건, 마감 전 {len(v.get('open', []))}건")
        for x in v.get("open", [])[:5]:
            w(f"  - {md_link(x['title'][:90], x['url'])} · {x.get('country', '')} · 마감 {x.get('deadline') or '-'}" + (f" · 추정가 €{x['value']}" if x.get('value') else ""))
    for kw, v in (td.get("contracts_finder") or {}).items():
        w(f"- 영국 '{kw}': 접수 중 {v.get('total') or 0}건")
        for x in v.get("open", [])[:5]:
            w(f"  - {md_link(x['title'][:90], x['url'])} · {x.get('buyer', '')} · 마감 {x.get('deadline') or '-'}")
    w("")

    w("## 점수 규칙")
    w("")
    w("- Gumroad 카테고리 점수 = (최근 인기 신상품 수 ÷ 전체 상품 수) × 1000 ÷ log10(전체 상품 수). 전체 300개 미만 하위 카테고리는 제외. '최근 인기 신상품'은 Gumroad 검색의 hot_and_new 정렬 결과 수.")
    w("- 판매 속도 대용치 = 같은 상품의 후기 수 하루 증가분(Gumroad는 판매량을 공개하지 않아 후기 증가로 대신함, 추정).")
    w("- 공모전 점수는 contest-radar의 score(상금·경쟁·자격 반영) 그대로.")
    w("- Etsy·Fiverr·Reddit은 자동 접근을 막아 두어(403) 수집하지 않습니다.")

    text = "\n".join(L) + "\n"
    (out_dir / f"{cur['date']}.md").write_text(text, encoding="utf-8")
    (out_dir / "latest.md").write_text(text, encoding="utf-8")
    print(f"report: {out_dir / (cur['date'] + '.md')} ({len(text):,} chars)")


if __name__ == "__main__":
    main()
