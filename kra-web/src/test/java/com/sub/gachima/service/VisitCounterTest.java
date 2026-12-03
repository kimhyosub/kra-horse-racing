package com.sub.gachima.service;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** 방문 통계 분류: 화면 이름, 경주, 유입 경로 */
class VisitCounterTest {

    @Test
    void pages() {
        assertEquals("홈", VisitCounter.page("/", null));
        assertEquals("경주 · 전날 예상", VisitCounter.page("/r/20261205/1/7", null));
        assertEquals("경주 · 당일 분석", VisitCounter.page("/r/20261205/1/7", "day"));
        assertEquals("경주 · 말 비교", VisitCounter.page("/r/20261205/1/7/compare", null));
        assertEquals("경주 · 점수표", VisitCounter.page("/r/20261205/1/7/score", null));
        assertEquals("가이드 · body-weight", VisitCounter.page("/guide/body-weight", null));
        assertNull(VisitCounter.page("/admin/visits", null));
        assertNull(VisitCounter.page("/favicon.ico", null));
        assertNull(VisitCounter.page("/css/gachima.css", null));
        assertEquals("20261205/1/7", VisitCounter.race("/r/20261205/1/7/compare"));
        assertNull(VisitCounter.race("/stats"));
    }

    @Test
    void sources() {
        assertEquals("직접 방문 (주소·즐겨찾기·앱)", VisitCounter.source(null, "gachima.co.kr"));
        assertNull(VisitCounter.source("https://gachima.co.kr/stats", "gachima.co.kr"));          // 사이트 안 이동
        assertEquals("네이버 검색", VisitCounter.source("https://m.search.naver.com/search.naver?query=경마", "gachima.co.kr"));
        assertEquals("네이버 블로그", VisitCounter.source("https://m.blog.naver.com/gachima/1", "gachima.co.kr"));
        assertEquals("인스타그램", VisitCounter.source("https://l.instagram.com/?u=x", "gachima.co.kr"));
        assertEquals("텔레그램", VisitCounter.source("https://t.me/gachima_kr", "gachima.co.kr"));
        assertEquals("구글", VisitCounter.source("https://www.google.com/", "gachima.co.kr"));
        assertEquals("example.com", VisitCounter.source("https://example.com/a", "gachima.co.kr"));
    }
}
