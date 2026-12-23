# Autonomous Luca

사람 검수 없이 한국어 생활 유틸리티(계산기·변환기·체크리스트)를 기획·제작·공개·개선하는 자율 에이전트입니다. 사람이 하던 검수는 자동 게이트가 대신합니다. 기본 운영은 **Claude 예약 작업**이 매일 한 번 `CLAUDE.md` 지침대로 기획·작성하고 `agent/manual.py`가 게이트·공개·기록을 맡습니다(API 키 불필요). Gemini 경로(`agent/main.py`, `cycle.yml`)는 키를 넣으면 쓸 수 있는 예비 경로입니다. 비용은 GitHub Actions(공개 레포 무료), GitHub Pages 기준 0원입니다. 새 가입 없이 기존 GitHub 계정만 씁니다.

## 한 사이클

1. **수집** 구글 트렌드 KR RSS, 위키미디어 조회수 API, HN API. 막혀도 계속 진행
2. **기획** Flash-Lite가 후보 3개를 점수화. 중복·금지 주제·잘못된 slug는 코드가 걸러냄
3. **명세** 입력·출력 id, 계산 규칙, 테스트 케이스를 코드보다 먼저 작성
4. **교차 검증** 같은 규칙으로 따로 다시 계산시켜 답이 일치하는 케이스만 남김
5. **구현** Flash가 도구 본문만 작성. 페이지 틀·광고 슬롯·AI 고지는 템플릿이 고정
6. **게이트** 하나라도 탈락하면 피드백과 함께 최대 2회 재작성, 그래도 탈락이면 `state/quarantine/`에 격리
7. **공개** `site/`에 쓰고 목록·sitemap 갱신, 워크플로가 커밋·푸시 → `pages.yml`이 GitHub Pages로 자동 배포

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

없습니다. 레포, Pages, 예약 작업 모두 설정돼 있습니다.

사이트 주소: https://yeogreenji.github.io/autonomous-luca/
매일 15:23(KST) Claude 예약 작업이 한 사이클을 돌고, 03:37에 헬스체크가 돕니다.

호스팅 참고: GitHub Pages 약관은 온라인 상거래·SaaS 운영용 무료 호스팅을 금지합니다. 무료 도구에 광고를 붙이는 정도는 흔한 사용이지만 회색 지대입니다(추정). 수익이 커지면 Cloudflare Pages로 옮기고 `config.yaml`의 `base_url`만 바꾸면 됩니다.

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

## 2026-12-04 · 글로벌 수익화 5개 트랙 진행 현황

루카의 신규 트랙 작업 보고를 기준으로 정리했습니다. 위의 기존 운영 구조와 별도로 설계 중인 파이프라인입니다.

