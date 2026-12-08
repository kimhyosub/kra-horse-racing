---
name: 가치마
description: 전날 예상하고, 당일 배당으로 다시 읽는 경마 분석
colors:
  model-blue: "#2f5bd3"
  value-gold: "#e3a21a"
  value-gold-soft: "#fbefd2"
  value-gold-ink: "#8a5d00"
  market-gray: "#7f889e"
  good-green: "#187a42"
  bad-red: "#c0392b"
  board-night: "#131a2e"
  board-ink: "#eef1f8"
  board-muted: "#8f9ab3"
  ink: "#131a2e"
  muted: "#5b6478"
  line: "#d6dbe5"
  paper: "#ffffff"
  ground: "#eceff4"
  dark-ground: "#0b1020"
  dark-paper: "#121a2e"
  dark-ink: "#e8ecf6"
  dark-muted: "#97a1b9"
  dark-line: "#24304b"
  dark-board: "#060a16"
  dark-model-blue: "#7a9bff"
  dark-value-gold: "#f0b43a"
  dark-value-gold-soft: "#3a2e12"
  dark-good-green: "#5fd08f"
  dark-bad-red: "#ff8a7a"
typography:
  logo:
    fontFamily: "Black Han Sans, Pretendard Variable, sans-serif"
    fontSize: "28px"
    lineHeight: 1
    letterSpacing: "0.02em"
  display:
    fontFamily: "Pretendard Variable, Pretendard, system-ui, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "64px"
    fontWeight: 900
    lineHeight: 0.9
    letterSpacing: "-0.04em"
    fontFeature: "tnum"
  headline:
    fontFamily: "Pretendard Variable, Pretendard, system-ui, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "22px"
    fontWeight: 800
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Pretendard Variable, Pretendard, system-ui, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "17px"
    fontWeight: 800
    letterSpacing: "-0.02em"
  body:
    fontFamily: "Pretendard Variable, Pretendard, system-ui, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "-0.01em"
    fontFeature: "tnum"
  number:
    fontFamily: "Pretendard Variable, Pretendard, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    fontFeature: "tnum"
  label:
    fontFamily: "Pretendard Variable, Pretendard, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 700
rounded:
  plate: "5px"
  sm: "8px"
  md: "12px"
  card: "14px"
  board: "16px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  section: "14px"
  lg: "16px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.pill}"
    padding: "7px 14px"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "7px 14px"
  segment:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.muted}"
    rounded: "{rounded.pill}"
    height: "36px"
  segment-active:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.pill}"
  race-tab:
    backgroundColor: "transparent"
    textColor: "{colors.board-muted}"
    rounded: "{rounded.sm}"
    padding: "6px 10px"
  race-tab-current:
    backgroundColor: "{colors.board-ink}"
    textColor: "{colors.board-night}"
    rounded: "{rounded.sm}"
  card:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.card}"
    padding: "12px 14px"
  tote-board:
    backgroundColor: "{colors.board-night}"
    textColor: "{colors.board-ink}"
    rounded: "{rounded.board}"
    padding: "16px 18px"
  value-tag:
    backgroundColor: "{colors.value-gold}"
    textColor: "#1b1400"
    rounded: "{rounded.pill}"
    padding: "4px 8px"
  model-tag:
    backgroundColor: "{colors.model-blue}"
    textColor: "#ffffff"
    rounded: "{rounded.pill}"
    padding: "3px 9px"
  input:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    rounded: "6px"
    padding: "6px"
---

# Design System: 가치마

## Overview

**Creative North Star: "경마장 전광판"**

가치마의 화면은 경마장 전광판을 휴대폰 한 장에 옮겨 놓은 것이다. 경주마다 맨 위에 어두운 전광판(토트판)이 놓인다. 그 위에서 경주 번호, 출발 시각, 마번 번호판이 또렷하게 빛나고, ★ 가치마만 금색 램프처럼 켜진다. 전광판 아래는 밝은 종이 카드다. 말별 근거, 총평, 승식 추천이 차례로 이어진다. 결론은 전광판에서 바로 읽히고, 근거는 펼쳐야 보인다.

분위기는 친근하고 가볍다. 말 타는 아기감자 로고, 둥근 알약 모양 버튼, 넉넉한 둥근 모서리가 숫자 많은 화면의 긴장을 풀어 준다. 그래도 숫자를 장식으로 쓰지는 않는다. 모든 숫자는 자릿수를 맞춘 글자(tnum)로 같은 칸에 서고, 색은 뜻이 있을 때만 쓴다. 파랑은 모델이 계산한 것, 금색은 배당에 비해 가치가 있는 것, 회색은 배당(시장)이 보는 것이다.

