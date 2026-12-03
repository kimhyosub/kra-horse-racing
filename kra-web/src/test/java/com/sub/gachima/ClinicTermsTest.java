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
        assertEquals("[가벼움] 왼쪽 뒷다리 발목 관절 · 긁히거나 쓸린 상처", x("좌후 구절부 찰과상"));   // 좌후 = 왼쪽 뒷다리
        assertEquals("[지켜볼 것] 오른쪽 앞다리 · 발목 관절을 삠", x("우전구절염좌"));
        assertEquals("[주의] 관절 내시경 수술 뒤 관리", x("술후처치(관절경이용술)"));             // 수술 이름이 술후처치보다 먼저
        assertEquals("[가벼움] 왼쪽 팔꿈치 · 부딪혀 생긴 상처", x("좌주두부 좌창"));
        assertTrue(x("좌후두편마비").startsWith("[주의] 왼쪽 · 목구멍"));                        // 좌후두 ≠ 왼쪽 뒷다리
    }

    @Test
    void twoNamesTakeTheHigherLevel() {
        String s = x("운동기인성 피로회복 · 교돌상");
        assertTrue(s.startsWith("[가벼움] 훈련·경주 뒤 피로"), s);
        assertTrue(s.contains(" / 달리다 다른 다리에"), s);
    }

    @Test
    void routineAndUnknown() {
        assertEquals("[일상 관리] 처치·편자 박기·이동 때 말을 안정시키는 진정제", x("진정(장제)"));
        assertTrue(x("장제(편자 관리)").startsWith("[일상 관리] 편자"));
        assertNull(ClinicTerms.explain("무슨병"));
        assertNull(ClinicTerms.explain(null));
    }
}
