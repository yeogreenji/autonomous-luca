"""테스트용 샘플 도구(할인가 계산기). 게이트가 '좋은 도구는 통과, 나쁜 도구는 탈락'시키는지 확인한다."""
import copy

SPEC = {
    "slug": "discount-price-calculator",
    "title": "할인가 계산기",
    "target_query": "할인가 계산기",
    "summary": "정가와 할인율로 최종 가격과 할인 금액을 계산합니다.",
    "inputs": [
        {"id": "in-price", "label": "정가(원)", "type": "number", "example": "10000"},
        {"id": "in-rate", "label": "할인율(%)", "type": "number", "example": "20"},
    ],
    "action_id": "btn-calc",
    "outputs": [{"id": "out-final", "label": "할인가"}, {"id": "out-saved", "label": "할인 금액"}],
    "formula": "할인가 = round(정가 × (1 − 할인율/100)), 할인 금액 = 정가 − 할인가",
    "test_cases": [
        {"name": "기본", "inputs": {"in-price": "10000", "in-rate": "20"}, "expect": {"out-final": "8,000원", "out-saved": "2,000원"}},
        {"name": "0%", "inputs": {"in-price": "5000", "in-rate": "0"}, "expect": {"out-final": "5,000원"}},
        {"name": "100%", "inputs": {"in-price": "5000", "in-rate": "100"}, "expect": {"out-final": "0원"}},
        {"name": "큰 수", "inputs": {"in-price": "1234567", "in-rate": "15"}, "expect": {"out-final": "1,049,382원"}},
        {"name": "반올림", "inputs": {"in-price": "999", "in-rate": "33"}, "expect": {"out-final": "669원"}},
        {"name": "잘못된 입력", "inputs": {"in-price": "", "in-rate": "10"}, "expect": {"out-final": "정가를 입력"}},
    ],
}

IMPL = {
    "title": "할인가 계산기",
    "description": "정가와 할인율을 넣으면 최종 결제 금액과 아낀 금액을 바로 계산합니다. 쇼핑, 세일, 쿠폰 할인 비교에 참고용으로 쓰세요.",
    "h1": "할인가 계산기",
    "tool_html": (
        '<label for="in-price">정가(원)</label><input id="in-price" type="number" inputmode="numeric" placeholder="10000">'
        '<label for="in-rate">할인율(%)</label><input id="in-rate" type="number" inputmode="decimal" placeholder="20">'
        '<button id="btn-calc" type="button">계산하기</button>'
        '<p>할인가: <strong id="out-final">-</strong></p><p>할인 금액: <strong id="out-saved">-</strong></p>'
    ),
    "tool_css": ".tool-note{color:var(--muted)}",
    "tool_js": (
        "document.getElementById('btn-calc').addEventListener('click',function(){"
        "var p=parseFloat(document.getElementById('in-price').value);"
        "var r=parseFloat(document.getElementById('in-rate').value);"
        "var f=document.getElementById('out-final'),s=document.getElementById('out-saved');"
        "if(isNaN(p)||p<0){f.textContent='정가를 입력하세요';s.textContent='-';return;}"
        "if(isNaN(r)||r<0||r>100){f.textContent='할인율은 0~100 사이로 입력하세요';s.textContent='-';return;}"
        "var fin=Math.round(p*(1-r/100));"
        "f.textContent=fin.toLocaleString('ko-KR')+'원';s.textContent=(p-fin).toLocaleString('ko-KR')+'원';});"
    ),
    "explainer_html": (
        "<h2>사용법</h2><p>정가 칸에 원래 가격을, 할인율 칸에 퍼센트 숫자만 입력한 뒤 계산하기를 누르세요. "
        "예를 들어 정가 10,000원에 20% 할인이면 최종 가격은 8,000원이고 2,000원을 아끼게 됩니다. "
        "쿠폰이나 카드 할인처럼 여러 번 할인이 겹치는 경우에는 첫 번째 할인가를 다시 정가 칸에 넣어 한 번 더 계산하면 됩니다.</p>"
        "<h2>계산 방식</h2><p>할인가는 정가에 (1 − 할인율 ÷ 100)을 곱한 뒤 원 단위로 반올림합니다. 할인 금액은 정가에서 할인가를 뺀 값입니다. "
        "그래서 999원에 33% 할인을 적용하면 669.33원이 반올림되어 669원이 됩니다. 쇼핑몰마다 원 단위 절사나 올림을 쓰는 경우가 있어 실제 결제 금액과 몇 원 차이가 날 수 있습니다.</p>"
        "<h2>주의사항</h2><ul><li>결과는 참고용이며 실제 결제 금액은 판매처 기준을 따릅니다.</li>"
        "<li>배송비, 적립금, 부가세 별도 표기는 반영하지 않습니다.</li><li>입력값은 브라우저 안에서만 계산되고 저장되지 않습니다.</li></ul>"
    ),
    "faq": [
        {"q": "할인이 두 번 겹치면 어떻게 계산하나요?", "a": "첫 할인가를 다시 정가로 넣고 두 번째 할인율로 계산하세요. 20%와 10%가 겹치면 30%가 아니라 28% 할인이 됩니다."},
        {"q": "소수점 할인율도 되나요?", "a": "네, 12.5처럼 소수점 할인율도 입력할 수 있습니다."},
        {"q": "실제 결제 금액과 다른 이유는요?", "a": "판매처마다 원 단위 반올림, 절사 방식이 달라 몇 원 차이가 날 수 있습니다."},
    ],
}


def spec():
    return copy.deepcopy(SPEC)


def impl(**changes):
    d = copy.deepcopy(IMPL)
    d.update(changes)
    return d
