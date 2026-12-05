package com.sub.gachima.service;

import org.junit.jupiter.api.Test;

import java.time.LocalTime;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/** 홈 '곧 출발': 경마장마다 아직 출발 안 한 첫 경주, 출발 시각 순 */
class HomeNextTest {

    private static HomeService.Row row(int no, String st, boolean finished) {
        HomeService.Row r = new HomeService.Row(); r.rcNo = no; r.stTime = st; r.finished = finished; return r;
    }

    @Test
    void picksFirstNotStartedPerMeet() {
        HomeService.MeetBlock seoul = new HomeService.MeetBlock();
        seoul.rows.addAll(Arrays.asList(row(5, "14:00", true), row(6, "14:35", false), row(7, "15:10", false)));
        HomeService.MeetBlock jeju = new HomeService.MeetBlock();
        jeju.rows.addAll(Arrays.asList(row(3, "14:20", false), row(4, "14:50", false)));
        List<HomeService.Row> out = new ArrayList<>();
        HomeService.markNext(Arrays.asList(seoul, jeju), LocalTime.of(14, 22), out);
        assertEquals(2, out.size());
        assertEquals(3, out.get(0).rcNo);            // 제주 3R: 2분 전 출발 → 아직 '지금 출발'
        assertEquals("지금 출발", out.get(0).getLeftText());
        assertEquals(6, out.get(1).rcNo);            // 서울 6R: 13분 뒤
        assertEquals("13분 뒤", out.get(1).getLeftText());
        assertEquals(6, seoul.getGoRc());
        assertTrue(seoul.rows.get(1).next);
        assertFalse(seoul.rows.get(2).next);
    }

    @Test
    void nothingLeft() {
        HomeService.MeetBlock b = new HomeService.MeetBlock();
        b.rows.addAll(Arrays.asList(row(1, "10:35", true), row(2, "11:10", false)));
        List<HomeService.Row> out = new ArrayList<>();
        HomeService.markNext(Arrays.asList(b), LocalTime.of(18, 0), out);
        assertTrue(out.isEmpty());
        assertEquals(1, b.getGoRc());
    }
}
