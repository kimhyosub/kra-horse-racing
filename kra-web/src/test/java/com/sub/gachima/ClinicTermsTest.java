package com.sub.gachima;

import com.sub.gachima.service.ClinicTerms;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class ClinicTermsTest {

    private static String x(String ill) {
        ClinicTerms.Explain e = ClinicTerms.explain(ill);
        return e == null ? null : "[" + e.getLevelLabel() + "] " + e.text;
    }

    @Test
    void sideLimbAndCondition() {
        assertEquals("[가벼움] 왼쪽 뒷다리 · 달리다 다른 다리에 부딪혀 생긴 상처", x("좌후지교돌상"));
        assertEquals("[지켜볼 것] 오른쪽 앞다리 발목 관절 · 부어오름", x("우전지구절부종"));
        assertTrue(x("우제3중수골골막염").startsWith("[주의] 오른쪽 앞다리 정강이뼈 · 뼈를 감싼 막의 염증"));
        assertTrue(x("좌전지파행").startsWith("[주의] 왼쪽 앞다리 · 다리를 저는"));
    }

    @Test
    void twoNamesTakeTheHigherLevel() {
        String s = x("운동기인성 피로회복 · 교돌상");
        assertTrue(s.startsWith("[가벼움] 훈련·경주 뒤 피로"), s);
        assertTrue(s.contains(" / 달리다 다른 다리에"), s);
    }

    @Test
    void routineAndUnknown() {
        assertTrue(x("진정(장제)").startsWith("[일상 관리] 편자 박기"));
        assertTrue(x("장제(편자 관리)").startsWith("[일상 관리] 편자"));
        assertNull(ClinicTerms.explain("무슨병"));
        assertNull(ClinicTerms.explain(null));
    }
}
