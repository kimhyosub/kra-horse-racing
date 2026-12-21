package com.sub.gachima;

import com.sub.gachima.service.ImportService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.core.io.ClassPathResource;
import org.springframework.test.web.servlet.MockMvc;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** 공개 베타(기본): 보기는 로그인 없이, 입력·관리는 로그인. 방문자에게는 입력자·입력 버튼이 안 보인다 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:public;DB_CLOSE_DELAY=-1",
        "gachima.import-dir=target/test-import-public",
        "gachima.auto-import=false",
        "gachima.ads.client=",   // 서버 환경변수에 ID가 있어도 '없을 때'를 시험
        "gachima.login.user=sub",
        "gachima.login.password=test-pass-123"})
@AutoConfigureMockMvc
class PublicBetaTest {

    @Autowired MockMvc mvc;
    @Autowired ImportService importService;

    @BeforeEach
    void load() throws Exception {
        importService.importFile(new ClassPathResource("day-20261115.json").getFile());
    }

    @Test
    void visitorsCanReadOnly() throws Exception {
        for (String u : new String[]{"/r/20261115/1/7", "/r/20261115/1/7/score", "/stats", "/model", "/about"})
            mvc.perform(get(u)).andExpect(status().isOk())
                    .andExpect(content().string(containsString("1336")))          // 바닥글 고지
                    .andExpect(content().string(containsString("instagram.com/gachima_kr"))) // 바닥글 SNS
                    .andExpect(content().string(containsString("관리자 로그인")))
                    .andExpect(content().string(not(containsString("로그아웃"))));
        mvc.perform(get("/favicon.ico")).andExpect(status().isOk());   // 네이버 등 검색 로봇이 찾는 아이콘
        mvc.perform(get("/robots.txt")).andExpect(status().isOk()).andExpect(content().string(containsString("Disallow: /admin")));
        mvc.perform(get("/sitemap.xml")).andExpect(status().isOk());
        mvc.perform(get("/ads.txt")).andExpect(status().isNotFound());   // 애드센스 ID 없으면 없음
        mvc.perform(get("/admin")).andExpect(status().is3xxRedirection()).andExpect(redirectedUrlPattern("**/login"));
        mvc.perform(post("/r/20261115/1/7/input").with(csrf()).param("odds_1", "3.0").param("odds_2", "4.0"))
                .andExpect(status().is3xxRedirection()).andExpect(redirectedUrlPattern("**/login"));
        mvc.perform(get("/about")).andExpect(content().string(containsString("참고용 분석")))
                .andExpect(content().string(containsString("마권 판매·대행·알선 없음")))       // 첫 화면에 무료·무관·판매 없음
                .andExpect(content().string(containsString("19세 미만은 마권을 살 수 없습니다")))
                .andExpect(content().string(containsString("href=\"tel:1336\"")))
                .andExpect(content().string(containsString("id=\"privacy\"")))
                .andExpect(content().string(containsString("/guide/expected-value")))
                .andExpect(content().string(not(containsString("인기 1위"))));
        mvc.perform(get("/about").param("from", "home")).andExpect(content().string(containsString("지금은 보여 줄 경주가 없어")));
    }

    @Test
    void visitorsDoNotSeeWhoEntered() throws Exception {
        mvc.perform(post("/r/20261115/1/7/input").with(csrf()).with(user("운영자").roles("ADMIN"))
                        .param("track", "양호").param("odds_1", "3.0").param("odds_2", "4.0").param("odds_3", "6.0"))
                .andExpect(status().is3xxRedirection());
        String page = mvc.perform(get("/r/20261115/1/7").param("mode", "day"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("마지막 입력")))
                .andExpect(content().string(not(containsString("운영자"))))
                .andExpect(content().string(not(containsString("배당·마체중 입력"))))
                .andReturn().getResponse().getContentAsString();
        // 입력 경로(텔레그램 등)는 본문에 안 보인다. 바닥글의 "텔레그램 채널" 링크는 공개 안내라 괜찮다.
        org.junit.jupiter.api.Assertions.assertFalse(page.substring(0, page.indexOf("<footer")).contains("텔레그램"));
        mvc.perform(get("/r/20261115/1/7").param("mode", "day").with(user("운영자").roles("ADMIN")))
                .andExpect(content().string(containsString("운영자")));
    }
}
