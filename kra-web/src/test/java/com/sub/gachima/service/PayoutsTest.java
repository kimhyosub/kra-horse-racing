package com.sub.gachima.service;

import org.junit.jupiter.api.Test;

import java.util.*;

import static org.junit.jupiter.api.Assertions.*;

/** 맞은 조합 확정 배당: 승식 순서, 조합 표기, 1,000원 환산 */
class PayoutsTest {

    @Test
    void buildsRowsInPoolOrder() {
        Map<String, Object> div = new LinkedHashMap<>();
        div.put("단승", 8.7); div.put("복승", 31.2); div.put("쌍승", 58.4); div.put("삼복승", 96.1); div.put("삼쌍승", 1612.5);
        Map<String, Object> bk = new LinkedHashMap<>(); bk.put("2-3", 3.4); bk.put("1-3", 6.1); bk.put("1-2", 5.2);
        Map<String, Object> pl = new LinkedHashMap<>(); pl.put("3", 2.6); pl.put("2", 1.4); pl.put("1", 1.9);
        div.put("복연", bk); div.put("연승", pl);
        List<RaceService.Payout> p = RaceService.payouts(Arrays.asList(3, 2, 1), div);
        StringBuilder s = new StringBuilder();
        for (RaceService.Payout x : p) s.append(x.type).append(' ').append(x.combo).append(' ').append(x.getOddsText()).append('|');
        assertEquals("단승 3 8.7배|연승 3번 2.6배|연승 2번 1.4배|연승 1번 1.9배|복승 2-3 31.2배|쌍승 3→2 58.4배|"
                + "복연승 2-3 3.4배|복연승 1-3 6.1배|복연승 1-2 5.2배|삼복승 1-2-3 96.1배|삼쌍승 3→2→1 1,612.5배|", s.toString());
        assertEquals("1,612,500원", p.get(p.size() - 1).getWonText());
    }

    @Test
    void emptyWithoutResultOrDiv() {
        assertTrue(RaceService.payouts(Arrays.asList(3, 2), Collections.singletonMap("단승", 8.7)).isEmpty());
        assertTrue(RaceService.payouts(Arrays.asList(3, 2, 1), Collections.emptyMap()).isEmpty());
        Map<String, Object> only = new HashMap<>(); only.put("연승", Collections.singletonMap("3", 2.6));
        assertEquals(1, RaceService.payouts(Arrays.asList(3, 2, 1), only).size());   // 연승만 있어도 (승식 배당 수집 전)
    }
}