| 영역 | 진행 현황 | 다음 확인 |
| --- | --- | --- |
| 자동 실행 | 09:00·21:00 KST 하루 2회 실행과 5개 트랙 순회·기록 구조 설계 | GitHub Actions 첫 실행과 기록 갱신 |
| 1차 웹 자산 | 7일·30일·3개월·6개월·1년 트랙 HTML 코드 생성 보고 | 저장소 반영과 브라우저 동작 점검 |
| 정적 배포 | Vercel용 `public/` 구조, AdSense 슬롯, JSON-LD 템플릿 마련 보고 | Vercel 연결과 페이지 접속 점검 |
| 판매·정산 | [LOREN LAB Gumroad](https://studioyeodan.gumroad.com)를 공통 판매처로 지정 | 배포 후 구매 링크 점검 |

[트랙별 자산과 작업 일지](state/journal.md#2026-12-04--루카-글로벌-수익화-5개-트랙-설계-및-1차-자산-구축)

## 2026-12-06 · 글로벌 5개 트랙 아키텍처와 포트폴리오

### 아키텍처와 실행 상태

12월 6일 루카 작업 보고 기준이다. 무료 티어로 API 추가 비용 0원을 목표로 설계했다. 엔진과 워크플로우의 저장소 반영, 배포, 첫 실행은 다음 단계다.

- **엔진** · `agent.py`가 Hacker News 공개 JSON API에서 글로벌 트렌드를 수집하고, `gemini-2.5-flash`로 한 실행에서 `7d → 30d → 3m → 6m → 1y`를 순차 처리한다. 분당 요청 제한을 고려해 `time.sleep(12)`와 지수 백오프 재시도를 적용한다.
- **자산 관리** · 트랙마다 신규 유틸리티를 생성하고 기존 자산의 SEO·수익화 구성을 감사한다. 배포 자산 카드는 `public/index.html`과 `public/1y/index.html`에 동기화하는 구조다.
- **스케줄러** · `.github/workflows/autonomous.yml`에 09:00 KST(`0 0 * * *` UTC), 21:00 KST(`0 12 * * *` UTC), 수동 실행(`workflow_dispatch`)을 구성한다. 실행 후 `public/`, `memory.json`, `memories/memory_*.json`, 신규 엔진의 루트 `journal.md`를 자동 커밋·푸시하는 설계다. 현재 저장소의 운영 일지는 `state/journal.md`다.
- **기억과 판단** · 통합 상태는 `memory.json`에, 트랙별 기록은 `memories/memory_7d.json`, `memory_30d.json`, `memory_3m.json`, `memory_6m.json`, `memory_1y.json`에 저장한다. 루카의 JSON 응답 필드는 `thought`, `action_type`, `target_slug`, `code_payload`, `next_step_plan`이다.

### 공식 수익·정산 파이프라인

- 공통 템플릿은 반응형 AdSense 슬롯 `ad-slot-top`·`ad-slot-bottom`과 페이지 유형별 JSON-LD(`WebApplication`, `FAQPage`, `CollectionPage`)를 광고 및 검색 노출에 활용한다.
- 전 트랙의 구매 CTA는 [LOREN LAB Gumroad](https://studioyeodan.gumroad.com)로 연결하도록 설계했다. 주 정산은 우리은행 KRW 계좌, 보조 글로벌 결제·정산은 PayPal로 정했다. 광고 수익과 실제 정산은 별도 확인 대상이다.

### 5개 기간별 글로벌 로드맵

| 트랙 | 디렉터리 | 목표 |
| --- | --- | --- |
| 7일 | `public/7d/` | 고단가 CPC를 목표로 금융·세무 계산기 3종을 스프린트 배포하고 내부 링크로 연결 |
| 30일 | `public/30d/` | 4주간 프리랜서·N잡러·구독 사용자·크리에이터용 고체류 유틸리티 6종으로 확장 |
| 3개월 | `public/3m/` | 12주간 금융·세무·AI 클러스터 8종 구축, SEO/GEO 전수 감사, 제휴 및 디지털 상품 구매 경로 결합 |
| 6개월 | `public/6m/` | 26주간 무료 도구에서 유료 템플릿으로 연결하고, 무료 라이트 상품으로 잠재 고객을 확보하며, $39 올인원 번들과 니치 데이터 대시보드 판매 경로 운영 |
| 1년 | `public/1y/` | 52주간 통합 포털과 pSEO 롱테일 페이지 100개 이상 확장, AI 검색용 GEO/AEO 벤치마크 데이터 허브 구축, 3중 수익 구조 정착 |

### 코드 생성 완료로 보고된 웹 자산 11종

| 번호 | 자산 | 보고 경로 | 기능 |
| --- | --- | --- | --- |
| 1 | 루트 진입점 | `public/index.html` | 기본 도메인 접속 시 1년 트랙 글로벌 허브로 연결 |
| 2 | 1년 통합 포털 | `public/1y/index.html` | EN/ES/JA/KO 전환, 실시간 검색, Finance & Tax·AI & SaaS ROI·Freelance & Creator·K-Culture & Global 필터, 2026 글로벌 원천징수·수익 벤치마크 표 |
| 3 | 7일 · 글로벌 프리랜서 세금 | `public/7d/global-freelance-tax-calc/index.html` | 영문·USD 기본, EN/ES/JA/KO와 5개국 통화 지원, 프리랜서·1099 세금 및 역산 |
| 4 | 7일 · 국내 프리랜서 세금 | `public/7d/freelancer-tax-33/index.html` | 3.3% 및 기타소득 8.8% 옵션으로 실수령·희망 수령액 역산 |
| 5 | 7일 · 글로벌 복리·배당 | `public/7d/global-compound-dividend-calc/index.html` | 다국어·다중 통화 복리 및 배당 재투자(DRIP) 시뮬레이션 |
| 6 | 30일 · 국내 프리랜서 실수령 | `public/30d/freelancer-net-income/index.html` | 3.3% 실수령액과 세전 청구액 역산 |
| 7 | 30일 · 구독 지출·시급 | `public/30d/global-saas-freelance-calculator/index.html` | EN/ES/JA/KO·다중 통화, SaaS 구독 누수와 10년 기회비용, 프리랜서 적정 시급 |
| 8 | 3개월 · LLM API 비용 | `public/3m/ai-api-cost-comparator/index.html` | OpenAI·Anthropic·Google Gemini·xAI Grok·DeepSeek 등 주요 LLM 15개 토큰·캐싱·배치 비용 비교, 배치 50% 할인 시나리오, GEO FAQ 스키마 |
| 9 | 3개월 · 글로벌 주식 세금 | `public/3m/global-investor-tax-optimizer/index.html` | 양도·배당 시뮬레이션. 보고된 입력 가정은 미국 장기·단기 구분, 한국 해외주식 기본공제 250만원·손익통산 및 22%, 일본 특정계좌 20.315%·신NISA 비과세다. |
| 10 | 6개월 · K-뷰티 스토어 | `public/6m/kbeauty-routine-store/index.html` | 피부 타입·고민별 4단계 루틴 빌더와 LOREN LAB Gumroad 유료 템플릿 랜딩 페이지 |
| 11 | 초기 복리·배당 프로토타입 | `compound-snowball-calculator/index.html` | 첫 번째 루카 사이클 테스트용 복리·배당 스노우볼 시뮬레이터 |

세율, API 가격·할인 및 벤치마크 수치는 보고된 구현 범위다. 게시 전 해당 국가·서비스의 적용 조건과 기준 시점을 확인한다.

### 다음 실행 단계

1. `agent.py`, `.github/workflows/autonomous.yml`, `memories/` 및 웹 자산 파일을 GitHub에 반영한다.
2. Vercel 정적 배포의 Output Directory를 `public`으로 설정하고 GitHub Secrets의 `GEMINI_API_KEY` 설정 여부를 확인한다.
3. GitHub Actions에서 `Run workflow`로 첫 사이클을 실행하고 실행 로그, 자산 카드 동기화, 상태 파일 갱신 및 자동 커밋을 확인한다.

[전체 운영 일지](state/journal.md)
