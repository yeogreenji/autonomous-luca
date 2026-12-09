"""공모전 레이더: 국내(위비티)·해외(Devpost) 공모전을 매일 모아 '도전할 만한 대회'를 고른다.

판정 항목
- 자격: 학생·청소년·지역 주민만 받는 대회인지 (일반인 참가 가능 여부)
- AI 사용: 생성형 AI 사용을 금지하는 조항이 있는지 (근거 문장을 함께 남김)
- 출연: 얼굴·본인 출연이 필요한지
- 기대 점수: 상 개수 ÷ 예상 경쟁(조회수·등록자 수)으로 본 '당첨 기회'와 상금 규모

표준 라이브러리만 쓴다. 사이트에 부담을 주지 않도록 요청 사이에 쉬고, 하루 상세 조회 수를 제한한다.
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
KST = timezone(timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (compatible; contest-radar/1.0; +https://github.com/yeogreenji/autonomous-luca)"}
DELAY = 1.2
RULES_VERSION = 7
MAX_WEVITY_DETAIL = int(sys.argv[1]) if len(sys.argv) > 1 else 160

# 위비티 공모전 분야 (gub=1)
WEVITY_CATS = {1: "기획/아이디어", 2: "광고/마케팅", 3: "논문/리포트", 4: "영상/UCC/사진", 5: "디자인/캐릭터/웹툰",
               6: "웹/모바일/IT", 7: "게임/소프트웨어", 8: "과학/공학", 9: "문학/글/시나리오", 10: "건축/건설/인테리어",
               11: "네이밍/슬로건", 12: "예체능/미술/음악", 13: "대외활동/서포터즈", 14: "봉사활동", 15: "취업/창업",
               16: "해외", 17: "기타", 20: "웹/모바일/IT"}


LAST_ERR: dict = {}


def get(url: str, tries: int = 3) -> str:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            raw = urllib.request.urlopen(req, timeout=30).read()
            return raw.decode("utf-8", errors="ignore")
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                LAST_ERR[url] = str(e)[:80]
                print("fetch fail", url, e, file=sys.stderr)
                return ""
            time.sleep(3 * (i + 1))
    return ""


def text_of(fragment: str) -> str:
    s = re.sub(r"<(br|/div|/p|/li|/tr)[^>]*>", "\n", fragment, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


# ---------------------------------------------------------------- rules (Korean)
RESTRICT_TARGET = [
    (r"초[·ㆍ.]?\s*중[·ㆍ.]?\s*고|초등학생|중학생|고등학생|청소년", "청소년 대상"),
    (r"대학(교)?\s*\(?원?\)?\s*생|대학생|대학원생|재학생|휴학생", "대학생 대상"),
    (r"재직자|임직원|소속\s*직원|공무원만", "특정 소속 대상"),
]
OPEN_TARGET = r"제한\s*없음|누구나|일반인|전\s*국민|국민\s*누구나|대한민국\s*국민"
REGION = r"([가-힣]{2,6}(시|도|군|구))\s*(에\s*)?(거주|소재|주소|도민|시민|구민|군민)"
AI_BAN = [
    r"(생성형\s*)?(AI|인공지능)[^\n.。]{0,25}(사용|활용|이용|생성|제작)[^\n.。]{0,25}(불가|금지|제한|불허|실격|제외|인정\s*하지|수상\s*취소|안\s*됨|안됩니다|할\s*수\s*없)",
    r"(AI|인공지능)[^\n.。]{0,15}(작품|결과물|창작물)[^\n.。]{0,20}(불가|금지|제외|접수\s*불가|심사\s*제외)",
    r"(AI|인공지능)\s*(미사용|사용\s*금지|활용\s*금지)",
    r"(직접|순수)\s*(창작|제작)한\s*(작품|것)만",
]
AI_ALLOW = r"(AI|인공지능)[^\n.。]{0,20}(활용|사용|이용)[^\n.。]{0,15}(가능|허용|권장|환영|해야|하여|한\s*작품)|생성형\s*AI\s*(를|을)?\s*활용한|AI\s*(영상|창작|활용)\s*공모"
FACE = r"(본인|응모자)[^\n.。]{0,10}(출연|얼굴|목소리|육성)|얼굴이\s*(나오|드러나)|직접\s*출연"
FEE = r"(참가비|응모비|출품비|심사비)[^\n.。]{0,12}(\d[\d,]*\s*원|\$\s*\d|있음|납부|결제)"
PRIZE_N = r"(\d{1,3})\s*(명|팀|편|작품|점)"


def won(s: str) -> int:
    """'200만원', '1천만원이하', '3,000만원' → 원 단위 정수(모르면 0)."""
    s = s.replace(",", "").replace(" ", "")
    m = re.search(r"(\d+)\s*억", s)
    total = int(m.group(1)) * 100_000_000 if m else 0
    m = re.search(r"(\d+)\s*천\s*만", s)
    if m:
        total += int(m.group(1)) * 10_000_000
    else:
        m = re.search(r"(\d+)\s*만", s)
        if m:
            total += int(m.group(1)) * 10_000
    if not total:
        m = re.search(r"(\d{4,})\s*원", s)
        if m:
            total = int(m.group(1))
    return total


def snippet(text: str, m: re.Match, pad: int = 40) -> str:
    a, b = max(0, m.start() - pad), min(len(text), m.end() + pad)
    return text[a:b].replace("\n", " ").strip()


AWARD = r"(대상|최우수상?|우수상|장려상|입선|가작|특별상|인기상|금상|은상|동상|본상|참가상|노력상|\d등|[1-9]위)"


def prize_count(text: str) -> int:
    """수상 이름 바로 뒤 숫자('장려상 10팀', '우수상(2명)')만 더해 수상 작품 수를 어림한다. 숫자가 없으면 1로 센다."""
    total, seen = 0, set()
    for m in re.finditer(AWARD, text):
        key = (m.group(1), m.start() // 400)
        if key in seen:
            continue
        seen.add(key)
        after = text[m.end():m.end() + 28]
        n = re.search(r"(\d{1,3})\s*(명|팀|편|작품|점|개)", after)
        cut = re.search(r"\d{2,}\s*만|원", after)
        if n and (not cut or n.start() < cut.start() or "(" in after[:n.start() + 1]):
            total += min(int(n.group(1)), 100)
        else:
            total += 1
    return min(total, 200)


ELIG_HEAD = r"(참가|응모|지원|참여)\s*(자격|대상)"
BODY_RESTRICT = [
    (r"(대학|대학원)[^\n]{0,25}(재학생|휴학생|재학\s*중)", "대학(원) 재학생 대상"),
    (r"(만\s*)?\d{1,2}\s*세\s*[~\-–]\s*(만\s*)?\d{1,2}\s*세", "나이 제한"),
    (r"(청년|대학생|대학\(?원?\)?생|청소년|고등학생|재학생|학생)[^\n.]{0,12}(만\s|만$|에\s*한함|한정|대상으로\s*합니다)", "특정 대상 한정"),
    (r"[가-힣]{2,5}\s*(지역|시|도|군)\s*(소재\s*)?(대학|거주|소재)", "지역 한정"),
    (r"(거주하는|소속)\s*(대학생|대학원생)|^[^\n]{0,40}(대학생|대학원생)\s*[,및또는]", "대학(원)생 대상"),
]


def elig_part(body: str) -> str:
    m = re.search(ELIG_HEAD, body)
    return body[m.start():m.start() + 220] if m else body[:1200]


def judge_kr(target: str, body: str, title: str = "") -> dict:
    flags, reasons = [], []
    whole = target + "\n" + body
    tgt = target.replace(" ", "")
    part = elig_part(body)
    hit = None
    for pat, label in BODY_RESTRICT:
        for m in re.finditer(pat, part):
            line = part[max(0, m.start() - 30):m.end() + 30]
            if re.search(r"(재학\s*여부\s*무관|학력\s*무관|신분\s*무관|누구나|제한\s*없)", line):
                continue
            hit = (m, label)
            break
        if hit:
            break
    title_hit = re.search(r"대학\(?원?\)?생|대학생|고교생|중고생|청소년", title) and not re.search(r"일반|국민|누구나", title)
    only = [label for pat, label in RESTRICT_TARGET if re.search(pat, target)]
    if hit:
        flags.append("자격제한")
        reasons.append(f"{hit[1]}: '…{snippet(part, hit[0], 20)}…'")
    elif title_hit:
        flags.append("자격제한")
        reasons.append(f"대회 이름에 대상 한정: '{title[:50]}'")
    elif not re.search(OPEN_TARGET, target):
        if only and "기타" not in tgt:
            flags.append("자격제한")
            reasons.append(f"{only[0]}: 응모대상 '{target.strip()[:40]}'")
        elif re.search(ELIG_HEAD + r"[^\n]{0,30}(" + OPEN_TARGET + ")", body):
            pass
        elif only or tgt in ("기타", ""):
            flags.append("자격확인")
            reasons.append(f"응모대상 '{target.strip()[:40]}' — 일반인 참가 가능 여부를 요강에서 확인해야 함")
    m = re.search(REGION, target) or re.search(r"(거주|소재)[^\n]{0,10}(자|기업)만", target)
    if m:
        flags.append("지역제한")
        reasons.append(f"지역 제한: '{snippet(target, m, 15)}'")
    ban = None
    for pat in AI_BAN:
        m = re.search(pat, whole, flags=re.I)
        if m and not re.search(r"(표절|도용|저작권|타인)", snippet(whole, m, 10)):
            ban = m
            break
    if ban:
        flags.append("AI금지")
        reasons.append(f"AI 금지 조항: '…{snippet(whole, ban)}…'")
    allow = re.search(AI_ALLOW, whole, flags=re.I)
    m = re.search(FACE, whole)
    if m:
        flags.append("출연필요")
        reasons.append(f"출연 필요: '…{snippet(whole, m, 20)}…'")
    m = re.search(FEE, whole)
    if m and not re.search(r"(없음|무료|0원)", snippet(whole, m, 8)):
        flags.append("참가비")
        reasons.append(f"참가비: '…{snippet(whole, m, 15)}…'")
    return {"flags": flags, "reasons": reasons, "ai_welcome": bool(allow) and not ban}


# ---------------------------------------------------------------- wevity
def wevity_list(cidx: int, pages: int = 3) -> list[dict]:
    out = []
    for gp in range(1, pages + 1):
        url = f"https://www.wevity.com/?c=find&s=1&gub=1&cidx={cidx}&gp={gp}"
        s = get(url)
        time.sleep(DELAY)
        for li in re.findall(r"<li\s*(?:class='bg')?\s*><!--class=\"bg\" -->(.*?)</li>", s, flags=re.S):
            m = re.search(r'href="\?([^"]*ix=(\d+)[^"]*)">(.*?)</a>', li, flags=re.S)
            if not m:
                continue
            title = text_of(re.sub(r"<span.*?</span>", "", m.group(3)))
            dday = text_of((re.search(r'<div class="day">(.*?)</div>', li, flags=re.S) or [None, ""])[1])
            views = int(re.sub(r"\D", "", (re.search(r'<div class="read">(.*?)</div>', li, flags=re.S) or [None, "0"])[1]) or 0)
            organ = text_of((re.search(r'<div class="organ">(.*?)</div>', li, flags=re.S) or [None, ""])[1])
            if "마감" in dday and "임박" not in dday:
                continue
            if re.search(r"서포터즈|기자단|체험단|멘토\s*모집|모집$|봉사단|원정대|홍보대사|인턴", title):
                continue
            out.append({"id": "wv" + m.group(2), "ix": m.group(2), "title": title, "organ": organ, "dday": dday.split()[0] if dday else "",
                        "views": views, "cat": WEVITY_CATS.get(cidx, str(cidx)),
                        "url": f"https://www.wevity.com/?c=find&s=1&gub=1&cidx={cidx}&gbn=view&ix={m.group(2)}"})
        if len(out) == 0:
            break
    return out


def field(s: str, name: str) -> str:
    m = re.search(r'<span class="tit">\s*' + re.escape(name) + r'\s*</span>(.*?)</li>', s, flags=re.S)
    return text_of(m.group(1)) if m else ""


def wevity_detail(item: dict) -> dict:
    s = get(item["url"])
    time.sleep(DELAY)
    if not s:
        return item
    body = ""
    m = re.search(r'id="viewContents(?:Idea)?">(.*?)(<a name="interview"|<div class="event-notice)', s, flags=re.S)
    if m:
        body = text_of(m.group(1))[:6000]
    item.update({
        "target": field(s, "응모대상"), "field": field(s, "분야"), "period": re.sub(r"\s*D-\d+.*", "", field(s, "접수기간")),
        "total_prize": field(s, "총 상금"), "first_prize": field(s, "1등 상금"),
        "homepage": (re.search(r'<span class="tit">홈페이지</span>.*?href="([^"]+)"', s, flags=re.S) or [None, ""])[1],
        "body_len": len(body), "body": body[:3000],
    })
    item.update(judge_kr(item["target"], body, item.get("title", "")))
    item["n_prizes"] = prize_count(body)
    if len(body) < 150:
        item.setdefault("flags", []).append("요강이미지")
        item.setdefault("reasons", []).append("상세 요강이 이미지뿐이라 글로 판정할 수 없음(주최 홈페이지 확인 필요)")
    item["prize_won"] = won(item["first_prize"]) or won(item["total_prize"])
    return item


def score_kr(it: dict) -> float:
    """조회수는 경쟁의 대리 지표. 조회 1,000회당 응모 약 10건으로 어림(추정)."""
    n = max(it.get("n_prizes", 0), 1)
    est_entries = max(it.get("views", 0) / 40.0, 40.0)
    chance = min(n / est_entries, 1.0)
    money = it.get("prize_won", 0)
    it["est_entries"] = round(est_entries)
    it["chance"] = round(chance, 3)
    s = chance * 60 + min(money / 5_000_000, 1.0) * 25 + (15 if it.get("ai_welcome") else 0)
    return round(s - 100 * len([f for f in it.get("flags", []) if f in ("자격제한", "AI금지", "지역제한", "참가비")]) - 30 * ("출연필요" in it.get("flags", [])) - 20 * ("요강이미지" in it.get("flags", [])) - 25 * ("자격확인" in it.get("flags", [])), 1)


# ---------------------------------------------------------------- devpost
DP_EXCLUDE = r"(not open to|excluding|except|void in|cannot participate)[^.]{0,400}?Korea"
DP_STUDENT = r"(must be (a |an )?(currently )?(enrolled|registered) (student|in)|students? only|open (only )?to (university |college |high school )?students|student hackathon)"


def devpost() -> list[dict]:
    out = []
    for page in range(1, 9):
        q = "status[]=open&challenge_type[]=online&open_to[]=public&order_by=prize-amount&page=" + str(page)
        try:
            d = json.loads(get("https://devpost.com/api/hackathons?" + q) or "{}")
        except json.JSONDecodeError:
            break
        time.sleep(DELAY)
        hs = d.get("hackathons", [])
        if not hs:
            break
        for h in hs:
            prize = int(re.sub(r"\D", "", h.get("prize_amount", "")) or 0)
            cash = (h.get("prizes_counts") or {}).get("cash", 0)
            out.append({"id": "dp" + str(h["id"]), "title": h["title"], "organ": h.get("organization_name") or "", "url": h["url"],
                         "dday": h.get("time_left_to_submission", ""), "period": h.get("submission_period_dates", ""),
                         "prize_usd": prize, "n_prizes": cash, "registrations": h.get("registrations_count", 0),
                         "themes": [t["name"] for t in h.get("themes", [])], "cat": "해외 해커톤"})
    for it in out:
        if it["prize_usd"] <= 0:
            it.update({"flags": ["상금없음"], "reasons": ["현금 상금 없음"]})
            continue
        ru = it["url"].rstrip("/") + "/rules"
        rules = text_of(get(ru, tries=1))
        time.sleep(DELAY)
        it["rules_len"] = len(rules)
        if not rules:
            it.update({"flags": ["자격확인"], "reasons": ["규정 페이지가 자동 읽기를 허용하지 않아 참가 가능 국가를 직접 확인해야 함 (" + LAST_ERR.get(ru, "빈 응답") + ")"],
                       "ai_welcome": "Machine Learning/AI" in it["themes"]})
            continue
        flags, reasons = [], []
        m = re.search(DP_EXCLUDE, rules, flags=re.I | re.S)
        if m:
            flags.append("자격제한")
            reasons.append("한국 거주자 제외: '…" + snippet(rules, m, 0)[:160] + "…'")
        elif "Korea" not in rules and re.search(r"(legal )?residents of[^.]{0,300}(United States|Canada|European Union|United Kingdom|India|Australia)", rules, flags=re.I):
            mm = re.search(r"residents of[^.]{0,200}", rules, flags=re.I)
            flags.append("자격제한")
            reasons.append("참가 가능 국가에 한국 없음: '" + (mm.group(0)[:160] if mm else "") + "…'")
        m = re.search(DP_STUDENT, rules, flags=re.I)
        if m:
            flags.append("자격제한")
            reasons.append("학생 전용: '…" + snippet(rules, m, 20) + "…'")
        m = re.search(r"(AI|generative)[^.]{0,40}(not (be )?(allowed|permitted)|prohibited|forbidden)", rules, flags=re.I)
        if m:
            flags.append("AI금지")
            reasons.append("AI 금지: '…" + snippet(rules, m, 20) + "…'")
        it.update({"flags": flags, "reasons": reasons, "ai_welcome": bool(re.search(r"Machine Learning/AI", " ".join(it["themes"])))})
    return out


def score_dp(it: dict) -> float:
    """제출 수는 보통 등록자의 약 10%(추정). 상 개수 ÷ 예상 제출 수 = 기회."""
    est = max(it.get("registrations", 0) * 0.10, 10)
    chance = min(max(it.get("n_prizes", 0), 0) / est, 1.0)
    it["est_entries"] = round(est)
    it["chance"] = round(chance, 3)
    s = chance * 60 + min(it.get("prize_usd", 0) / 20000, 1.0) * 25 + (15 if it.get("ai_welcome") else 0)
    return round(s - 100 * len([f for f in it.get("flags", []) if f in ("자격제한", "AI금지", "상금없음")]) - 25 * ("자격확인" in it.get("flags", [])), 1)


# ---------------------------------------------------------------- contestwatchers (worldwide, all fields)
CW_SKIP = {"expired", "finished", "residency", "scholarship", "workshop", "grant"}
CW_RESIDE = r"(only )?(open|restricted|limited) (only )?to[^.]{0,80}(residents?|citizens?|nationals?|living|based|residing)[^.]{0,80}|(residents?|citizens?|nationals?) of [A-Z][^.]{0,80}only|residing in [A-Z][^.]{0,60}"
CW_WORLD = r"(worldwide|international|all countries|any country|any nationality|from around the world|global(ly)?|regardless of (their )?(nationality|location))"
CW_STUDENT = r"(open (only )?to[^.]{0,40}students|must be (a |an )?(currently )?enrolled|students? only|student competition|for students)"
CW_AGE = r"aged? (between )?(\d{1,2}) ?(to|and|-|–) ?(\d{1,2})|(only|must be|entrants|participants|applicants)[^.]{0,30}under (the age of )?(\d{2})|up to (\d{1,2})(th)? grade"
CW_AI_BAN = r"((\bAI\b|[Aa]rtificial [Ii]ntelligence|[Gg]enerative)[^.]{0,60}(not (be )?(allowed|permitted|accepted|eligible)|prohibited|forbidden|banned|excluded|disqualif))|(([Nn]o|[Ww]ithout) (use of )?(\bAI\b|generative AI)[- ](generated|tools|images))|(not (be )?accepting[^.]{0,20}\bAI\b)|(\bAI\b[^.]{0,40}(text-to-image|generated)[^.]{0,40}(not|never) (be )?(accepted|eligible|allowed))"
CW_FEE = r"(entry|submission|registration|application) fee[^.]{0,40}(\$|€|£|¥|USD|EUR|GBP|\d)"
CW_PRO = r"(eligibility is )?(limited|restricted) to[^.]{0,20}(industry )?professionals|open to professional (photographers|architects|designers|illustrators|filmmakers) only|professional (photographers|architects|engineers) only|(licensed|registered|chartered|qualified) (architects?|engineers?)|submissions from architects and engineers"
CW_MONEY = r"(\$|€|£|¥|USD|EUR|GBP|CHF|JPY|INR|₹)\s?\d[\d,.]*|\d[\d,.]*\s?(Euro|euros|USD|dollars|EUR|GBP|pounds|CHF|yen|JPY)"


CW_DIAG: dict = {}


def cw_list(cats=("free", "open"), pages: int = 25) -> list[dict]:
    out, seen = [], set()
    for cat in cats:
        out += _cw_cat(cat, pages, seen)
    return out


def _cw_cat(cat: str, pages: int, seen: set) -> list[dict]:
    out = []
    for n in range(1, pages + 1):
        u = "https://www.contestwatchers.com/category/" + cat + "/" + ("" if n == 1 else "page/" + str(n) + "/")
        h = get(u, tries=1)
        time.sleep(DELAY)
        arts = re.findall(r'<article id="article-(\d+)" class="([^"]+)"(.*?)</article>', h, flags=re.S)
        CW_DIAG[cat + str(n)] = [len(h), len(arts), LAST_ERR.get(u, "")]
        if not arts:
            break
        for aid, cls, body in arts:
            cats = set(re.findall(r"category-([a-z0-9-]+)", cls))
            if aid in seen or cats & CW_SKIP:
                continue
            seen.add(aid)
            m = re.search(r'<a class="[^"]*cw_link_wrap" title="([^"]*)" href="([^"]+)"[^>]*>(.*?)</a>', body, flags=re.S)
            if not m:
                continue
            title = text_of(re.sub(r"<p .*", "", m.group(3), flags=re.S))
            st = re.search(r'cw-contest-status"><strong>(.*?)</strong>', body, flags=re.S)
            out.append({"id": "cw" + aid, "title": title, "summary": html.unescape(m.group(1)), "url": m.group(2),
                        "cats": sorted(cats), "dday": text_of(st.group(1)) if st else "", "cat": "해외 공모전"})
    return out


def cw_judge(it: dict, page: str) -> None:
    i = page.find('<div class="article-content">')
    j = page.find("</article>", i)
    body = text_of(page[i:j]) if i > 0 else it["summary"]
    dl = re.search(r"<dt>Deadline</dt><dd>.*?<strong>(.*?)</strong>", page, flags=re.S)
    it["period"] = text_of(dl.group(1)) if dl else ""
    it["body"] = body[:3000]
    txt = it["summary"] + "\n" + body
    flags, reasons = [], []
    if "students-only" in it["cats"]:
        flags.append("자격제한"); reasons.append("학생 전용(사이트 분류)")
    elif (m := re.search(CW_STUDENT, txt, flags=re.I)) and "open" not in it["cats"]:
        flags.append("자격제한"); reasons.append("학생 대상: '…" + snippet(txt, m, 30) + "…'")
    m = re.search(CW_RESIDE, txt)
    if m and "Korea" not in m.group(0) and not re.search(CW_WORLD, m.group(0), flags=re.I):
        flags.append("자격제한"); reasons.append("거주·국적 제한: '…" + snippet(txt, m, 10)[:180] + "…'")
    m = re.search(CW_AGE, txt, flags=re.I)
    if m:
        nums = [int(x) for x in m.groups() if x and x.isdigit()]
        if nums and max(nums) < 40:
            flags.append("자격확인"); reasons.append("나이 제한: '" + m.group(0) + "'")
    m = re.search(CW_PRO, txt, flags=re.I)
    if m:
        flags.append("자격제한"); reasons.append("전문가·자격 보유자 한정: '…" + snippet(txt, m, 20) + "…'")
    m = re.search(CW_AI_BAN, txt)
    if m:
        flags.append("AI금지"); reasons.append("AI 금지: '…" + snippet(txt, m, 20) + "…'")
    m = re.search(CW_FEE, txt, flags=re.I)
    if m and re.search(r"(\$|€|£)\s?0\b|free (single )?entry|free to enter", txt[m.start():m.end() + 80], flags=re.I):
        m = None  # a free tier exists
    if "free" not in it["cats"] and m:
        flags.append("참가비"); reasons.append("참가비: '…" + snippet(txt, m, 10) + "…'")
    money = re.findall(CW_MONEY, txt)
    it["n_prizes"] = min(max(len(re.findall(CW_MONEY, body)), 0), 50)
    if not money and not re.search(r"cash|prize money|award of", txt, flags=re.I):
        flags.append("상금없음"); reasons.append("현금 상금 표기 없음(전시·출판 위주)")
    it["ai_welcome"] = bool(re.search(r"\b(AI|artificial intelligence)[- ](generated|film|art|tools?)\b", txt))
    it.update({"flags": flags, "reasons": reasons})


def contestwatchers(prev: dict, max_detail: int = 120) -> list[dict]:
    items, n = cw_list(), 0
    for it in items:
        old = prev.get(it["id"])
        if old and old.get("rv") == RULES_VERSION and "flags" in old:
            for k in ("body", "period", "flags", "reasons", "n_prizes", "ai_welcome"):
                if k in old:
                    it[k] = old[k]
            continue
        if n >= max_detail:
            continue
        page = get(it["url"], tries=1)
        time.sleep(DELAY)
        n += 1
        if page:
            cw_judge(it, page)
            it["rv"] = RULES_VERSION
    return items


def score_cw(it: dict) -> float:
    """응모 수는 공개되지 않아 300편으로 가정(추정). 상 개수 ÷ 300 = 기회."""
    if "flags" not in it:
        return -999
    est = 300
    chance = min(max(it.get("n_prizes", 0), 1) / est, 1.0)
    it["est_entries"] = est
    it["chance"] = round(chance, 3)
    s = chance * 60 + 10 + (15 if it.get("ai_welcome") else 0)
    hard = [f for f in it["flags"] if f in ("자격제한", "AI금지", "상금없음", "참가비")]
    return round(s - 100 * len(hard) - 25 * ("자격확인" in it["flags"]), 1)


# ---------------------------------------------------------------- unstop (India-based, real registration counts)
def unstop(pages: int = 6) -> list[dict]:
    out = []
    for n in range(1, pages + 1):
        u = "https://unstop.com/api/public/opportunity/search-result?opportunity=competitions&per_page=30&oppstatus=open&page=" + str(n)
        try:
            d = json.loads(get(u, tries=1) or "{}").get("data", {})
        except json.JSONDecodeError:
            break
        time.sleep(DELAY)
        for x in d.get("data", []):
            elig = [f["name"] for f in (x.get("filters") or []) if f.get("type") == "eligible"]
            cash = sum(int(p.get("cash") or 0) for p in (x.get("prizes") or []) if isinstance(p, dict))
            npz = len([p for p in (x.get("prizes") or []) if isinstance(p, dict) and (p.get("cash") or 0)])
            flags, reasons = [], []
            if elig and not set(elig) & {"All", "Everyone", "Experienced Professionals", "Fresher", "Others"}:
                flags.append("자격제한"); reasons.append("대상: " + ", ".join(elig[:4]))
            if x.get("isPaid") in (True, 1, "1", "True"):
                flags.append("참가비"); reasons.append("유료 등록")
            if not cash:
                flags.append("상금없음"); reasons.append("현금 상금 없음")
            if not flags:
                flags.append("자격확인"); reasons.append("인도 플랫폼: 해외 거주자 상금 수령 가능 여부 직접 확인")
            out.append({"id": "us" + str(x["id"]), "title": x.get("title", ""), "organ": (x.get("organisation") or {}).get("name", ""),
                        "url": x.get("seo_url", ""), "period": (x.get("end_date") or "")[:10], "cat": "해외 공모전",
                        "registrations": int(x.get("registerCount") or 0), "n_prizes": npz, "prize_inr": cash,
                        "flags": flags, "reasons": reasons})
        if n >= int(d.get("last_page") or 1):
            break
    return out


def score_us(it: dict) -> float:
    est = max(it.get("registrations", 0) * 0.3, 10)
    chance = min(max(it.get("n_prizes", 0), 0) / est, 1.0)
    it["est_entries"], it["chance"] = round(est), round(chance, 3)
    hard = [f for f in it["flags"] if f in ("자격제한", "AI금지", "상금없음", "참가비")]
    return round(chance * 60 + min(it.get("prize_inr", 0) / 200000, 1.0) * 25 - 100 * len(hard) - 25 * ("자격확인" in it["flags"]), 1)


# ---------------------------------------------------------------- main
def main() -> None:
    t0 = time.time()
    DATA.mkdir(exist_ok=True)
    prev = {}
    p = DATA / "latest.json"
    if p.exists():
        prev = {x["id"]: x for x in json.loads(p.read_text())["items"]}
    seen, kr = set(), []
    for cidx in (1, 3, 6, 9, 11, 20, 2, 8, 15, 17, 7):
        for it in wevity_list(cidx):
            key = re.sub(r"\W", "", it["title"])
            if it["id"] in seen or key in seen:
                continue
            seen.update({it["id"], key})
            kr.append(it)
    n_detail = 0
    for it in kr:
        old = prev.get(it["id"])
        if old and old.get("rv") == RULES_VERSION and "reasons" in old:
            for k in ("body", "target", "field", "period", "total_prize", "first_prize", "homepage", "flags", "reasons", "ai_welcome", "n_prizes", "prize_won", "body_len"):
                if k in old:
                    it[k] = old[k]
        elif n_detail < MAX_WEVITY_DETAIL:
            wevity_detail(it)
            it["rv"] = RULES_VERSION
            n_detail += 1
        it["source"] = "위비티"
        it["score"] = score_kr(it) if "flags" in it else -999
    dp = devpost()
    for it in dp:
        it["source"] = "Devpost"
        it["score"] = score_dp(it)
    cw = contestwatchers(prev)
    for it in cw:
        it["source"] = "ContestWatchers"
        it["score"] = score_cw(it)
    us = unstop()
    for it in us:
        it["source"] = "Unstop"
        it["score"] = score_us(it)
    items = sorted(kr + dp + cw + us, key=lambda x: -x["score"])
    now = datetime.now(KST)
    stats = {"collected": len(items), "kr": len(kr), "global": len(dp) + len(cw) + len(us), "sources": {"wevity": len(kr), "devpost": len(dp), "contestwatchers": len(cw), "unstop": len(us)}, "detail_fetched": n_detail,
             "passed": sum(1 for x in items if x["score"] > 0), "ai_ban": sum(1 for x in items if "AI금지" in x.get("flags", [])),
             "restricted": sum(1 for x in items if "자격제한" in x.get("flags", []) or "지역제한" in x.get("flags", [])),
             "seconds": round(time.time() - t0), "cw_diag": CW_DIAG}
    bodies = {x["id"]: x.pop("body") for x in items if "body" in x}
    (DATA / "bodies.json").write_text(json.dumps(bodies, ensure_ascii=False))
    p.write_text(json.dumps({"updated": now.isoformat(timespec="minutes"), "stats": stats, "items": items}, ensure_ascii=False, indent=1))
    hist = DATA / "history.jsonl"
    with hist.open("a") as f:
        f.write(json.dumps({"date": now.date().isoformat(), **stats}, ensure_ascii=False) + "\n")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
