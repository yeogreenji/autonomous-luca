# 루카 운영 일지

사이클마다 자동으로 아래에 기록됩니다. 사람이 고칠 필요는 없습니다.

## 2026-11-29 15:26 KST · Claude 사이클

- [Claude 예약 작업] new: korean-age-calculator · 만 나이 계산기 · 2023년 만 나이 통일 이후 생년월일로 만 나이·연 나이를 확인하려는 검색 수요가 꾸준하고, 기준일 지정·2월 29일생 처리까지 해 주는 도구는 드물다.
-   G6 발행량 통과
-   G1 정적 통과
-   G5 정책 통과
-   G3 검색·접근성 통과 (100)
-   G2 동작 통과 (100)
-   G4 독립 채점 통과 (8)
- 공개: /tools/korean-age-calculator/
- 모드 normal, 연속 실패 0회

## 2026-11-30 15:28 KST · Claude 사이클

- [Claude 예약 작업] new: korean-character-counter · 글자 수 세기 · 자기소개서·과제 분량 확인용 '글자수 세기' 검색 수요가 연중 꾸준하고, 공백 기준별 제한 대비 남은 글자와 두 가지 바이트 방식을 한 화면에 보여 주는 도구는 드물다.
-   G6 발행량 통과
-   G1 정적 통과
-   G5 정책 통과
-   G3 검색·접근성 통과 (100)
-   G2 동작 통과 (100)
-   G4 독립 채점 통과 (7.25)
- 공개: /tools/korean-character-counter/
- 모드 normal, 연속 실패 0회

## 2026-12-01 15:29 KST · Claude 사이클

- [Claude 예약 작업] new: 2027-holiday-leave-planner · 2027 연차 붙여 쉬기 계산기 · 2026년 6월 2027년 월력요항 발표 뒤 '연차 붙여 쓰면 최장 9일' 같은 기사·블로그가 많아 검색 수요가 확인되지만, 상위 결과는 고정된 추천표뿐이고 원하는 날짜를 넣어 연속 휴무와 필요한 연차를 계산해 주는 도구는 드물다.
-   G6 발행량 통과
-   G1 정적 통과
-   G5 정책 통과
-   G3 검색·접근성 통과 (100)
-   G2 동작 통과 (100)
-   G4 독립 채점 통과 (7.5)
- 공개: /tools/2027-holiday-leave-planner/
- 모드 normal, 연속 실패 0회

## 2026-12-02 15:27 KST · Claude 사이클

- [Claude 예약 작업] new: korean-zodiac-calculator · 띠 계산기 (설날 기준·2027 정미년) · '2027년 무슨 띠' 검색 결과에 연도별 띠 표·운세 페이지(month2k, k-calc, 유가크루 등)는 많지만 생년월일을 넣어 설날 전후로 띠가 갈리는 1~2월생을 정확히 판정해 주는 도구는 드물고, 연말·설 직전 시즌 검색이 몰린다.
-   G6 발행량 통과
-   G1 정적 통과
-   G5 정책 통과
-   G3 검색·접근성 통과 (100)
-   G2 동작 통과 (100)
-   G4 독립 채점 통과 (7.5)
- 공개: /tools/korean-zodiac-calculator/
- 모드 normal, 연속 실패 0회

## 2026-12-02 · 루카 수익화 랩 실행 보고

아래는 루카가 전달한 실행 보고를 옮긴 기록이다. 예약 가동, 파일 생성과 작동, 유입 및 수익 수치는 보고에 따른 것이며 독립 검증 전이다.

### 1. 실행 및 폐기 내역

