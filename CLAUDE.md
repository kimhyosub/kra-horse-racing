# 가치마 (gachima.co.kr) — 작업 안내

한국마사회(KRA) 공개 데이터로 경마를 기록·숫자로 분석해 보여 주는 무료 정보 서비스. 마권 판매·중개 없음.
사용자(주인)는 Java 개발자, 한국어로 대화한다. 화면 문구·글·커밋 메시지 모두 한국어.

## 저장소 구조
- `kra-web/` — Spring Boot 2.7 + Thymeleaf + H2 웹 (Java 8 문법). 서버 포트 8090. 테스트: `mvn -q -B test`
  - `service/` RaceService(경주 화면), HorseCompare(말 비교), BetPicks(승식 추천·할인 Harville·상위 5조합),
    Top3Calib(3착 안 보정), StatsService(검증 리포트), DailyReviewService(일간 총평), HomeService …
  - `resources/guides/*.md` 가이드·주간 총평 글 (front matter: title/summary/order/version/cover/category/date)
  - 테스트 픽스처 `src/test/resources/day-20261115.json`, 주요 흐름 `WebFlowTest`
- `kra-raceday/` — Python. `export_web.py`(웹용 day-*.json 만들기: 말 비교 cmp, 거리 환산 DistConv, 전개 lead …),
  `horse_extra.py`(API310 말 정보·API16_1 진료), `place_odds.py`(API160_1 pool=PLC 연승 배당), `kra_features.py`
- `kra-collector/` — Java 수집기 (공공데이터 API → raw JSON/CSV)
- `kra-analysis/` — 분석 스크립트 (각 파일 맨 위 docstring 에 목적·실행법). 결과는 대화로 보고
- `marketing/` — 카드뉴스(`cards.py` + `week-MMDD.json`), 주간 그림(`week_img.py`), 명함(`namecard.py`), 블로그·인스타 글(`out/…/*.txt`)
- `automation/` — 서버(`linux/`)와 PC(`windows/`, `*.bat`, `*.ps1`) 운영 스크립트

## 서버·배포 (Oracle Cloud ap-tokyo-1, Ubuntu 24.04 aarch64, 호스트명 gachima)
- 데이터 `/srv/kra-data` (web/ 웹용 JSON, raw/, logs/, race-result.csv, place-odds.csv …), 설정·비밀값 `/etc/gachima.env`
- 타이머: daily 21:40(수집→웹 파일), results 11~19시 30분마다, morning 금토일 08:40, backup 04:10
- **자동 배포 (autoops.sh, 2분마다)**: `main` 에 push 하면 서버가 가져와서
  웹 코드가 바뀌었으면 별도 폴더(~/.gachima-autotest)에서 테스트 → 통과 시 그 커밋까지만 배포(deploy.sh DEPLOY_REF)
  → kra-raceday 가 바뀌었으면 웹용 파일 다시 만들기. 결과는:
  - 커밋 상태 `gachima/deploy` (`gh api repos/kimhyosub/kra-horse-racing/commits/<sha>/status`)
  - `ops-log` 브랜치 `deploy/<sha7>.txt`, `deploy/latest.txt` (`git fetch origin ops-log && git show origin/ops-log:deploy/latest.txt`)
- **서버에 일 시키기**: `ops-req` 브랜치의 `req.txt` 를 바꿔 push → 결과는 `ops-log` 의 `req/latest.txt`
  허용: `web [시작 끝]` · `weekly [금요일]` · `log [줄]` · `status` · `testlog` · `py kra-analysis/<이름>.py [인자]`
- 사용자의 수동 명령(PC/맥): gachimabuild · gachimatest · gachimatestlog · gachimaweb · gachimalog · gachimastatus · gachimaweekly · gachimarun · gachimassh
- 테스트가 실패하면 배포되지 않는다 → ops-log 의 실패 요약을 보고 고쳐서 다시 push. 배포 확인 후 사용자에게 보고.