화면은 대부분 평평하다. 그림자 대신 얇은 선과 바탕 색의 차이로 층을 나눈다. 휴대폰에서는 아래 탭 바가, PC에서는 왼쪽 레일이 메뉴를 맡는다. 밝은 화면과 다크 모드는 같은 색 변수로 짜여 있어 모양은 같고 밝기만 바뀐다.

**Key Characteristics:**
- 어두운 전광판(토트판) 하나에 경주의 결론을 모은다. 그 아래는 밝은 카드가 이어진다.
- 색은 세 가지 뜻만 가진다: 모델 파랑, 가치 금색, 시장 회색.
- 마번 번호판은 한국 경마 공식 마번 색을 그대로 쓴다.
- 숫자는 모두 tnum, 글꼴은 Pretendard 하나다(로고만 Black Han Sans).
- 둥근 알약 버튼과 14px 모서리 카드로 친근하게 만든다. 평평한 면 위에 얇은 선을 쓴다.

## Colors

전광판의 밤색 바탕 위에 모델 파랑과 가치 금색, 두 개의 램프가 켜지는 팔레트다.

### Primary
- **모델 파랑** (`model-blue`): 가치마 모델이 계산한 모든 것에 쓴다. 전날 예상 상위 5두 카드 테두리와 순위 칸, 모델 확률 막대, 확률 숫자, 결과 태그, 총평 링크가 여기에 속한다. 다크 모드에서는 `dark-model-blue`로 밝아진다.

### Secondary
- **가치 금색** (`value-gold`): ★ 가치마와 우승(1착)에만 쓰는 램프 색이다. 경주 탭의 점, ★ 태그, 가치마 카드 테두리, 베타 배지 바탕이 여기에 속한다. **바탕과 테두리 전용**이다.
- **가치 금색 글자** (`value-gold-ink`): 금색을 글자로 써야 할 때 쓴다. "결과 1착", "→ 적중", 기대값 강조가 여기에 속한다. 흰 바탕에서 5.76:1이다. 다크 모드에서는 밝은 금색(`dark-value-gold`)이 글자 역할도 한다.
- **연한 금색** (`value-gold-soft`): 추천 행, 확정 배당 강조, 안내 상자처럼 가치와 관련된 줄의 바탕을 은은하게 칠한다.

### Tertiary
- **시장 회색** (`market-gray`): 배당이 보는 확률이다. 모델 파랑 옆에 나란히 놓아 "모델 vs 시장"을 비교한다. 막대 바탕과 3:1 이상이다.
- **좋음 초록 / 나쁨 빨강** (`good-green`, `bad-red`): ▲▼ 이유, 손익, 경고 글자에 쓴다. 항상 ▲▼ 기호나 글자 라벨과 함께 쓰고, 색만으로 뜻을 전하지 않는다.

### Neutral
- **전광판 밤색** (`board-night`): 경주 머리 전광판의 바탕이다. 밝은 모드의 잉크색과 같은 값이라, 전광판이 화면의 가장 진한 점이 된다.
- **전광판 글자 / 흐린 글자** (`board-ink`, `board-muted`): 전광판 위의 경주명·선택된 탭(`board-ink`)과 출발 시각·안 고른 탭(`board-muted`, 6.12:1)에 쓴다.
- **잉크** (`ink`): 본문 글자, 선택된 알약 버튼 바탕, 기본 버튼 바탕에 쓴다.
- **흐린 잉크** (`muted`): 보조 설명, 표 머리, 기수·조교사 줄에 쓴다. 흰 바탕 5.93:1, 회색 바탕 5.15:1이다.
- **선** (`line`): 카드 테두리, 표 줄, 구분선에 쓴다.
- **종이 / 바닥** (`paper`, `ground`): 카드는 흰 종이, 페이지 바탕과 막대 바탕은 차가운 회색 바닥이다.

### Named Rules
**The Three Meanings Rule.** 색은 세 가지 뜻만 가진다: 파랑 = 모델, 금색 = 가치·우승, 회색 = 시장. 뜻이 없는 곳에 이 세 색을 장식으로 쓰지 않는다.

**The Lamp Not Ink Rule.** 가치 금색(`value-gold`)은 램프다. 바탕, 테두리, 점으로만 켜고, 흰 바탕 위 글자는 반드시 `value-gold-ink`로 쓴다(금색 글자는 2.22:1로 읽히지 않는다).

