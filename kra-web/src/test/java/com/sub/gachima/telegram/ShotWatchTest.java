package com.sub.gachima.telegram;

import com.sub.gachima.service.RaceService;
import com.sub.gachima.service.RaceService.RaceRef;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.time.*;
import java.util.*;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

/** 자동 캡처 끊김 감시: 안 오면 한 번 알리고, 다시 오면 알리고, 출발 변경·서버 재시작에 헛알림이 없어야 한다 */
class ShotWatchTest {

    /** 시각을 옮길 수 있는 시계 */
    static class Hand extends Clock {
        Instant at = at("08:00");
        static Instant at(String hhmm) { return LocalDate.of(2026, 11, 15).atTime(LocalTime.parse(hhmm)).atZone(ShotWatch.KST).toInstant(); }
        @Override public ZoneId getZone() { return ShotWatch.KST; }
        @Override public Clock withZone(ZoneId z) { return this; }
        @Override public Instant instant() { return at; }
    }

    final Hand clock = new Hand();
    final RaceService races = mock(RaceService.class);
    final TelegramBot bot = mock(TelegramBot.class);
    final List<RaceRef> today = new ArrayList<>();

    private RaceRef race(int rc, String st) {
        RaceRef r = new RaceRef();
        r.date = "20261115"; r.meet = 1; r.meetName = "서울"; r.rcNo = rc; r.stTime = st;
        today.add(r);
        when(races.racesOn("20261115")).thenReturn(today);
        return r;
    }

    private ShotWatch watch() { return new ShotWatch(races, bot, "t", true, Optional.of(clock)); }

    private void run(ShotWatch w, String from, String to) {
        for (Instant t = Hand.at(from); !t.isAfter(Hand.at(to)); t = t.plusSeconds(60)) { clock.at = t; w.check(); }
    }

    private List<String> sent(int count) {
        ArgumentCaptor<String> c = ArgumentCaptor.forClass(String.class);
        verify(bot, times(count)).tellAll(c.capture());
        return c.getAllValues();
    }

    @Test
    void alertsOnceThenTellsWhenBack() {
        race(1, "10:35"); race(2, "11:05"); race(3, "11:35");
        ShotWatch w = watch();
        run(w, "09:00", "10:32");
        sent(0);
        run(w, "10:33", "11:20");
        assertTrue(sent(1).get(0).contains("서울 1R(10:35 출발)"));
        w.received("20261115", 1, 3);
        assertTrue(sent(2).get(1).contains("다시 들어옵니다"));
        run(w, "11:21", "11:50");
        sent(2);
    }

    @Test
    void quietWhenPhotosArriveAndFollowsNewStartTime() {
        RaceRef r = race(10, "17:55");
        ShotWatch w = watch();
        w.received("20261115", 1, 10);
        run(w, "17:00", "17:58");
        r.stTime = "18:05";
        run(w, "17:59", "18:15");
        sent(0);
    }

    @Test
    void noFalseAlarmAfterRestartOrWithoutToken() {
        race(1, "10:35");
        clock.at = Hand.at("10:25");            // 캡처 시간 도중에 서버가 켜짐
        run(watch(), "10:26", "10:45");
        clock.at = Hand.at("08:00");
        run(new ShotWatch(races, bot, "", true, Optional.of(clock)), "09:00", "10:45");
        sent(0);
    }
}
