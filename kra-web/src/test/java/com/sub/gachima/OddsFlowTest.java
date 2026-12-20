package com.sub.gachima;

import com.sub.gachima.domain.DayInput;
import com.sub.gachima.domain.Entry;
import com.sub.gachima.domain.Race;
import com.sub.gachima.domain.Repositories.DayInputRepository;
import com.sub.gachima.domain.Repositories.MeetDayRepository;
import com.sub.gachima.domain.Repositories.RaceRepository;
import com.sub.gachima.service.ImportService;
import com.sub.gachima.service.OddsFlowService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.core.io.ClassPathResource;
import org.springframework.security.test.context.support.WithAnonymousUser;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.anonymous;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** 배당 흐름: 출발 15·5분 전 저장분 비교, 주인만 보기 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:oddsflow;DB_CLOSE_DELAY=-1",
        "gachima.import-dir=target/test-import-flow",
        "gachima.auto-import=false"})
@AutoConfigureMockMvc
class OddsFlowTest {

    @Autowired MockMvc mvc;
    @Autowired ImportService importService;
    @Autowired MeetDayRepository meetDays;
    @Autowired RaceRepository races;
    @Autowired DayInputRepository inputs;
    @Autowired OddsFlowService flows;

    @Test
    @WithAnonymousUser
    void hiddenFromVisitors() throws Exception {
        mvc.perform(get("/admin/flow")).andExpect(status().is3xxRedirection());
    }

    @Test
    @WithMockUser(username = "friend", roles = "INPUT")
    void hiddenFromInputUsers() throws Exception {
        mvc.perform(get("/admin/flow")).andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void flowAndRecord() throws Exception {
        importService.importFile(new ClassPathResource("day-20261115.json").getFile());
        Race race = races.findByMeetDayAndRcNo(meetDays.findByRaceDateAndMeet("20261115", 1).orElseThrow(AssertionError::new), 7)
                .orElseThrow(AssertionError::new);
        String[] hm = race.getStTime().split(":");
        LocalDateTime start = LocalDate.parse("20261115", DateTimeFormatter.BASIC_ISO_DATE)
                .atTime(LocalTime.of(Integer.parseInt(hm[0].trim()), Integer.parseInt(hm[1].trim().substring(0, 2))));

        // 3번: 15분 전 10위 → 5분 전 1위. 출발 뒤 입력은 쓰지 않는다
        save(race, start.minusMinutes(15), "{\"1\":2,\"2\":3,\"3\":30,\"4\":4,\"5\":5,\"6\":6,\"7\":7,\"8\":8,\"9\":9,\"10\":10,\"11\":40}");
        save(race, start.minusMinutes(5), "{\"1\":3,\"2\":4,\"3\":2,\"4\":5,\"5\":6,\"6\":7,\"7\":8,\"8\":9,\"9\":10,\"10\":11,\"11\":41}");
        save(race, start.plusMinutes(2), "{\"1\":99,\"2\":2}");

        OddsFlowService.Page p = flows.page("20261115");
        OddsFlowService.RaceFlow f = p.flows.get(0);
        assertEquals(2, f.columns.size());
        OddsFlowService.Row three = f.rows.stream().filter(r -> r.no == 3).findFirst().orElseThrow(AssertionError::new);
        assertEquals("10위 → 1위", three.getMove());
        assertTrue(three.kinds.contains(OddsFlowService.Kind.ENTER));
        assertTrue(three.hit);
        assertEquals(1, p.races);
        assertEquals(1, three.record.n);
        assertEquals(1, three.record.hits);

        mvc.perform(get("/admin/flow")).andExpect(status().isOk())
                .andExpect(content().string(containsString("15분 전")))
                .andExpect(content().string(containsString("10위 → 1위")))
                .andExpect(content().string(containsString("크게 올라 3위 안 · 1번 중 1번")));
        mvc.perform(get("/r/20261115/1/7")).andExpect(content().string(containsString("/admin/flow?date=20261115#r1-7")));
        mvc.perform(get("/r/20261115/1/7").with(anonymous())).andExpect(status().isOk())
                .andExpect(content().string(not(containsString("/admin/flow"))));
    }

    private void save(Race race, LocalDateTime at, String odds) {
        DayInput in = new DayInput();
        in.setRace(race);
        in.setTrack("건조");
        in.setOddsJson(odds);
        in.setBwdJson("{}");
        in.setSource("manual");
        in.setCreatedAt(at);
        inputs.save(in);
    }
}