**The Official Cloth Rule.** 마번 번호판 14색(1번 흰색, 2번 노랑, 3번 빨강, 4번 검정, 5번 파랑, 6번 초록 …)은 한국 경마 공식 색이다. 팔레트에 맞춰 바꾸지 않는다.

## Typography

**Display Font:** Pretendard Variable (fallback: system-ui, Apple SD Gothic Neo, Malgun Gothic)
**Body Font:** Pretendard Variable (같은 글꼴)
**Logo Font:** Black Han Sans. "가치마" 세 글자에만 쓴다.

**Character:** 한 가족의 글꼴로 굵기만 바꿔 위계를 만든다. 경주 번호처럼 큰 숫자는 900으로 아주 굵고 좁게, 본문은 400, 이름과 숫자 강조는 700으로 쓴다. 로고의 Black Han Sans가 붓으로 쓴 간판처럼 친근함을 더한다.

### Hierarchy
- **Display** (900, 64px, 0.9): 전광판의 경주 번호("9R")에만 쓴다. 휴대폰에서는 42~48px이다.
- **Headline** (800, 22px): 경주 제목 h1("서울 9경주"). 휴대폰은 19px이다.
- **Title** (800, 17px): 섹션 제목 h2(경주 복기, 총평, 승식별 추천). 카드 안 말 이름은 700, 16px이다.
- **Body** (400, 15px, 1.5): 본문과 총평 문장. 가이드 글은 15.5px, 1.85, 최대 72ch이다.
- **Number** (700, 18px, tnum): 카드의 우승 확률. 표 안 숫자는 13~15px이다.
- **Label** (700, 11~12px): 태그와 알약 배지(★ 가치마, 결과, 당일 1·2·3위). 전광판 칸 제목은 11px에 자간 0.12em이다.

### Named Rules
**The Tabular Numbers Rule.** 모든 숫자는 자릿수를 맞춘 글자(`font-feature-settings: "tnum"`)로 쓴다. 확률, 배당, 기대값이 위아래로 줄을 맞춰야 비교된다.

**The One Family Rule.** 글꼴은 Pretendard 하나다. 위계는 크기와 굵기로 만들고, 새 글꼴을 들이지 않는다(로고만 예외).

## Layout

- **기본 틀:** 한 줄 세로 흐름이다. 가운데 최대 960px 칸(점수표 같은 넓은 표는 1180px)에 좌우 16px 여백을 두고, 아이폰 노치 영역(safe-area)을 따른다. 블록 사이 간격은 14px로 통일한다.
- **경주 화면의 순서:** 로고 → 날짜·경마장 선택 → 전광판(경주 탭, 경주 번호, 요약판) → 전날 예상/당일 분석 전환 → 안내 줄 → 결론 → 말별 카드 → 승식별 추천 → 바닥글.
- **휴대폰:**
  - 아래에 떠 있는 탭 바(최대 420px)가 있고, 본문 아래에 84px 여백을 둔다.
  - 경주 탭은 6칸씩 줄을 바꾼다(720px 이하).
  - 전광판 요약판은 세로로 쌓인다(640px 이하).
  - 카드 안 근거 줄은 두 단으로 접힌다(520px 이하).
- **PC (1024px 이상):** 탭 바가 왼쪽 96px 세로 레일이 된다. 첫 화면은 900px 이상에서 경마장 두 곳을 좌우로 놓는다.
- **간격 리듬:** 4·6·8·10·12·14px 단계를 쓴다. 카드 안 여백은 12px 14px, 카드 사이는 8px, 섹션 사이는 12~14px다.

## Elevation & Depth

평평한 면이 기본이다. 층은 바탕 색 차이(차가운 회색 바닥 → 흰 종이 카드 → 진한 전광판)와 1px 선으로 나눈다. 강조는 그림자가 아니라 안쪽 테두리로 준다. 전날 예상 상위 5두는 1px 파랑 안쪽 테두리, ★ 가치마는 2px 금색 안쪽 테두리다. 그림자는 화면 위에 떠 있는 것에만 쓴다.

### Shadow Vocabulary
- **Floating bar** (`box-shadow: 0 8px 24px rgba(19,26,46,.16)`): 휴대폰 아래 탭 바.
- **Sheet** (`box-shadow: 0 8px 24px rgba(19,26,46,.18)`): 탭 바의 "더보기" 펼침 메뉴.
- **Hairline lift** (`box-shadow: 0 1px 2px rgba(0,0,0,.04)`): 날짜 선택·경마장 알약처럼 누를 수 있는 묶음을 살짝 띄운다.