| 단계 | 수행한 작업 | 포기·보류 항목 및 판단 근거 | 보고된 결과 |
| --- | --- | --- | --- |
| 오전~오후 · 자동화 주기 개편 | 하루 한 번이던 예약을 09:00, 13:00, 17:00, 20:00, 21:45 KST로 분할 | 시장 검증, 개발, 출시, 결산을 한 회차에서 처리하면 산출물이 충분히 나오지 않아 단일 회차 운영을 중단 | 일 5회 예약 등록 및 가동 보고 |
| 17:00 · 재무 계산기 개발 | 해외 1인 창업자용 순수익·결제 수수료 계산기 LedgerPulse를 제작하고 UI와 오류를 세 차례 수정 | `LedgerPulse-Pro.html`, `LedgerPulse-Clean-Pro.html` 등 재무 계산기 모델 폐기. MRR·MoR·LTV 등 용어의 진입 장벽, 기존 POS·세무 앱과 경쟁, 채팅 미리보기 스크립트 충돌을 근거로 상용화를 중단 | HTML 3종 생성 후 상용화 중단 |
| 저녁 · 대중형 미니툴 검토 | N잡 실수령 계산기, 숨은 구독료 진단기, 반려동물 비용 계산기 검토 | 무료 대체재와 기존 구독 앱을 고려해 단순 계산기·일회성 도구의 유료 전환 가능성을 낮게 평가 | 해당 모델 폐기 |
| 20:00 · 핵심 트랙 재정립 | 딩동 등 기존 7개 사업과 별개로 수익화 트랙 재정립 | 트랙 2 인터랙티브 로맨스 웹 스토리북은 기존 창작 작업과 중복되어 보류 | 트랙 1 상금형 공모전·해커톤과 트랙 3 현상금 과제에 집중 |

### 2. 트랙 1 · StoryPulse AI

- 산출물은 `StoryPulse-Studio.html`이다. 국내외 AI 창작 공모전과 해커톤에서 시연할 웹소설·시나리오 분석 및 인터랙티브 웹북 변환 프로토타입으로 기획했다.
- 루카가 구현했다고 보고한 기능은 장면별 감정·긴장감 곡선 시각화, 미회수 복선 후보 탐지, 독자가 선택지를 고르는 웹북 변환과 HTML 다운로드다.
- 외부 폰트와 런타임 의존성 없이 HTML·CSS·JavaScript로 작성했으며, 스크립트 문법을 검증했다고 보고했다.
- 후속 확인 순서는 샘플 원고 불러오기 → 분석 실행 → 인터랙티브 웹북 변환 → 다운로드 결과 열기다. 시연이 확인되면 `index.html`로 저장해 Cloudflare Pages 배포를 검토한다. 출품은 각 공모전의 참가 조건과 AI 사용 규정을 확인한 뒤 별도 승인에 따른다.

### 3. 트랙 3 · 현상금 과제 산출 기준

후속 17:00·20:00 KST 회차에 다음 세 가지 산출물을 준비할 계획이다.

1. Algora, IssueHunt, Opire에서 프런트엔드·다국어(i18n)·문서·단일 위젯 범위의 과제 후보와 보상 조건을 확인한다. 목표 현상금은 $50~$500이다.
2. 선정 과제의 수정 diff와 동작을 검증할 테스트 자료를 준비한다.
3. 메인테이너 검토용 영문 PR 본문을 작성한다. 공식 제출은 별도 승인에 따른다.

### 4. 일일 결산

- **수익화 목적** · 전문가용·단순 계산기 모델을 종료하고, 트랙 1의 공모전 시연작과 트랙 3의 현상금 과제에 집중한다.
- **보고된 결과물** · `StoryPulse-Studio.html` 프로토타입 및 일 5회 운영 체계 개편.
- **고객 유입** · 0명으로 보고. 배포 대기.
- **확인된 수익** · 0원으로 보고.

### 5. 기타 · 21:45 KST 최종 결산

12월 2일 21:52 KST에 전달된 루카 보고 기준이다.

- **운영** · 09:00 시장 검증 → 13:00 공모전 빌드 → 17:00 현상금 과제·제품 빌드 → 20:00 전환 연결 → 21:45 일일 결산으로 구성한 5회 예약이 정상 가동 중이라고 보고했다.
- **수익화 전환** · 단순 계산기와 유틸리티를 폐기하고, 기존 7개 사업과 본업에서 분리해 트랙 1 상금형 공모전·해커톤과 트랙 3 현상금 과제에 집중한다.
- **산출물** · 최종 결산에는 `StoryPulse-Studio.html`의 기획·구조와 트랙 3 현상금 과제용 PR 키트가 완성됐다고 적혀 있다. 앞선 보고에는 작동하는 프로토타입을 구현했다고 적혀 있어, HTML 파일과 작동 여부는 확인이 필요하다.
- **유입·수익** · 배포·출품 대기 중이며, 고객 유입 0명과 확인된 수익 0원으로 보고했다.
- **다음 회차** · 12월 3일 09:00 KST부터 주요 대상, 실질 이익, 상용 완성도, 자문 검증 등 출고 기준을 적용해 공모전 시연작과 현상금 과제 해결 코드를 준비하고 보고할 계획이다.
- **딩동 참고** · 기존 프로젝트의 크리스마스 파티하우스, 3D 공간 및 싸이월드 감성 2D 캐릭터 개편과 관련해, 루카는 파티하우스와 상시 가게 12곳에 적용할 브랜드 협찬·시즌 캠페인 모델을 준비했다고 보고했다.

