아래 도구의 명세와 테스트 케이스를 작성하라. 코드는 쓰지 않는다.

도구: {title}
목표 검색어: {target_query}
이유: {why}

규칙:
- 입력과 출력 요소의 id는 영문 소문자와 하이픈만 쓴다. 입력 id는 "in-"으로, 출력 id는 "out-"으로 시작한다.
- 입력 type은 number, text, date, select, textarea 중 하나다. select면 options 배열을 준다.
- action_id는 계산 버튼 id("btn-"로 시작)다. 입력 즉시 갱신되는 도구여도 버튼은 반드시 둔다.
- test_cases는 최소 {min_cases}개. 경계값(0, 빈 값 처리, 큰 수)을 포함한다.
- expect의 값은 출력 요소 텍스트에 반드시 포함되어야 하는 핵심 문자열이다(예: "1,250,000" 또는 "3일"). 단위를 포함하되 문장 전체를 쓰지 않는다.
- formula에는 계산 규칙을 사람이 검산할 수 있게 정확히 적는다. 반올림 방식도 적는다.

JSON 출력:
{{"slug":"{slug}","title":"{title}","summary":"한 문장 설명","inputs":[{{"id":"in-...","label":"...","type":"number","options":[],"example":"..."}}],"action_id":"btn-calc","outputs":[{{"id":"out-...","label":"..."}}],"formula":"...","test_cases":[{{"name":"...","inputs":{{"in-...":"값"}},"expect":{{"out-...":"핵심 문자열"}}}}]}}
