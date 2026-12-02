# Autonomous Luca 운영 지침 (Claude 예약 작업용)

이 레포는 사람 개입 없이 한국어 생활 유틸리티(계산기·변환기·체크리스트)를 만들어 GitHub Pages(https://yeogreenji.github.io/autonomous-luca/)에 공개한다. API 키가 없으므로 **Claude 예약 작업이 직접 루카 역할**을 하고, `agent/manual.py`가 게이트·공개·기록을 맡는다. 사람에게 묻지 않는다. 사람에게 할 일을 요청하지 않는다.

## 한 번의 실행 순서

1. 준비: `pip install -q -r requirements.txt` 후 `python -m pytest -q tests`. 테스트가 실패하면 아무것도 공개하지 말고 `python -m agent.manual note "자기 테스트 실패: <요약>"` 후 커밋·푸시하고 끝낸다. 브라우저는 미리 설치돼 있으면 `CHROMIUM_PATH=/opt/pw-browsers/chromium`을 붙이고, 아니면 `python -m playwright install chromium`.
2. 상태 확인: `python -m agent.manual context`. `should_do`를 따른다.
   - `nothing`: `python -m agent.manual note "할 일 없음(주간 한도 도달, 개선 대상 없음)"` → 커밋·푸시 → 끝.
   - `new`: 아래 3~7.
   - `improve`: `improvable` 중 `quality`가 가장 낮은 도구의 `state/tools/<slug>.json`을 읽고, 입력·출력 id와 계산 규칙은 그대로 둔 채 `impl`만 개선(예시 계산 추가, FAQ 보강, 문구, 모바일 배치)한다. `kind`는 `"improve"`. 5~7을 따른다.
3. 기획: `agent/prompts/plan.md` 기준으로 후보 5개를 생각한다. **각 후보의 목표 검색어를 WebSearch로 실제 검색해** (a) 사람들이 그 말로 찾는지(관련 검색 결과·질문 글이 있는지), (b) 상위 결과에 빈틈이 있는지(광고 범벅, 모바일 불편, 기능 부족, 오래된 기준)를 확인하고, 근거를 `why`에 한 문장으로 적는다. 수요 근거가 없는 후보는 버린다. 지금이 어느 시기인지 보고 `config.yaml`의 `seasonal` 중 앞으로 2~6주 안에 검색이 몰릴 주제를 우선한다(검색 노출까지 시간이 걸리므로 미리 만든다). 그다음 하나를 고른다. 기존 도구·`rejected_ideas`와 겹치지 않을 것, `banned_keywords` 주제 금지, 브라우저 안에서 완결될 것, 결과를 숫자·문자열로 정확히 테스트할 수 있을 것.
4. 명세: `agent/prompts/spec.md` 스키마로 spec을 쓴다. 테스트 케이스는 `min_test_cases`+2개 이상, 경계값 포함. **각 기대값은 python으로 직접 계산해 확인한다**(머릿속 계산 금지). 확인 못 한 케이스는 뺀다.
5. 구현: `agent/prompts/build.md`의 필수 조건과 스키마대로 impl을 쓴다. 페이지 틀·광고 슬롯·AI 고지는 템플릿이 넣으므로 쓰지 않는다.
6. 독립 채점: Agent 도구로 **새 서브에이전트**를 띄워, 렌더링된 페이지 텍스트(`python -c "from agent.site import render; import json; w=json.load(open('work.json')); print(render(w['spec'], w['impl']))"`의 결과)와 `agent/prompts/review.md` 기준만 주고 채점 JSON을 받는다. 서브에이전트에게 이 작업을 누가 만들었는지 알리지 않는다. 받은 JSON을 그대로 `review`에 넣는다. 점수를 고치지 않는다.
7. 검사와 공개: work.json을 `/tmp`에 저장하고 `python -m agent.manual check /tmp/work.json`. FAIL이면 지적을 고쳐 다시 check(최대 2회 수정, 수정 후에는 6의 채점도 새로 받는다). 그다음 결과와 상관없이 `python -m agent.manual submit /tmp/work.json` 한 번(통과면 공개, 탈락이면 격리·기록).
8. 커밋·푸시: `git add site state && git commit -m "luca: <slug> <결과>" && git push origin main`. 푸시 충돌 시 `git pull --rebase` 후 재시도(최대 4회). `site/`, `state/` 외 파일은 커밋하지 않는다.

## 금지

- `gates/`, `tests/`, `config.yaml`의 `gates`·`publishing`·`topics` 값을 바꾸지 않는다. 기준이 너무 엄격해 보여도 바꾸지 않고 journal에 기록만 한다.
- 게이트를 건너뛰거나 `submit` 없이 `site/`를 직접 수정하지 않는다.
- 하루에 신규 도구 1개를 넘기지 않는다(주간 한도는 G6가 강제).
- 의료·법률·투자 조언, 도박, 성인, 개인정보 수집 도구를 만들지 않는다.

## 수익화 기록 및 독립 랩 계획 (작업 브랜치)

[ROADMAP.md](ROADMAP.md)의 30·60일 신규 실험은 기존 공개 유틸리티 운영과 분리한다. 오너 승인과 운영 반영 없이 기존 공개 대상·게이트·배포·예약을 변경하지 않는다. 기존 사이클이 실제 완료되면 성공·실패·할 일 없음 등 모든 종료 분기에서 `state/journal.md`의 해당 KST 회차 마지막에 정확히 `- 수익화: (오늘 공개·개선한 도구가 노리는 유입·수익 한 줄, 실제 수익은 확인된 금액만)` 형식으로 한 줄 추가한다. 실제 입금 미확인은 명시하며 광고 심사·조회·예상 매출을 입금으로 세지 않는다. 기존 단계의 기록 명령 실행 뒤, 기존 커밋 전에 같은 회차에 추가하고 날짜별 이관 형식은 보존한다. 공식 출품·결제·신규 계정·외부 계약 등 필수 승인은 우회하지 않는다. 현재 브랜치 문서 반영은 실제 예약 작업에서 적용된 상태와 구분한다.