## 지켜야 할 것 (보안·법·약속)
- 비밀값(KRA_SERVICE_KEY, ANTHROPIC_API_KEY, TELEGRAM_BOT_TOKEN, GACHIMA_LOGIN_PASSWORD, GACHIMA_GH_TOKEN, Cloudflare 터널 토큰)은
  환경변수(/etc/gachima.env)에만. 코드·저장소·채팅에 넣지 않는다. 저장소는 private 유지.
- SSH 개인키(윈도우 C:\kra-data\sshkey, 맥 ~/.ssh/gachima_mac*)는 공유하지 않는다. 서버 공인 IP 는 공개하지 않는다(사이트는 Cloudflare 터널 뒤).
- 사용자 개인 이메일을 사이트에 노출하지 않는다 (연락처 contact@gachima.co.kr).
- KRA '경주읽기' 등 웹을 대량으로 긁지 않는다. 데이터는 공공데이터 API 로.
- 계정 생성·비밀번호 입력은 사용자가 직접. 스크린샷에 키가 보이지 않게.
- 가치마 계정(인스타 gachima_kr, 블로그 gachima, 텔레그램 t.me/gachima_kr)은 개인 계정과 분리.
- 사행성 표현 금지: 적중·수익 보장, '필승' 등 쓰지 않는다. 박스·★ 는 금액보다 적중률·회수율 중심. 마사회와 무관함을 밝힌다.
- 확정되지 않은 사실(예: 어떤 ★ 가 맞았는지)은 추측해 쓰지 않는다.

## 분석에서 확인된 것 (글·기능 판단의 근거)
- 시장(배당)은 공개 정보를 잘 반영한다: 전개 유형, 선두 예측, 마체중, 연승 전략 모두 배당 대비 이득 없음.
- 당일 1위 우승률 ≈ 배당 1위 (과거 2년 3,969경주 37% 안팎). 그래서 ★(기대값 1.1 이상, 20배 이하)로 기록.
  ★ 모의 장부는 출발 전 마지막 배당으로 기록·확정 배당으로 정산, 300건까지 규칙 고정.
- Harville 은 강한 말의 2·3착을 부풀린다 → 3착 안은 Top3Calib(보정표), 조합은 할인 Harville(2착 0.8, 3착 0.7).
  보정 3착 안 확률은 연승 시장과 정확도가 비슷, 둘을 섞으면 조금 더 낫다(화면 반영은 보류).
- 거리 환산: 기준 기록 비율 + 그날 경마장 전체 주로 빠르기 + 거리 바꿈 보정 + 같은 거리 기록 35% 섞음 (평균 오차 약 1.3초).
- 박스(상위 5두) 과거 2년 회수율 74~78% — 장기적으로 손해.

## 반복 업무
- **주간 총평** (월요일): ops-req `weekly` 로 금·토·일 일간 총평 재료를 받는다 → `guides/weekly-YYYY-MM-DD.md` +
  `static/guide-img/week-MMDD.png`(week_img.py) + 카드뉴스 6장(cards.py, `marketing/week-MMDD.json`) +
  `instagram-caption.txt`·`naver-blog.txt`. 사용자는 인스타·블로그 게시만.
  제목·요약·표·카드에 원 단위 손익을 쓰지 않는다 → ★ 는 적중 건수와 회수율로.
- 경주일: 사용자가 배당 스크린샷을 텔레그램 봇이나 경주 화면으로 올린다(출발 5~10분 전 한 장).

## 진행 중·예정
- 자동 스크린샷: 더비온 앱(약관상 자동화 금지 조항 없음 확인)을 남는 안드로이드 폰 + PC(ADB)로 출발 10분 전 자동 캡처 →
  서버 업로드 API(토큰 인증, 텔레그램 봇과 같은 처리) 예정. 더비온 화면 구성 캡처를 사용자에게 받는 중.
- 명함 배포: 과천시청·분당구청(서현 장외발매소) 문의 후 렛츠런파크 정문 밖 공공 보도에서만. 명함 QR 은 `?utm_source=card`.
- 2~3주 뒤: 전날 예상 v3 전환 판단, 3착 안·조합 보정 점검, 배당 흐름(마감 직전 하락) 분석.
- GitHub 토큰(GACHIMA_GH_TOKEN) 2027년 12월쯤 만료 → 사용자가 새로 만들어 서버에 넣어야 한다.
