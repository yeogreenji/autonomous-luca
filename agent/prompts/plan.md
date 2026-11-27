다음 자료를 보고 오늘 만들 도구 후보 3개를 제안하고 점수를 매겨라.

[기억: 이미 만든 도구]
{existing}

[최근 거절된 아이디어]
{rejected}

[직전 회고]
{journal}

[꾸준한 수요 영역]
{evergreen}

[오늘 수집된 트렌드(참고용, 일시적 유행에만 기대지 말 것)]
{signals}

규칙:
- 이미 만든 도구와 기능이 겹치면 안 된다.
- 한 페이지 안에서 브라우저만으로 완결되어야 한다.
- 금지 주제: {banned}
- demand(검색 수요 지속성), competition_gap(기존 결과의 빈틈), feasibility(정확히 테스트 가능한 정도)를 1~10으로 매긴다.

JSON 출력:
{{"candidates":[{{"slug":"영문-소문자-하이픈","title":"한국어 도구 이름","target_query":"사람들이 실제로 검색할 한국어 문구","why":"한 문장","demand":0,"competition_gap":0,"feasibility":0}}]}}
