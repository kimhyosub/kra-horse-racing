package com.sub.gachima.telegram;

import com.sub.gachima.domain.DayInput;
import com.sub.gachima.domain.Repositories.DayInputRepository;
import com.sub.gachima.service.ImportService;
import com.sub.gachima.service.ScreenshotReader;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Bean;
import org.springframework.core.io.ClassPathResource;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.web.servlet.MockMvc;

import java.time.*;
import java.util.List;
import java.util.stream.Collectors;

import static org.hamcrest.Matchers.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** 자동 스크린샷 API: 토큰, 찍을 시각(출발 10·3분 전), 배당 화면 저장, 다른 경주 화면이면 저장하지 않고 알림 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:shot;DB_CLOSE_DELAY=-1",
        "gachima.import-dir=target/test-import-shot",
        "gachima.auto-import=false",
        "gachima.telegram.chats=111",
        "gachima.shot.token=test-shot-token",
        "gachima.public-url=https://gachima.example.com"})
@AutoConfigureMockMvc
class ShotApiTest {

    @TestConfiguration
    static class FixedClock {
        @Bean Clock clock() { return Clock.fixed(ZonedDateTime.of(2026, 11, 15, 10, 0, 0, 0, ZoneId.of("Asia/Seoul")).toInstant(), ZoneId.of("Asia/Seoul")); }
    }

    static final String TOKEN = "X-Gachima-Token";

    @Autowired MockMvc mvc;
    @Autowired ImportService importService;
    @Autowired DayInputRepository inputs;
    @MockBean TelegramClient tg;
    @MockBean ScreenshotReader reader;

    @BeforeEach
    void setUp() throws Exception {
        importService.importFile(new ClassPathResource("day-20261115.json").getFile());
        when(tg.isEnabled()).thenReturn(true);
        when(reader.isEnabled()).thenReturn(true);
    }

    private MockMultipartFile png() { return new MockMultipartFile("file", "shot.png", "image/png", new byte[]{1, 2, 3}); }

    @Test
    void tokenRequiredAndSchedule() throws Exception {
        mvc.perform(get("/api/shot/schedule")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/shot/schedule").header(TOKEN, "wrong")).andExpect(status().isUnauthorized());
        mvc.perform(multipart("/api/shot").file(png()).param("meet", "1").param("rc", "7")).andExpect(status().isUnauthorized());
        mvc.perform(post("/api/shot")).andExpect(status().isUnauthorized());                       // 빈 요청도 토큰 먼저
        mvc.perform(post("/api/shot").header(TOKEN, "test-shot-token")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/shot/schedule").header(TOKEN, "test-shot-token"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.date").value("20261115"))
                .andExpect(jsonPath("$.minutesBefore[0]").value(10))
                .andExpect(jsonPath("$.races[?(@.meet == 1 && @.rc == 1)].stTime", hasItem("10:35")))
                .andExpect(jsonPath("$.races[?(@.meet == 1 && @.rc == 1)].captureAt[0]", hasItem("10:25")))   // 출발 10분 전
                .andExpect(jsonPath("$.races[?(@.meet == 1 && @.rc == 1)].captureAt[1]", hasItem("10:32")));  // 출발 3분 전
    }

    @Test
    void savesOddsAndTellsTelegram() throws Exception {
        ScreenshotReader.Reading r = new ScreenshotReader.Reading();
        r.raceNoSeen = 7; r.meetSeen = "서울";
        double[] odds = {8.7, 13.8, 3.9, 10, 7, 13.1, 15.6, 15.4, 20.5, 4.1, 15.7};
        for (int i = 0; i < odds.length; i++) r.odds.put(i + 1, odds[i]);
        when(reader.read(anyList(), eq("서울"), eq(7), anyMap())).thenReturn(r);

        mvc.perform(multipart("/api/shot").file(png()).file(png()).header(TOKEN, "test-shot-token").param("meet", "1").param("rc", "7"))   // 맨 위 + 스크롤한 표
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.ok").value(true))
                .andExpect(jsonPath("$.race", containsString("서울 7R")));
        List<DayInput> saved = inputs.findAll().stream().filter(x -> "auto:pc".equals(x.getCreatedBy())).collect(Collectors.toList());
        assertEquals(1, saved.size());
        verify(tg).sendMessage(eq(111L), contains("자동 캡처로 서울 7R"), isNull());
        verify(reader).read(argThat(l -> l.size() == 2), eq("서울"), eq(7), anyMap());
    }

    @Test
    void wrongScreenNotSaved() throws Exception {
        ScreenshotReader.Reading r = new ScreenshotReader.Reading();
        r.raceNoSeen = 6; r.odds.put(1, 3.0); r.odds.put(2, 4.0);
        when(reader.read(anyList(), anyString(), eq(5), anyMap())).thenReturn(r);
        long before = inputs.count();

        mvc.perform(multipart("/api/shot").file(png()).header(TOKEN, "test-shot-token").param("meet", "1").param("rc", "5"))
                .andExpect(status().isUnprocessableEntity())
                .andExpect(jsonPath("$.ok").value(false))
                .andExpect(jsonPath("$.message", containsString("6R")));
        assertEquals(before, inputs.count());
        verify(tg).sendMessage(eq(111L), contains("⚠️ 자동 캡처"), isNull());
        // 경주 번호는 안 보이고 말 이름이 다른 경주 것이면 저장 안 함
        ScreenshotReader.Reading other = new ScreenshotReader.Reading();
        other.odds.put(1, 3.0); other.odds.put(2, 4.0); other.names.put(1, "없는말하나"); other.names.put(2, "없는말둘");
        when(reader.read(anyList(), anyString(), eq(4), anyMap())).thenReturn(other);
        mvc.perform(multipart("/api/shot").file(png()).header(TOKEN, "test-shot-token").param("meet", "1").param("rc", "4"))
                .andExpect(status().isUnprocessableEntity())
                .andExpect(jsonPath("$.message", containsString("말 이름")));
        assertEquals(before, inputs.count());
        mvc.perform(multipart("/api/shot").file(new MockMultipartFile("file", "a.txt", "text/plain", new byte[]{1}))
                        .header(TOKEN, "test-shot-token").param("meet", "1").param("rc", "5"))
                .andExpect(status().isBadRequest());
    }
}