### Named Rules
**The Float Only Rule.** 그림자는 페이지 위에 떠서 스크롤을 따라오는 것(탭 바, 펼침 메뉴)에만 쓴다. 카드와 표는 선과 바탕 색으로만 구분한다.

## Shapes

둥근 모서리가 친근함을 만든다. 크기가 클수록 모서리도 커진다.

- **마번 번호판** (5px): 26px 정사각에 작은 모서리를 둬서 실제 번호판처럼 보이게 한다.
- **경주 탭** (8px): 전광판 위 경주 번호 버튼.
- **안쪽 묶음** (10~12px): 표 안 상자, 입력 칸, 경고 상자.
- **카드** (14px): 말 카드, 총평, 승식별 추천, 결론.
- **전광판** (16px): 경주 머리. 휴대폰 탭 바는 18px이다.
- **알약** (999px): 모든 전환 버튼, 기본 버튼, 태그와 배지.

선은 항상 1px `line` 색이다. 한쪽 모서리에만 굵은 띠를 두르는 강조는 쓰지 않고, 테두리 전체나 바탕 색으로 강조한다.

## Components

### Buttons
- **Shape:** 알약 모양(999px).
- **Primary:** 잉크 바탕, 흰 글자, 500 13px, 여백 7px 14px. "다시 계산"처럼 결과를 바꾸는 동작에 쓴다.
- **Ghost:** 투명 바탕, 잉크 테두리와 글자. "배당·마체중 입력"처럼 다음 단계로 가는 동작에 쓴다.
- **Focus:** 모든 링크와 버튼에 2px 모델 파랑 초점 테두리를 2px 바깥에 그린다. 알약 묶음 안에서는 잘리지 않게 안쪽(-3px)에 그린다.

### Segmented Control (알약 전환)
- **Style:** 흰 종이 알약 안에 알약 버튼들이 들어간다. 1px 선 테두리, 안쪽 여백 3px, 버튼 높이 36px.
- **State:** 고른 것은 잉크 바탕에 흰 글자, 안 고른 것은 흐린 잉크 글자. 전날 예상/당일 분석, 정렬, 경마장 선택에 쓴다.

