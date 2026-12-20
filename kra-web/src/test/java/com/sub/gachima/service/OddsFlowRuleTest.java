package com.sub.gachima.service;

import org.junit.jupiter.api.Test;

import java.util.*;

import static com.sub.gachima.service.OddsFlowService.Kind.*;
import static org.junit.jupiter.api.Assertions.*;

class OddsFlowRuleTest {

    @Test
    void buckets() {
        assertEquals(0, OddsFlowService.bucket(14.4));
        assertEquals(1, OddsFlowService.bucket(9.5));
        assertEquals(2, OddsFlowService.bucket(4.2));
        assertEquals(2, OddsFlowService.bucket(0));
        assertEquals(-1, OddsFlowService.bucket(-0.5));    // 출발 뒤
        assertEquals(-1, OddsFlowService.bucket(90));      // 너무 이름
    }

    @Test
    void kinds() {
        assertEquals(EnumSet.of(JUMP, ENTER, UP, ALL), OddsFlowService.kinds(10, 2, 30, 4));
        // 4위 → 3위는 진입이지만 크게 오른 것은 아니다
        assertEquals(EnumSet.of(ENTER, STEADY, ALL), OddsFlowService.kinds(4, 3, 6, 5.5));
        assertEquals(EnumSet.of(DOWN, ALL), OddsFlowService.kinds(2, 6, 4, 12));
        assertEquals(EnumSet.of(STAY, STEADY, ALL), OddsFlowService.kinds(2, 3, 4, 4.4));
        // 두수가 적어 순위가 덜 움직여도 배당이 크게 내리면 오른 말
        assertEquals(EnumSet.of(STAY, UP, ALL), OddsFlowService.kinds(3, 2, 8, 5));
    }

    @Test
    void sameOddsSameRank() {
        Map<Integer, Double> o = new HashMap<>();
        o.put(1, 3.0); o.put(2, 3.0); o.put(3, 5.0);
        Map<Integer, Integer> r = OddsFlowService.ranks(o, o.keySet());
        assertEquals(1, (int) r.get(1));
        assertEquals(1, (int) r.get(2));
        assertEquals(3, (int) r.get(3));
    }
}
