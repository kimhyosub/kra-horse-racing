---
version: 1
slug: "kra-web-src-main-resources-templates-race-html"
primary_target: "kra-web/src/main/resources/templates/race.html"
related_targets: []
---

# 경주 화면 (race.html) · 새 구조 "판정 먼저"

Scope: 경주 화면 당일 분석·전날 예상. Mode: Operate (현장 휴대폰, 출발 5~10분 전).
Audience/job: 현장 팬이 열자마자 ★ 있음/없음과 그 이유를 읽고, 다음 경주로 넘어간다.
Constraints: 말별 ▲▼ 근거와 전날/당일 두 단계 유지. 도박 앱처럼 보이면 실패, 지금과 별 차이 없으면 실패, 복잡한 차트 금지. DESIGN.md 세 뜻 규칙·공식 마번 색·금액 강조 금지 그대로.
Unresolved: 복기·확정 배당·승식표·고정 지문을 판정 아래 어디에 둘지(접기 묶음 하나로 제안), 실제 템플릿 적용 범위.

## Direction contract

THESIS: 경주 화면은 하나의 판정이다. 맨 위 판정 상자가 "★ 있음/없음, 왜"를 한 문장과 막대 두 개로 말하고, 지금처럼 전광판·안내·고정 지문·복기가 결론 위에 쌓이는 배치를 거부한다.

OWN-WORLD: 기존 전광판 세계 그대로. 짙은 밤색 전광판 띠(#131a2e)는 얇은 머리로 줄이고, 판정 상자는 흰 바탕에 금색 2px 테두리와 금색 바탕 "★ 있음" 알약, ★ 없음은 회색 테두리. 모델 파랑 막대와 배당 회색 막대를 같은 눈금으로 나란히. 공식 마번 번호판, tnum 숫자, Pretendard 하나.

STORY: 방문자는 판정 상자만 보고 ★ 말·배당·모델 vs 배당 확률·이유 세 줄을 이해하고, 아래 말 목록에서 다른 말의 순위와 근거를 훑은 뒤, 맨 아래 "다음 경주"로 넘어간다.

FIRST VIEWPORT: 390px 폭. 위 56px 전광판 머리(경주 탭 줄, 7R·거리·두수·남은 시간), 그 아래 전날/당일 단계 전환, 그 아래 화면 절반 높이 판정 상자(알약, 번호판+말 이름 26px, 배당, 모델/배당 막대, ▲▼ 세 줄). 접는 선 아래 말 목록 첫 줄이 보이기 시작. 주 행동은 판정 상자 아래 말 목록과 맨 끝 "다음 경주" 버튼.

FORM: 판정 먼저 (grounded 목록 1번, 세 장 중 dealt). seed: none (unavailable)

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
