package com.sub.gachima;

import com.sub.gachima.service.VisitCounter;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** 방문 통계(자체) + 구글·네이버 애널리틱스 스크립트 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:visit;DB_CLOSE_DELAY=-1",
        "gachima.import-dir=target/test-import-visit",
        "gachima.auto-import=false",
        "gachima.login.user=sub",
        "gachima.login.password=test-pass-123",
        "gachima.analytics.ga4=G-TEST123",
        "gachima.analytics.naver-wa=abc123"})
@AutoConfigureMockMvc
class VisitTest {

    @Autowired MockMvc mvc;
    @Autowired VisitCounter counter;

    private static final String PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1 Mobi";

    @Test
    void analyticsScriptsAndPrivacyNote() throws Exception {
        // 이 테스트 DB 에는 경주가 없어 "/" 는 /about 으로 넘어간다 — 스크립트는 모든 공개 화면에 같다
        mvc.perform(get("/about")).andExpect(status().isOk())
                .andExpect(content().string(containsString("googletagmanager.com/gtag/js?id=G-TEST123")))
                .andExpect(content().string(containsString("wcs_add[\"wa\"]=\"abc123\"")));
        mvc.perform(get("/about"))
                .andExpect(content().string(containsString("Google 애널리틱스")))
                .andExpect(content().string(containsString("IP 주소는 저장하지 않습니다")));
    }

    @Test
    void countsPublicPagesNotBotsOrAdmin() throws Exception {
        mvc.perform(get("/about").header("User-Agent", PHONE).header("Referer", "https://m.search.naver.com/search.naver?query=x")).andExpect(status().isOk());
        mvc.perform(get("/stats").header("User-Agent", PHONE).header("Referer", "http://localhost/")).andExpect(status().isOk());
        mvc.perform(get("/guide").header("User-Agent", "Mozilla/5.0 (compatible; Googlebot/2.1)")).andExpect(status().isOk());
        counter.flush();
        mvc.perform(get("/admin/visits").with(user("sub").roles("ADMIN"))).andExpect(status().isOk())
                .andExpect(content().string(containsString("네이버 검색")))
                .andExpect(content().string(containsString("성적 (검증 리포트)")))
                .andExpect(content().string(containsString("이용안내")))
                .andExpect(content().string(not(containsString("가이드 목록"))));       // 봇은 안 셈
        mvc.perform(get("/admin/visits")).andExpect(status().is3xxRedirection());       // 관리자만
    }
}
