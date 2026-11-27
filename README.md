# Autonomous Luca

사람 검수 없이 한국어 생활 유틸리티(계산기·변환기·체크리스트)를 기획·제작·공개·개선하는 자율 에이전트입니다. 사람이 하던 검수는 자동 게이트가 대신합니다. 비용은 Gemini API 무료 티어, GitHub Actions(공개 레포 무료), Cloudflare Pages 무료 플랜 기준 0원입니다.

## 한 사이클

1. **수집** 구글 트렌드 KR RSS, 위키미디어 조회수 API, HN API. 막혀도 계속 진행
2. **기획** Flash-Lite가 후보 3개를 점수화. 중복·금지 주제·잘못된 slug는 코드가 걸러냄
3. **명세** 입력·출력 id, 계산 규칙, 테스트 케이스를 코드보다 먼저 작성
4. **교차 검증** 같은 규칙으로 따로 다시 계산시켜 답이 일치하는 케이스만 남김
5. **구현** Flash가 도구 본문만 작성. 페이지 틀·광고 슬롯·AI 고지는 템플릿이 고정
6. **게이트** 하나라도 탈락하면 피드백과 함께 최대 2회 재작성, 그래도 탈락이면 `state/quarantine/`에 격리
7. **공개** `site/`에 쓰고 목록·sitemap 갱신, 워크플로가 커밋·푸시 → Cloudflare Pages 자동 배포

| 게이트 | 검사 |
| --- | --- |
| G1 정적 | 네트워크·eval·쿠키 등 금지 코드, 외부 링크·스크립트, 명세 id 존재, 200KB |
| G2 동작 | 실제 Chromium(375px)에서 테스트 케이스 입력 → 출력 비교, 콘솔 에러 0, 가로 스크롤 없음, 외부 요청 전면 차단 |
| G3 검색·접근성 | 제목·설명 길이, h1, 라벨, 본문 분량, FAQ 등 100점 중 90점 |
| G4 독립 채점 | 코드를 쓰지 않은 Gemma가 쓸모·정확성·고유성·명료성 채점, 평균 7 이상 |
| G5 정책 | 금지 주제, 개인정보 입력, AI 생성 고지, 개인정보처리방침, 광고 슬롯 |
| G6 발행량 | 신규 도구 주 2개 이하(scaled content abuse 방지) |

안전장치
- **킬 스위치** 3회 연속 실패 시 신규 제작 중단, 기존 도구 개선만
- **헬스체크** 매일 공개 페이지를 G1·G2·G3·G5로 재검사, 탈락 시 통과하는 이전 커밋으로 롤백, 없으면 비공개
- **변경 범위 제한** 워크플로는 `site/`, `state/` 밖 변경이 생기면 커밋하지 않고 실패
- **자기 테스트** 매 실행 전 `pytest`로 게이트가 정상인지 확인. 게이트가 고장 나면 아무것도 공개하지 않음
- **쿼터 예산** `config.yaml`의 일일 상한 도달 시 사이클 건너뜀(실패로 세지 않음). 모델이 단종(404)되면 다음 모델로 자동 대체

## 처음 한 번만 할 일

1. 이 레포를 **공개(Public)** 로 둡니다. 공개 레포는 GitHub Actions 기본 러너가 무료입니다.
2. Settings › Secrets and variables › Actions › New repository secret: 이름 `GEMINI_API_KEY`, 값은 Google AI Studio 키.
3. Cloudflare 대시보드 › Workers & Pages › Create › Pages › Connect to Git → 이 레포 선택. Build command는 비우고, Build output directory는 `site`.
4. 배포 주소가 `https://autonomous-luca.pages.dev`와 다르면 `config.yaml`의 `site.base_url`을 바꿉니다.
5. Actions 탭에서 `luca-cycle`을 한 번 수동 실행(Run workflow)해 동작을 확인합니다.

이후에는 매일 09:07, 21:07(KST)에 제작 사이클, 03:37에 헬스체크가 돕니다.

## 수익화 연결(트래픽이 생긴 뒤)

카카오 애드핏 또는 애드센스 승인 후 `config.yaml`의 `ads`에 단위 ID만 넣으면 다음 사이클부터 모든 페이지 광고 슬롯에 반영됩니다. 기존 페이지도 반영하려면 헬스체크 대신 개선 사이클이 다시 렌더링할 때 적용됩니다.

## 확인할 곳

- `state/journal.md` 사이클별 판단과 결과
- `state/memory.json` 도구 목록, 점수, 모드
- `state/quarantine/` 탈락한 시도와 원인

## 로컬 테스트

```
pip install -r requirements.txt
python -m playwright install chromium
python -m pytest -q tests
```

## 알려진 한계

- Gemini 무료 한도는 구글이 공개하지 않으며 수시로 바뀝니다(2026-10 측정: Flash 하루 20회, Flash-Lite 500회). 상한은 `config.yaml`에서 조정합니다.
- 무료 티어 입력은 구글 제품 개선에 쓰일 수 있습니다. 개인정보나 업무 정보를 프롬프트에 넣지 않습니다.
- 자동 게이트는 "아무도 찾지 않는 도구"를 걸러내지 못합니다. 방문 데이터 연동은 다음 단계 과제입니다.
- 공개 레포는 60일간 활동이 없으면 예약 실행이 멈출 수 있습니다(추정). 매 사이클 커밋이 활동으로 잡히지만, 멈추면 Actions 탭에서 Enable을 한 번 누르면 됩니다.
