아래 명세대로 도구를 구현하라. 페이지 틀(헤더, 광고 슬롯, 푸터, 메타태그)은 시스템이 감싸므로 도구 본문만 만든다.

명세(JSON):
{spec}

{feedback}

필수 조건:
- 명세의 모든 입력 id, action_id 버튼, 출력 id를 정확히 그 id로 만든다. 각 입력에는 <label for>를 단다.
- tool_html에는 <script>, <style>, <html>, <head>, <body>, <iframe>, <form action>을 넣지 않는다.
- tool_js는 순수 JavaScript. fetch, XMLHttpRequest, WebSocket, eval, new Function, document.cookie, 외부 import를 쓰지 않는다.
- 숫자는 toLocaleString('ko-KR')로 천 단위 구분한다. 잘못된 입력에는 출력 요소에 안내 문구를 쓴다.
- 모바일 375px 폭에서 가로 스크롤이 생기지 않게 tool_css를 쓴다. 색은 CSS 변수 var(--ink), var(--muted), var(--line), var(--accent), var(--bg)만 쓴다.
- explainer_html은 사용법, 계산 방식, 주의사항을 담는다(<h2>, <p>, <ul>만 사용, 600~1200자). 계산 결과는 참고용임을 밝힌다.
- faq는 실제 사용자가 궁금해할 질문 3~5개.
- title은 30자 이내, description은 80~150자.

JSON 출력:
{{"title":"...","description":"...","h1":"...","tool_html":"...","tool_css":"...","tool_js":"...","explainer_html":"...","faq":[{{"q":"...","a":"..."}}]}}