### Chips / Tags
- **가치 태그:** 금색 바탕에 진한 갈색 글자(#1b1400), 700 11~12px, 알약 모양. ★ 가치마, 결론의 "★ 가치마"에 쓴다.
- **모델 태그:** 파랑 바탕에 흰 글자. "결과", "당일 1·2·3위", 추천 승식에 쓴다.
- **중립 태그:** 바닥 회색 바탕에 흐린 글자. "가치마 없음", 총평 단계에 쓴다.

### Cards / Containers
- **Corner Style:** 14px.
- **Background:** 흰 종이 위 1px 선.
- **Shadow Strategy:** 없음(Elevation 참고).
- **Emphasis:** 상위 순위는 1px 모델 파랑 안쪽 테두리, ★ 가치마는 2px 금색 안쪽 테두리, 추천 행은 연한 금색 바탕.
- **Internal Padding:** 12px 14px. 말 카드는 접었다 펴는 `details` 요소다. 상위 5두(당일은 상위 3두와 ★)만 처음부터 펼쳐 둔다.

### Inputs / Fields
- **Style:** 바닥 회색 바탕, 1px 선, 6px 모서리, 500 14px 숫자 글꼴.
- **Focus:** 2px 모델 파랑 초점 테두리.
- **Error:** 연한 빨강 바탕(#fdecea)에 진한 빨강 글자의 경고 상자를 입력 위에 둔다.

### Navigation
- **휴대폰:** 아래에 떠 있는 탭 바. 4칸(경주, 성적, 가이드, 더보기)에 아이콘 22px, 700 11px 글자. 현재 칸은 잉크 글자에 바닥 회색 바탕. "더보기"는 위로 열리는 시트다.
- **PC:** 왼쪽 96px 레일. 아이콘 24px, 마우스를 올리면 바닥 회색이 깔린다.
- **경주 탭:** 전광판 위 알약이 아닌 8px 모서리 버튼이다. 현재 경주는 `aria-current="page"`이고 밝은 바탕에 밤색 글자로 뒤집힌다. ★가 있는 경주는 오른쪽 위에 6px 금색 점이 켜진다.

### Tote Board (전광판) — signature
경주 화면의 얼굴이다.
- 밤색 바탕(16px 모서리) 위에 위에서부터 경주 탭, 큰 경주 번호와 경주 제목·메타(출발 시각, 거리, 주로, 두수), 3칸 요약판(전날 예상 5두, 당일 분석·가치마, 확정 착순)이 놓인다.
- 요약판 칸은 1px 반투명 선으로 나뉜다. 칸마다 마번 번호판이 일렬로 선다.
- "당일 분석·가치마" 칸 제목만 금색으로 켠다.
- 경주 화면 당일 분석에서는 얇은 머리로 줄인다: 경주 번호 34px, 출발 시각은 판정 상자로 옮기고, 요약판은 결과가 나온 뒤 확정 착순 한 칸만 남긴다 (`.rp-day`).

### Verdict Box (판정 상자) — 경주 화면 당일 분석의 맨 위
경주 화면은 하나의 판정이다. 출발 5~10분 전 휴대폰에서 "★ 있음/없음, 왜"를 한 상자로 말한다.
- 흰 바탕, 18px 모서리, 2px 테두리. ★ 있음은 금색 테두리와 금색 알약("★ 있음", 글자 #1b1400), ★ 없음은 회색 테두리와 회색 알약.
- 오른쪽 위에 출발 시각, 경주일 당일이면 "출발 N분 전"으로 바뀐다.
- 36px 마번 번호판 + 25px 말 이름 + 24px 배당(--value-ink). ★ 없음일 때는 배당 자리에 당일 1위의 모델 확률(파랑)을 둔다.
- 한 줄 설명(기대값 식, 또는 왜 ★ 기준에 못 미치는지) → 모델·배당 막대 두 개(같은 눈금, 10px, 모델이 위) → ▲▼ 이유 줄 → 당일 1·2·3위 번호판.
- 상자 아래 순서: 말 목록(한 줄씩, 눌러서 근거) → 모의 기록 → 결과(복기·확정 배당) → "이 경주 더 보기"(전개·총평·승식·고정 지문·읽는 법을 접은 줄 목록) → 다음 경주.

### Saddle Cloth (마번 번호판) — signature
- 26px 정사각, 5px 모서리, 700 13px 숫자, 1px 어두운 안쪽 테두리.
- 바탕과 글자 색은 공식 마번 색표를 따른다.
- 표 안에서는 20~22px, 휴대폰 성적 목록에서는 28px까지 바뀐다.

### Probability Bars
- 높이 5~8px의 둥근 막대다.
- 모델 막대는 파랑, 배당 막대는 시장 회색이다.
- 바탕은 바닥 회색이고, 숫자를 항상 오른쪽에 함께 둔다.
- 두 막대를 함께 쓸 때는 어디서나 모델(파랑)을 위, 배당(회색)을 아래에 둔다.

## Do's and Don'ts

### Do:
- **Do** 경주의 결론(★ 가치마, 당일 1·2·3위)을 전광판과 결론 상자에 먼저 둔다. 근거는 펼쳐 보는 카드에 둔다.
- **Do** 금색 글자는 `value-gold-ink`(#8a5d00)로, 금색 바탕 위 글자는 #1b1400으로 쓴다.
- **Do** 모델 값과 배당 값을 나란히 놓을 때는 파랑과 시장 회색 막대를 같은 길이 기준으로 그린다.
- **Do** ▲▼, 결과 라벨처럼 색에 기호나 글자를 붙인다.
- **Do** 새 색은 `:root`의 색 변수로 만들고, 다크 모드 값을 같은 자리에 함께 적는다.
- **Do** 접기 버튼과 전환 버튼은 휴대폰에서 36~44px 높이를 지킨다.

### Don't:
- **Don't** 가치 금색(#e3a21a)을 흰 바탕 위 글자색으로 쓰지 않는다(2.22:1).
- **Don't** 마번 번호판 색을 팔레트에 맞춰 바꾸지 않는다.
- **Don't** 카드와 표에 그림자를 넣지 않는다. 그림자는 떠 있는 탭 바와 펼침 메뉴에만 쓴다.
- **Don't** 상자 한쪽에만 굵은 띠를 둘러 강조하지 않는다. 테두리 전체나 바탕 색으로 강조한다.
- **Don't** Pretendard 말고 다른 본문 글꼴을 들이지 않는다.
- **Don't** 금액·수익을 크게 띄우는 강조(큰 원 단위 숫자, 초록 수익 배지)를 만들지 않는다. 적중률·회수율이 주인공이다.
