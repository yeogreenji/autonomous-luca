구글시트에서 "입금확인"으로 바꾸는 순간 휴대폰으로 알림이 오게 만드는 방법입니다. 코드는 30줄 정도이고, 서버 없이 구글 Apps Script만 씁니다.

처음 해 보면 거의 다 같은 곳에서 막혀서, 그 부분을 먼저 적어 둡니다.

## 막히는 곳: onEdit에서는 알림이 안 나간다

시트 수정 때 실행되는 `onEdit(e)`는 **단순 트리거**라서 권한이 필요한 서비스를 못 씁니다. 외부로 요청을 보내는 `UrlFetchApp`도 여기에 들어갑니다. 그래서 `onEdit` 안에서 텔레그램 API를 부르면 오류 없이 조용히 아무 일도 안 일어나는 것처럼 보입니다.

해결은 함수 이름을 `onEdit`이 아닌 다른 이름으로 짓고, **설치형 트리거**로 연결하는 것입니다. 아래 3단계에 있습니다.

## 1. 봇 만들고 chat_id 알아내기

1. 텔레그램에서 `@BotFather`에게 `/newbot` → 이름 입력 → 봇 토큰을 받습니다.
2. 만든 봇에게 아무 메시지나 한 번 보냅니다.
3. 브라우저에서 `https://api.telegram.org/bot<봇토큰>/getUpdates` 를 열면 `"chat":{"id":123456789` 가 보입니다. 이 숫자가 chat_id입니다.

토큰은 비밀번호와 같습니다. 시트를 공유할 때 코드에 그대로 두지 말고 아래처럼 스크립트 속성에 넣는 게 안전합니다.

## 2. 코드

시트에서 확장 프로그램 → Apps Script를 열고 붙여 넣습니다.

```javascript
// 프로젝트 설정 → 스크립트 속성에 TG_TOKEN, TG_CHAT_ID 추가
const props = PropertiesService.getScriptProperties();

function sendTelegram(text) {
  const token = props.getProperty('TG_TOKEN');
  const chatId = props.getProperty('TG_CHAT_ID');
  UrlFetchApp.fetch('https://api.telegram.org/bot' + token + '/sendMessage', {
    method: 'post',
    contentType: 'application/json',
    payload: JSON.stringify({ chat_id: chatId, text: text }),
  });
}

// 설치형 트리거로 연결할 함수 (이름이 onEdit이면 안 됨)
function notifyOnStatus(e) {
  const sheet = e.range.getSheet();
  if (sheet.getName() !== '주문') return;   // 시트 이름
  if (e.range.getColumn() !== 5) return;     // E열 = 상태
  if (e.value !== '입금확인') return;        // 이 값으로 바뀔 때만

  const row = e.range.getRow();
  const name = sheet.getRange(row, 2).getValue();   // B열 = 이름
  const amount = sheet.getRange(row, 4).getValue(); // D열 = 금액
  sendTelegram('[입금확인] ' + row + '행 ' + name + ' ' + amount + '원');
}
```

## 3. 설치형 트리거 연결

Apps Script 왼쪽 시계 아이콘(트리거) → 트리거 추가 →
- 실행할 함수: `notifyOnStatus`
- 이벤트 소스: 스프레드시트에서
- 이벤트 유형: 수정 시

저장하면 권한 승인 창이 한 번 뜹니다. 승인 후 E열을 "입금확인"으로 바꾸면 몇 초 안에 메시지가 옵니다.

## 알아 둘 점

- **여러 칸을 한 번에 붙여 넣으면** `e.value`가 비어 있어서 알림이 안 갑니다. 붙여 넣기까지 잡으려면 `e.range`의 모든 행을 돌면서 값을 직접 읽어야 합니다.
- 수식 결과가 바뀌는 건 "수정"이 아니라서 트리거가 안 돕니다. 이런 경우는 시간 기반 트리거(예: 10분마다)로 상태를 비교하는 방식으로 바꿔야 합니다.
- 텔레그램 메시지는 한 번에 4,096자까지입니다. 하루 요약을 보낼 때는 나눠서 보내세요.

## 시트 말고 사이트를 감시하고 싶다면

위 방법은 내 시트가 바뀔 때만 동작합니다. 쇼핑몰 가격·재고, 게시판 새 글처럼 **다른 사이트의 변화**를 알림으로 받으려면 주기적으로 페이지를 확인하는 서버가 필요하고, 사이트가 바뀌면 수집 코드도 고쳐야 합니다.

직접 운영하기 번거로우면 크몽에서 설정부터 운영까지 맡아 드립니다: [사이트 새 글·재고·가격 알림봇](https://kmong.com/gig/894048). 시트 반복 작업 자동화는 [엑셀·구글시트 자동화](https://kmong.com/gig/885705)에서 받습니다.
