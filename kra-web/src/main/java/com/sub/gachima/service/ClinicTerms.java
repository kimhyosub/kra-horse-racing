package com.sub.gachima.service;

import java.util.*;

/**
 * 마사회 진료 병명 → 쉬운 말 풀이. 병명은 대개 "좌우 + 부위 + 증상"(예: 좌후지교돌상, 우제3중수골골막염)이라
 * 부위와 증상을 나눠 찾고, 증상에 따라 정도(일상 관리 · 가벼움 · 지켜볼 것 · 주의)를 붙인다.
 * 사전에 없는 병명은 풀이 없이 원래 이름만 보인다. 수의학 진단이 아니라 이름 풀이다.
 */
public final class ClinicTerms {

    public enum Level {
        CARE("일상 관리"), MINOR("가벼움"), WATCH("지켜볼 것"), ALERT("주의");
        public final String label;
        Level(String label) { this.label = label; }
    }

    public static final class Explain {
        public final String text; public final Level level;
        Explain(String text, Level level) { this.text = text; this.level = level; }
        public String getLevelLabel() { return level.label; }
        public String getLevelKey() { return level.name().toLowerCase(Locale.ROOT); }
    }

    private static final class Term {
        final String word, plain; final Level level;
        Term(String word, String plain, Level level) { this.word = word; this.plain = plain; this.level = level; }
    }

    /** 증상 (긴 말부터 찾는다) */
    private static final List<Term> COND = new ArrayList<>();
    /** 부위 */
    private static final LinkedHashMap<String, String> PART = new LinkedHashMap<>();

    private static void c(String w, String p, Level l) { COND.add(new Term(w, p, l)); }

    static {
        // 일상 관리
        c("운동기인성피로회복", "훈련·경주 뒤 피로를 풀어 주는 처치", Level.CARE);
        c("피로회복", "피로를 풀어 주는 처치", Level.CARE);
        c("정치", "이빨을 고르게 다듬는 정기 관리", Level.CARE);
        c("진정", "편자 박기·처치 때 말을 안정시키는 진정제", Level.CARE);
        c("장제", "편자(말굽쇠) 관리", Level.CARE);
        c("예방접종", "예방 주사", Level.CARE);
        c("구충", "기생충 약", Level.CARE);
        c("건강검진", "정기 검진", Level.CARE);
        c("수액", "수액 처치", Level.CARE);
        // 가벼운 상처
        c("교돌상", "달리다 다른 다리에 부딪혀 생긴 상처", Level.MINOR);
        c("찰과상", "긁히거나 쓸린 상처", Level.MINOR);
        c("타박상", "부딪혀 생긴 멍", Level.MINOR);
        c("열상", "찢어진 상처", Level.MINOR);
        c("창상", "베이거나 찔린 상처", Level.MINOR);
        c("자상", "찔린 상처", Level.MINOR);
        c("피부염", "피부 염증", Level.MINOR);
        c("결막염", "눈 흰자위 염증(충혈)", Level.MINOR);
        c("두드러기", "피부가 부풀어 오르는 알레르기", Level.MINOR);
        // 지켜볼 것
        c("근육통", "근육이 뭉치거나 아픔", Level.WATCH);
        c("근육염", "근육 염증", Level.WATCH);
        c("좌상", "삐거나 부딪혀 생긴 속 손상", Level.WATCH);
        c("염좌", "관절을 삠", Level.WATCH);
        c("부종", "부어오름", Level.WATCH);
        c("봉와직염", "피부 밑 세균 감염으로 붓는 병", Level.WATCH);
        c("인후두염", "목구멍 염증", Level.WATCH);
        c("인두염", "목구멍 염증", Level.WATCH);
        c("기관지염", "기관지 염증", Level.WATCH);
        c("상기도염", "코·목 염증(감기)", Level.WATCH);
        c("비염", "코 염증", Level.WATCH);
        c("발열", "열이 남", Level.WATCH);
        c("설사", "설사", Level.WATCH);
        c("각막염", "눈 앞쪽(각막) 염증", Level.WATCH);
        c("제차부란", "발굽 바닥이 무르고 썩는 병", Level.WATCH);
        c("제저농양", "발굽 바닥에 고름이 찬 것", Level.WATCH);
        c("농양", "고름이 찬 것", Level.WATCH);
        c("제저타박", "발굽 바닥 멍", Level.WATCH);
        c("제열", "발굽이 갈라짐", Level.WATCH);
        c("활액낭염", "관절 주머니 염증(붓기)", Level.WATCH);
        c("관절염", "관절 염증", Level.WATCH);
        c("요통", "허리 통증", Level.WATCH);
        // 주의
        c("파행", "다리를 저는 증상", Level.ALERT);
        c("골막염", "뼈를 감싼 막의 염증 — 어린 말 앞다리에 흔하고 쉬어야 낫는 경우가 많음", Level.ALERT);
        c("건염", "힘줄 염증 — 재발이 잦고 회복이 오래 걸리는 편", Level.ALERT);
        c("건초염", "힘줄을 싼 막의 염증", Level.ALERT);
        c("인대염", "인대 염증", Level.ALERT);
        c("골절", "뼈가 부러지거나 금 감", Level.ALERT);
        c("골극", "뼈에 덧자란 돌기", Level.ALERT);
        c("골연골증", "관절 연골·뼈 이상", Level.ALERT);
        c("제엽염", "발굽 속 조직 염증 — 심하면 오래 못 뜀", Level.ALERT);
        c("마비성근색소뇨증", "근육이 상해 소변이 갈색이 되는 병(근육 경직) — 재발이 잦음", Level.ALERT);
        c("근색소뇨증", "근육이 상해 소변이 갈색이 되는 병", Level.ALERT);
        c("횡문근융해", "근육이 크게 상하는 병", Level.ALERT);
        c("운동성폐출혈", "달릴 때 폐에서 피가 나는 증상 — 경주력에 영향", Level.ALERT);
        c("폐출혈", "폐에서 피가 나는 증상 — 경주력에 영향", Level.ALERT);
        c("비출혈", "코피 — 폐출혈 때문인 경우가 많음", Level.ALERT);
        c("폐렴", "폐 염증", Level.ALERT);
        c("산통", "배앓이(장 문제) — 심하면 위험", Level.ALERT);
        c("심잡음", "심장 소리 이상", Level.ALERT);
        c("부정맥", "심장 박동 이상", Level.ALERT);
        c("후두편마비", "목구멍 한쪽이 마비돼 숨이 막히는 병", Level.ALERT);
        COND.sort((a, b) -> b.word.length() - a.word.length());

        // 부위 (먼저 나온 긴 말이 이긴다)
        PART.put("제3중수골", "앞다리 정강이뼈");
        PART.put("제3중족골", "뒷다리 정강이뼈");
        PART.put("중수골", "앞다리 정강이뼈");
        PART.put("중족골", "뒷다리 정강이뼈");
        PART.put("종자골", "발목 뒤 작은 뼈");
        PART.put("천지굴건", "다리 뒤 힘줄");
        PART.put("심지굴건", "다리 뒤 깊은 힘줄");
        PART.put("굴건", "다리 뒤 힘줄");
        PART.put("계인대", "발목을 받치는 인대");
        PART.put("완관절", "앞다리 무릎");
        PART.put("비관절", "뒷다리 무릎(비절)");
        PART.put("비절", "뒷다리 무릎(비절)");
        PART.put("슬관절", "뒷다리 위쪽 무릎");
        PART.put("구절", "발목 관절");
        PART.put("계부", "발목 아래");
        PART.put("계관절", "발목 아래 관절");
        PART.put("제관", "발굽 윗부분");
        PART.put("제저", "발굽 바닥");
        PART.put("제부", "발굽");
        PART.put("전지", "앞다리");
        PART.put("후지", "뒷다리");
        PART.put("사지", "네 다리");
        PART.put("견부", "어깨");
        PART.put("요부", "허리");
        PART.put("둔부", "엉덩이");
        PART.put("경부", "목");
        PART.put("두부", "머리");
        PART.put("안부", "눈 주위");
        PART.put("흉부", "가슴");
        PART.put("복부", "배");
        PART.put("배부", "등");
    }