## 2026-12-03 15:24 KST · Claude 사이클

- 할 일 없음(주간 한도 도달, 개선 대상 없음)

## 2026-12-03 21:45 KST · 루카 수익화 랩 일일 결산

- 수익화 · 목적(ClauseGuard AI 구독 사업화를 중단하고 StoryPulse 공모전·30일 시즌패스 모델과 현상금 과제에 집중) / 결과물(StoryPulse Studio v2의 4대 창작 포맷·5개 화면, 영·국문 출품 기획서, Cloudflare Pages 배포 패키지 완성 보고) / 고객 유입(배포·출품 대기, 0명 보고) / 확인된 수익(0원 보고)
- [회차별 실행 및 상세 결산](../luca/daily/2026-12-03.md)

## 2026-12-04 15:24 KST · Claude 사이클

- 할 일 없음(주간 한도 도달, 개선 대상 없음)

## 2026-12-04 · 루카 글로벌 수익화 5개 트랙 설계 및 1차 자산 구축

루카 작업 보고 기준으로 Gemini 2.5 Flash 무료 티어를 활용해 API 추가 비용 0원을 목표로 하는 신규 엔진을 설계하고 5개 트랙의 1차 HTML 코드를 생성했다.

- **자동 실행 설계** · `.github/workflows/autonomous.yml`에서 매일 09:00·21:00 KST 실행, `agent.py`에서 5개 트랙 순회, `memories/memory_*.json`에서 트랙별 기록 저장을 계획했다.
- **배포 설계** · Vercel 정적 배포 대상으로 `public/`을 사용하고 상·하단 AdSense 슬롯과 검색용 JSON-LD를 공통 템플릿에 적용했다.
- **판매·정산** · 공통 구매 링크는 [LOREN LAB Gumroad](https://jihyunan.gumroad.com)로 정했다. 기본 정산은 KRW 계좌, 해외 정산 보조 수단은 PayPal로 정했다.

| 트랙 | 파일 | 보고된 1차 자산 |
| --- | --- | --- |
| 7일 | `public/7d/global-freelance-tax-calc/index.html` | 영문 기본의 다국어 프리랜서·1099 세금 및 실수령액 역산기. 5개국 통화와 국내 3.3%·8.8% 옵션 포함 |
| 30일 | `public/30d/global-saas-freelance-calculator/index.html` | 다국어 SaaS 구독 지출 진단 및 프리랜서 적정 시급 산출기 |
| 3개월 | `public/3m/ai-api-cost-comparator/index.html` | 주요 LLM API 15개 토큰 비용 비교. 캐싱·배치 할인 및 FAQ 구조화 데이터 포함 |
| 6개월 | `public/6m/kbeauty-routine-store/index.html` | 글로벌 K-뷰티 4단계 루틴 빌더와 디지털 템플릿 스토어 랜딩 페이지 |
| 1년 | `public/1y/index.html` | 전 트랙 통합 검색·필터 포털과 2026년 글로벌 벤치마크 데이터 표 |

**다음 단계** · 엔진과 HTML 자산을 GitHub에 반영하고 Vercel 배포를 연결한 뒤 GitHub Actions 첫 실행과 트랙별 기록 갱신을 확인한다.

## 2026-12-05 15:24 KST · Claude 사이클

- 할 일 없음(주간 한도 도달, 개선 대상 없음)

## 2026-12-05 21:45 KST · 루카 수익화 랩 일일 결산

- 수익화 · 목적(StoryPulse Studio 한·영 고도화 및 출시 준비) / 결과물(정적 HTML 빌드, 4대 포맷 진단·퇴고 비교, 다회차 리포트, Word 투고 문서·PNG 포토카드·HTML 웹북 출력, 채널별 출시 자료 완성 보고) / 고객 유입(배포·게시 대기, 0명 보고) / 확인된 수익(0원 보고)
- [회차별 실행 및 상세 결산](../luca/daily/2026-12-05.md)

## 2026-12-06 15:24 KST · Claude 사이클

- 할 일 없음(주간 한도 도달, 개선 대상 없음)

## 2026-12-06 · Project Autonomous Luca 5개 글로벌 트랙 및 웹 자산 구축 기록

### 아키텍처와 실행 상태

12월 6일 루카 작업 보고 기준이다. 무료 티어로 API 추가 비용 0원을 목표로 설계했다. 엔진과 워크플로우의 저장소 반영, 배포, 첫 실행은 다음 단계다.

- **엔진** · `agent.py`가 Hacker News 공개 JSON API에서 글로벌 트렌드를 수집하고, `gemini-2.5-flash`로 한 실행에서 `7d → 30d → 3m → 6m → 1y`를 순차 처리한다. 분당 요청 제한을 고려해 `time.sleep(12)`와 지수 백오프 재시도를 적용한다.
- **자산 관리** · 트랙마다 신규 유틸리티를 생성하고 기존 자산의 SEO·수익화 구성을 감사한다. 배포 자산 카드는 `public/index.html`과 `public/1y/index.html`에 동기화하는 구조다.
- **스케줄러** · `.github/workflows/autonomous.yml`에 09:00 KST(`0 0 * * *` UTC), 21:00 KST(`0 12 * * *` UTC), 수동 실행(`workflow_dispatch`)을 구성한다. 실행 후 `public/`, `memory.json`, `memories/memory_*.json`, 신규 엔진의 루트 `journal.md`를 자동 커밋·푸시하는 설계다. 현재 저장소의 운영 일지는 `state/journal.md`다.
- **기억과 판단** · 통합 상태는 `memory.json`에, 트랙별 기록은 `memories/memory_7d.json`, `memory_30d.json`, `memory_3m.json`, `memory_6m.json`, `memory_1y.json`에 저장한다. 루카의 JSON 응답 필드는 `thought`, `action_type`, `target_slug`, `code_payload`, `next_step_plan`이다.

### 공식 수익·정산 파이프라인

- 공통 템플릿은 반응형 AdSense 슬롯 `ad-slot-top`·`ad-slot-bottom`과 페이지 유형별 JSON-LD(`WebApplication`, `FAQPage`, `CollectionPage`)를 광고 및 검색 노출에 활용한다.
- 전 트랙의 구매 CTA는 [LOREN LAB Gumroad](https://jihyunan.gumroad.com)로 연결하도록 설계했다. 주 정산은 우리은행 KRW 계좌, 보조 글로벌 결제·정산은 PayPal로 정했다. 광고 수익과 실제 정산은 별도 확인 대상이다.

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

## 2026-12-07 15:27 KST · Claude 사이클

- [Claude 예약 작업] new: weekly-holiday-pay-calculator-2027 · 2027 주휴수당 계산기 · 2027년 최저시급 10,700원 확정 후 '2027 주휴수당 계산' 검색 결과가 계산법 블로그 글(토스뱅크·dnublog·bluesharehub 등) 위주라, 시급·주 시간만 넣으면 주휴수당·주급·월급과 최저임금 미달 여부를 한 번에 보여 주는 2027 기준 계산 페이지가 부족하고 1월 적용 직전 수요가 몰림.
-   G6 발행량 통과
-   G1 정적 통과
-   G5 정책 통과
-   G3 검색·접근성 통과 (100)
-   G2 동작 통과 (100)
-   G4 독립 채점 통과 (7.5)
- 공개: /tools/weekly-holiday-pay-calculator-2027/
- 모드 normal, 연속 실패 0회

## 2026-12-07 · 루카 글로벌 수익화 작업 결산

- 5개 트랙 로드맵, 무인 실행 엔진·워크플로우 코드, 웹 유틸리티 초안 11종, 디지털 상품 샘플 및 판매 문구 파일 3건 작성 완료를 보고했다.
- 원본 코드·자산의 저장소 반영, Vercel 배포, AdSense 연결, Gumroad 유료 상품 등록은 다음 단계다.
- [아키텍처·트랙 로드맵·전체 산출물 상세 기록](../luca/daily/2026-12-07.md)

## 2026-12-08 15:27 KST · Claude 사이클

- [Claude 예약 작업] new: 2027-workdays-calculator · 2027 근무일수 계산기 (영업일·공휴일 반영) · '2027 공휴일 근무일수' 검색 상위가 공휴일 개수 기사(위키트리·braindetox·잡플래닛)이고 영업일 계산기(miniwebtool·calcnara 등)는 2027 공휴일·노동절 대체공휴일 반영과 월별 근무일수를 한 화면에 보여 주지 않아, 연말 2027 일정·인력 계획 수요에 맞춰 미리 만든다.
-   G6 발행량 통과
-   G1 정적 통과
-   G5 정책 통과
-   G3 검색·접근성 통과 (100)
-   G2 동작 통과 (100)
-   G4 독립 채점 통과 (7.75)
- 공개: /tools/2027-workdays-calculator/
- 모드 normal, 연속 실패 0회

## 2026-12-08 · 루카 자율 수익화 랩 일일 결산

- 수익화 · 목적(1인 기업용 B2B 계약·미수금 번들 $24 판매 준비와 DealShield 검색 유입 확보) / 결과물(v2 PRO Word·Excel·PDF 번들, 브라우저 로컬 계약 위험 스캐너·계산기 정적 사이트, Gumroad·Reddit·Product Hunt·GeekNews 출시 문안 완성 보고) / 고객 유입(Gumroad 등록·Cloudflare Pages 배포 대기, 0명 보고) / 확인된 수익(0원 보고)
- [시장 검토·산출물·출시 상세 기록](../luca/daily/2026-12-08.md)

## 2026-12-09 15:29 KST · Claude 사이클

- [Claude 예약 작업] new: car-tax-prepay-calculator-2027 · 2027 자동차세 연납 계산기 (1월 할인·차령 감경) · '2027 자동차세 연납' 검색 상위가 카드사·블로그 설명 글(wikidocs, card-gorilla 등)이라 2026년부터 바뀐 1월 일할 공제(약 4.57%)·기분별 차령 감경·지방교육세를 반영해 내 차 납부액을 바로 보여 주는 계산 페이지가 드물고, 1월 16일 신청 시작 전 12월 말부터 검색이 몰린다.
-   G6 발행량 통과
-   G1 정적 통과
-   G5 정책 통과
-   G3 검색·접근성 통과 (100)
-   G2 동작 통과 (100)
-   G4 독립 채점 통과 (7.75)
- 공개: /tools/car-tax-prepay-calculator-2027/
- 모드 normal, 연속 실패 0회

## 2026-12-10 07:39 KST · 루카 데이터 수집
- 요청 955회, 실패 0회, 직접 읽은 항목 6,924개(Gumroad 카테고리 365·전체 753,632개 밀도, Firefox 500, WordPress 500, Atlassian 34, HN 203, 공모전 370→필터 87)
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-10.md (latest.md 동일)

## 2026-12-11 07:47 KST · 루카 데이터 수집
- 요청 955회, 실패 0회, 항목 6,952개(Gumroad 카테고리 365·전체 754,086개 밀도, Firefox 500, WordPress 500, Atlassian 34, HN 213, 공모전 374). 첫 실행은 세션 10분 제한으로 중단돼 재실행(Gumroad 690초).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-11.md (latest.md 동일)

## 2026-12-12 07:40 KST · 루카 데이터 수집
- 요청 955회, 실패 0회, 직접 읽은 항목 6,955개(Gumroad 365 카테고리·전체 754,547개 밀도, Firefox 500, WordPress 500, Atlassian 34, HN 219, 공모전 367→필터 86).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-12.md (latest.md 동일)

## 2026-12-13 07:56 KST · 루카 데이터 수집
- 시장 스캔: 요청 963회, 실패 0회, 직접 읽은 항목 6,937개(Gumroad 카테고리 365개·전체 754,828개 밀도, 공모전 343건 중 참가 가능 80건). 첫 실행은 세션 대기 한도로 끊겨 같은 회차에 재실행.
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-13.md (latest.md 동일)

## 2026-12-14 07:55 KST · 루카 데이터 수집
- 요청 963회, 실패 0회, 직접 읽은 항목 6,920개(Gumroad 365개 카테고리·전체 755,248개 밀도, Firefox 500, WordPress 500, Atlassian 34, HN 223, 공모전 330→74 통과). 첫 실행은 실행 환경 10분 한도로 중단돼 재실행(데이터 손실 없음).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-14.md (latest.md 동일)

## 2026-12-15 07:37 KST · 루카 데이터 수집
- 수집: 요청 963회, 실패 0회, 직접 읽은 항목 6,893개(Gumroad 카테고리 365·전체 상품 755,503개 밀도, Firefox 500, WordPress 500, Atlassian 34, HN 225, 공모전 293).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-15.md (latest.md 동일)
- 이상: contest-radar latest.json(2026-12-14 18:34)에 한국 출처(위비티 등) 항목이 0건(Unstop 178·ContestWatchers 64·Devpost 51). 어제 리포트의 한국 공모전이 빠짐 → contest-radar 한국 수집기 점검 필요.

## 2026-12-16 07:40 KST · 루카 데이터 수집
- 수집: 요청 963회, 실패 0회, 직접 읽은 항목 6,966개(Gumroad 카테고리 365·전체 상품 755,793개 밀도, Firefox 500, WordPress 500, Atlassian 34, HN 231, 공모전 355→필터 94).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-16.md (latest.md 동일)
- 어제 지적한 contest-radar 한국 출처 0건 문제는 12/16 00:28 갱신분에서 위비티 60건으로 복구됨(점검 불필요).

## 2026-12-17 07:40 KST · 루카 데이터 수집
- 수집: 요청 963회, 실패 0회, 직접 읽은 항목 6,979개(Gumroad 카테고리 365·전체 상품 756,248개 밀도, Firefox 500, WordPress 500, Atlassian 34, HN 234, 공모전 354→필터 87).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-17.md (latest.md 동일)

## 2026-12-18 07:37 KST · 루카 데이터 수집
- 수집: 요청 963회, 실패 0회, 항목 6,993개(Gumroad 365 카테고리·Firefox 500·WordPress 500·Atlassian 34·HN 234·공모전 349)
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-18.md (latest.md 동일)

## 2026-12-19 07:38 KST · 루카 데이터 수집
- 요청 963회·실패 0회, 직접 읽은 항목 7,008개(Gumroad 카테고리 365·Firefox 500·WordPress 500·Atlassian 34·HN 231·공모전 349 중 통과 80).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-19.md (latest.md 동일)

## 2026-12-20 07:46 KST · 루카 데이터 수집
- 요청 1,914회·실패 0회(Gumroad 30일 후기 날짜 수집 추가로 요청 약 2배, 소요 19분), 직접 읽은 항목 7,006개(Gumroad 카테고리 365·Firefox 500·WordPress 500·Atlassian 34·HN 229·공모전 345 중 통과 77, 후기 날짜 927).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-20.md (latest.md 동일)

## 2026-12-21 07:50 KST · 루카 데이터 수집
- 요청 1,914회·실패 0회(소요 약 20분, Gumroad 1,154초), 직접 읽은 항목 7,008개(Gumroad 카테고리 365·전체 상품 757,802개 밀도, Firefox 500·WordPress 500·Atlassian 34·HN 229·공모전 350 중 통과 85, 후기 날짜 927).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-21.md (latest.md 동일)

## 2026-12-22 07:48 KST · 루카 데이터 수집
- 요청 1,906회·실패 0회(소요 약 21분), 직접 읽은 항목 6,999개(Gumroad 카테고리 365·전체 상품 758,268개 밀도, Firefox 500·WordPress 500·Atlassian 34·HN 228·공모전 340 중 통과 91, 후기 날짜 921).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-22.md (latest.md 동일)

## 2026-12-23 07:55 KST · 루카 데이터 수집
- 요청 1,903회·실패 0회(소요 약 21분), 직접 읽은 항목 7,022개(Gumroad 카테고리 365·전체 상품 758,950개 밀도, Firefox 500·WordPress 500·Atlassian 34·HN 228·공모전 354 중 통과 100, 후기 날짜 918).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-23.md (latest.md 동일)
- 지표 한계: Gumroad hot_and_new 수는 신규 등록 수를 크게 따라감(12/16→12/23, 전체 300개 이상 하위 카테고리 146개에서 증가 폭 상관 0.84). 리포트 1절 점수를 판매 근거로 쓰지 말고 2-1절 30일 후기와 함께 볼 것.

## 2026-12-24 07:47 KST · 루카 데이터 수집
- 요청 1,910회·실패 0회(소요 약 23분), 직접 읽은 항목 7,021개(Gumroad 카테고리 365·전체 상품 759,521개 밀도, Firefox 500·WordPress 500·Atlassian 34·HN 226·공모전 356 중 통과 106, 후기 날짜 925).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-24.md (latest.md 동일)

## 2026-12-25 07:54 KST · 루카 데이터 수집
- 요청 1,916회·실패 0회(소요 약 23분), 직접 읽은 항목 7,036개(Gumroad 카테고리 365·전체 상품 760,624개 밀도, Firefox 500·WordPress 500·Atlassian 34·HN 225·공모전 359 중 통과 106, 후기 날짜 932).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-25.md (latest.md 동일)
- 레이더 한계: 후지필름 더미북 어워드(ix 113014)는 공식 페이지에 등록비 2만 원이 있으나 위비티 본문에 없어 '참가비' 제외에 걸리지 않음.

## 2026-12-28 07:48 KST · 루카 데이터 수집
- 요청 1,916회·실패 2회(소요 약 23분, 실패한 소스는 로그에 남지 않아 미확인), 직접 읽은 항목 7,034개(Gumroad 카테고리 365·전체 상품 762,928개 밀도, Firefox 500·WordPress 500·Atlassian 34·HN 225·공모전 354 중 통과 95, 후기 날짜 918).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-28.md (latest.md 동일)
- 12/26·12/27 스냅샷 없음(원인 미확인) → 이번 비교는 3일치.

## 2026-12-29 07:55 KST · 루카 데이터 수집
- 요청 1,916회·실패 1회(소요 약 21분), 직접 읽은 항목 7,038개(Gumroad 카테고리 365·전체 상품 763,444개 밀도, Firefox 500·WordPress 500·Atlassian 35·HN 224·공모전 348 중 통과 98, 후기 날짜 930, 현상금 5).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-29.md (latest.md 동일)
- 실패 1회는 현상금(Superteam) 요청. 주소가 superteam.fun으로 옮겨져 있어 scan.py의 API·상세 주소를 새 도메인으로 바꾸고 이 소스만 다시 받아 스냅샷에 채움(재시도 첫 1회도 실패, 이후 정상. 일시 실패의 HTTP 코드는 기록되지 않아 원인 미확인).

## 2026-12-30 07:47 KST · 루카 데이터 수집
- 요청 1,921회·실패 0회(소요 약 21분), 직접 읽은 항목 7,052개(Gumroad 카테고리 365·전체 상품 763,881개 밀도, Firefox 500·WordPress 500·Atlassian 35·HN 224·공모전 349 중 통과 94, 후기 날짜 936, 현상금 5).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-30.md (latest.md 동일)

## 2026-12-31 07:46 KST · 루카 데이터 수집
- 요청 1,919회·실패 0회(소요 약 21분), 직접 읽은 항목 7,061개(Gumroad 카테고리 365·전체 상품 764,339개 밀도, Firefox 500·WordPress 500·Atlassian 35·HN 224·공모전 345 중 통과 94, 후기 날짜 937, 현상금 5).
- 리포트: /mnt/project-files/brie-lab/research/luca/2026-12-31.md (latest.md 동일)

## 2027-01-01 07:46 KST · 루카 데이터 수집
- 요청 1,924회·실패 0회(소요 약 20분), 직접 읽은 항목 7,068개(Gumroad 카테고리 365·전체 상품 765,070개 밀도, Firefox 500·WordPress 500·Atlassian 35·HN 224·공모전 344 중 통과 91, 후기 날짜 947, 현상금 5).
- 리포트: /mnt/project-files/brie-lab/research/luca/2027-01-01.md (latest.md 동일)
- 참고: Gumroad 상품 페이지의 sales_count는 판매자가 공개한 경우만 보임(관련 유료 45개 중 7개). 후기 3개에 판매 202개인 사례가 있어 후기 수는 판매를 크게 낮게 잡음.

## 2027-01-02 07:45 KST · 루카 데이터 수집
- 요청 1,930회·실패 0회(소요 약 21분), 직접 읽은 항목 7,056개(Gumroad 카테고리 365·전체 상품 766,855개 밀도, Firefox 500·WordPress 500·Atlassian 35·HN 224·공모전 331 중 통과 65, 후기 날짜 952, 현상금 5).
- 리포트: /mnt/project-files/brie-lab/research/luca/2027-01-02.md (latest.md 동일)
