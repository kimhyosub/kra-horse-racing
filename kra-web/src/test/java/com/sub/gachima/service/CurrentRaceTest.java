package com.sub.gachima.service;

import com.sub.gachima.domain.Race;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;

/** 경마장 버튼: 오늘이면 다음에 출발할 경주로, 아니면 1경주로 */
class CurrentRaceTest {

    private static Race r(int no, String st) { Race x = new Race(); x.setRcNo(no); x.setStTime(st); return x; }

    private static final List<Race> DAY = Arrays.asList(r(1, "10:35"), r(2, "11:10"), r(3, "11:45"), r(4, "12:20"));

    @Test
    void today() {
        assertEquals(1, RaceService.currentRace("20261205", DAY, LocalDateTime.of(2026, 12, 5, 9, 0)));    // 첫 경주 전
        assertEquals(2, RaceService.currentRace("20261205", DAY, LocalDateTime.of(2026, 12, 5, 11, 0)));   // 1R 끝, 2R 전
        assertEquals(2, RaceService.currentRace("20261205", DAY, LocalDateTime.of(2026, 12, 5, 11, 12)));  // 출발 직후 3분은 그 경주
        assertEquals(3, RaceService.currentRace("20261205", DAY, LocalDateTime.of(2026, 12, 5, 11, 14)));
        assertEquals(1, RaceService.currentRace("20261205", DAY, LocalDateTime.of(2026, 12, 5, 18, 0)));   // 다 끝남
    }

    @Test
    void otherDays() {
        assertEquals(1, RaceService.currentRace("20261206", DAY, LocalDateTime.of(2026, 12, 5, 11, 0)));   // 내일
        assertEquals(1, RaceService.currentRace("20261204", DAY, LocalDateTime.of(2026, 12, 5, 11, 0)));   // 어제
        assertEquals(1, RaceService.currentRace("20261205", Arrays.asList(), LocalDateTime.of(2026, 12, 5, 11, 0)));
    }
}