    private static final Map<String, Explain> CACHE = new java.util.concurrent.ConcurrentHashMap<>();

    /** 병명 하나(또는 "A · B")를 풀이. 모르는 말이면 null */
    public static Explain explain(String ill) {
        if (ill == null || ill.isEmpty()) return null;
        Explain e = CACHE.computeIfAbsent(ill, ClinicTerms::make);
        return e.text == null ? null : e;
    }

    private static Explain make(String ill) {
        List<String> texts = new ArrayList<>();
        Level top = null;
        for (String one : ill.split("·")) {
            String s = one.replaceAll("[\\s()（）]", "");
            if (s.isEmpty()) continue;
            Term t = null;
            for (Term x : COND) if (s.contains(x.word)) { t = x; break; }
            if (t == null) continue;
            String rest = s.replace(t.word, "");
            String side = rest.startsWith("좌") ? "왼쪽 " : rest.startsWith("우") ? "오른쪽 " : rest.startsWith("양") ? "양쪽 " : "";
            String limb = rest.contains("전지") ? "앞다리" : rest.contains("후지") ? "뒷다리" : rest.contains("사지") ? "네 다리" : null;
            String spot = null;
            for (Map.Entry<String, String> p : PART.entrySet()) {
                String k = p.getKey();
                if (k.equals("전지") || k.equals("후지") || k.equals("사지")) continue;
                if (rest.contains(k)) { spot = p.getValue(); break; }
            }
            String part = spot == null ? limb
                    : (limb == null || spot.contains("앞다리") || spot.contains("뒷다리") ? spot : limb + " " + spot);
            String where = part == null ? (side.isEmpty() ? "" : side.trim() + " · ") : side + part + " · ";
            texts.add(where + t.plain);
            if (top == null || t.level.ordinal() > top.ordinal()) top = t.level;
        }
        return top == null ? new Explain(null, Level.CARE) : new Explain(String.join(" / ", texts), top);
    }

    private ClinicTerms() {}
}
