package com.sub.gachima;

import com.sub.gachima.service.ImportScanner;
import com.sub.gachima.service.ImportService;
import org.junit.jupiter.api.Test;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.core.io.ClassPathResource;
import org.springframework.test.web.servlet.MockMvc;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** 불러오기 → 전날 예상 화면 → 당일 입력 → 당일 분석 화면 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:gachima;DB_CLOSE_DELAY=-1",
        "gachima.import-dir=target/test-import",
        "gachima.auto-import=false"})
@AutoConfigureMockMvc
@WithMockUser(roles = "ADMIN")
class WebFlowTest {

    @Autowired MockMvc mvc;
    @Autowired ImportService importService;
    @Autowired ImportScanner scanner;

    @Test
    void preThenDay() throws Exception {
        importService.importFile(new ClassPathResource("day-20261115.json").getFile());

        // 첫 화면: 가장 가까운 경주일(여기선 지난 15일) 요약과 경주별 가치마 1위
        mvc.perform(get("/")).andExpect(status().isOk())
                .andExpect(content().string(containsString("2026년 11월 15일 (일)")))
                .andExpect(content().string(containsString("오늘 경주를 이렇게 봅니다")))
                .andExpect(content().string(containsString("모델 1위 확률이 30%를 넘는 경주는")))
                .andExpect(content().string(containsString("href=\"/r/20261115/1/7")))
                .andExpect(content().string(containsString("class=\"hm-row")))
                .andExpect(content().string(containsString("경마 예상 · 11월 15일(일) 서울(과천)")))
                .andExpect(content().string(containsString("부산경남·제주 경마 경주마다")));

        mvc.perform(get("/r/20261115/1/7"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("전날 예상 5두")))
                .andExpect(content().string(containsString("전날 예상 읽는 법")))
                .andExpect(content().string(containsString("포인트아이")))
                .andExpect(content().string(containsString("7전 2승 · 입상 4 · 최근 1·4·1·2·4착 · 28일 만")))
                .andExpect(content().string(containsString("최근 성적 좋음")))
                .andExpect(content().string(containsString("마스터플랜")))
                .andExpect(content().string(containsString("맞은 조합 확정 배당")))     // 결과가 있는 경주
                .andExpect(content().string(containsString("3→2→1")))
                .andExpect(content().string(containsString("612.5배")))
                .andExpect(content().string(containsString("2-3")));

        mvc.perform(post("/r/20261115/1/7/input").with(csrf())
                        .param("track", "다습")
                        .param("odds_1", "8.7").param("bwd_1", "0")
                        .param("odds_2", "13.8").param("bwd_2", "-1")
                        .param("odds_3", "3.9").param("bwd_3", "0")
                        .param("odds_4", "10").param("bwd_4", "+1")
                        .param("odds_5", "7").param("bwd_5", "6")
                        .param("odds_6", "13.1").param("bwd_6", "-1")
                        .param("odds_7", "15.6").param("bwd_7", "4")
                        .param("odds_8", "15.4").param("bwd_8", "-7")
                        .param("odds_9", "20.5").param("bwd_9", "6")
                        .param("odds_10", "4.1").param("bwd_10", "2")
                        .param("odds_11", "15.7").param("bwd_11", "8"))
                .andExpect(redirectedUrl("/r/20261115/1/7?mode=day"));

        mvc.perform(get("/r/20261115/1/7").param("mode", "day"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("★ 8번 15.4배")))
                .andExpect(content().string(containsString("1.31")))
                .andExpect(content().string(containsString("당일 분석 읽는 법")))
                .andExpect(content().string(containsString("가치마 총평")))
                .andExpect(content().string(containsString("순서까지 맞을 확률")))
                .andExpect(content().string(containsString("확률 높은 상위 5조합")))
                .andExpect(content().string(containsString("5조합 합친 확률")))
                .andExpect(content().string(containsString("승식별 추천")))
                .andExpect(content().string(containsString("모델 기준 단승")))
                .andExpect(content().string(containsString("삼쌍승")))
                .andExpect(content().string(containsString("배당이 보는 확률")))
                .andExpect(content().string(containsString("당일 1·2·3위")))
                .andExpect(content().string(containsString("→ 1.10 이상, ★ 가치마")))
                .andExpect(content().string(containsString("<section class=\"vbox\"")))      // 판정 상자 먼저 (★ 있음 = 금색)
                .andExpect(content().string(containsString("<span class=\"vodds\">15.4배</span>")))
                .andExpect(content().string(containsString("이 경주 더 보기")));

        // 점수표
        mvc.perform(get("/r/20261115/1/7/score"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("점수표 읽는 법")))
                .andExpect(content().string(containsString("class=\"picker\"")))                 // 다른 경주 화면과 같은 머리
                .andExpect(content().string(containsString("href=\"/r/20261115/1/6/score\"")))   // 경주 번호를 누르면 그 경주 점수표
                .andExpect(content().string(containsString("확정 착순")))
                .andExpect(content().string(containsString("최근 성적")))
                .andExpect(content().string(containsString("1·4·1착")))
                .andExpect(content().string(containsString("기대값")));

        // 말 비교: 기록·수치를 항목별 표로 (점수 없음)
        mvc.perform(get("/r/20261115/1/7/compare"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("href=\"/r/20261115/1/6/compare\"")))  // 경주 번호를 누르면 그 경주 비교
                .andExpect(content().string(containsString("속도 · 오늘 1700m")))
                .andExpect(content().string(containsString("핸디캡 · 국6등급 · 연령오픈")))   // 경주 조건 안내
                .andExpect(content().string(containsString("핸디캡 경주: 레이팅이 높은")))
                .andExpect(content().string(containsString("1:12.4")))          // 같은 거리 최고 기록
                .andExpect(content().string(containsString("최고보다 1.2초 느림")))  // 같은 거리 최근 3번 평균
                .andExpect(content().string(containsString("오늘 거리 환산")))
                .andExpect(content().string(containsString("1:52.0")))          // 1200m 직전 기록을 1700m 로 환산
                .andExpect(content().string(containsString("1200m 기록 → 1700m")))
                .andExpect(content().string(containsString("12전 2-1-3")))      // 통산 전적
                .andExpect(content().string(containsString("1억 6,500만")))     // 통산 상금
                .andExpect(content().string(containsString("3,500만")))         // 최근 거래가
                .andExpect(content().string(containsString("인후두염")))        // 진료 기록
                .andExpect(content().string(containsString("2026.09.01")))      // 진료 기록 전체 목록
                .andExpect(content().string(containsString("출전마 2두 중 1두 기록 있음")))
                .andExpect(content().string(containsString("cp-spark")))        // 마체중 흐름
                .andExpect(content().string(containsString("data-g=\"speed\"")))  // 보고 싶은 묶음 고르기
                .andExpect(content().string(containsString("class=\"best\"")))
                .andExpect(content().string(containsString("3전 · 10.18")))      // 날짜는 10.18 (a/b 꼴은 횟수와 헷갈려서)
                .andExpect(content().string(containsString("data-core=\"1\"")))  // 처음엔 기본 칸만
                .andExpect(content().string(containsString("class=\"cpx-sort\"")))  // 정렬은 버튼(키보드로도)
                .andExpect(content().string(containsString("<em class=\"est\">추정</em>")));  // 모델 추정 칸 표시
        mvc.perform(get("/r/20261115/1/7")).andExpect(content().string(containsString("/r/20261115/1/7/compare")))
                .andExpect(content().string(containsString("전개 · 선행형 2두")))                  // 전개 안내
                .andExpect(content().string(containsString("선두 후보 1번 이클립스서니 45%")));
        mvc.perform(get("/r/20261115/1/7/compare")).andExpect(content().string(containsString("선두 확률")));

        // 가중치
        mvc.perform(get("/model").param("date", "20261115").param("meet", "1"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("전날 예상 모델")))
                .andExpect(content().string(containsString("배당 반영")))
                .andExpect(content().string(containsString("나이가 어릴수록 유리")));
        mvc.perform(get("/model").param("date", "20261115").param("meet", "1"))
                .andExpect(content().string(containsString("<h1>모델 가중치</h1>")))
                .andExpect(content().string(containsString("11월 15일 (일) 기준")))
                .andExpect(content().string(containsString("가장 크게 보는 요인")))
                .andExpect(content().string(containsString("<th scope=\"row\">")))
                .andExpect(content().string(containsString("/r/20261115/1/1/score")));
        // 없는 경마장·날짜는 영어 오류 화면 대신 그날 첫 경마장이나 최근 가중치로
        mvc.perform(get("/model").param("date", "20261115").param("meet", "9"))
                .andExpect(redirectedUrl("/model?date=20261115&meet=1"));
        mvc.perform(get("/model").param("date", "20250101").param("meet", "1"))
                .andExpect(redirectedUrl("/model"));

        mvc.perform(get("/r/20261115/4/3")).andExpect(status().isOk());
        mvc.perform(get("/r/20261115/1/99")).andExpect(status().isNotFound());

        // 직접 입력이 없는 경주는 확정 최종 배당으로 계산된다
        mvc.perform(get("/r/20261115/1/1").param("mode", "day"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("확정 최종 배당")));

        // 성적: 서울 11경주 중 전날 1위 적중 4 (export 기준 Python 계산값)
        mvc.perform(get("/stats"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("36.4% (4)")))
                .andExpect(content().string(containsString("당일 1위 적중")))
                .andExpect(content().string(containsString("전날 예상 모델 v2")))
                .andExpect(content().string(containsString("승식별 회수율")))
                .andExpect(content().string(containsString("이날 당일 분석은 얼마나 맞았나")))
                .andExpect(content().string(containsString("11월 15일 (일)")))
                .andExpect(content().string(containsString("11월 15일 (일)까지 최근 1경주일")))
                .andExpect(content().string(containsString("<polyline")))
                .andExpect(content().string(containsString("경주별 예상 · 결과 비교")))
                .andExpect(content().string(containsString("class=\"rp-mlist\"")))
                .andExpect(content().string(containsString("몇 위로 봤는지")))
                .andExpect(content().string(containsString("href=\"/r/20261115/1/7?mode=day\"")))
                .andExpect(content().string(containsString("같은 경주 배당 1위 우승")))
                .andExpect(content().string(containsString("확정 배당 기준")))
                .andExpect(content().string(containsString("이날 당일 상위 5두 박스 · 적중과 회수율")))
                .andExpect(content().string(containsString("길게 보면: 과거 2년(3,969경주) 같은 5두 박스의 회수율은 복승 74%")))
                .andExpect(content().string(not(containsString("산 돈"))))            // 박스는 금액 대신 적중·회수율만
                .andExpect(content().string(not(containsString("rp-boxp"))))
                .andExpect(content().string(containsString("복승 10조합")))
                .andExpect(content().string(containsString("복연승 10조합")))
                .andExpect(content().string(containsString("href=\"/stats?date=20261115&amp;box=3#box\"")))
                .andExpect(content().string(containsString("승식별 회수율 · 당일 1·2·3위 그대로")))
                .andExpect(content().string(containsString("1위→2위→3위")))
                .andExpect(content().string(containsString("10.7% / 80%")))        // 삼복승 과거 검증
                .andExpect(content().string(containsString("1경주 · 적중")))        // 서울 7R 만 승식 배당이 있음
                .andExpect(content().string(containsString("가치마 당일 1위 vs 배당 1위")))
                .andExpect(content().string(containsString("가치마 확률은 맞나")))
                .andExpect(content().string(containsString("돌아온 단위")))
                .andExpect(content().string(containsString("★ 사후 검증")))
                .andExpect(content().string(containsString("/300건")))
                .andExpect(content().string(containsString("경주별 예상 · 결과")))
                .andExpect(content().string(containsString("19세 미만은 마권을 구매할 수 없습니다")))
                .andExpect(content().string(containsString("다루는 경마장: 서울(과천) · 부산경남 · 제주 경마 · 데이터 출처: 한국마사회 공개 자료")))
                .andExpect(content().string(containsString("class=\"tabbar\"")))
                .andExpect(content().string(containsString("공식 합계")))
                .andExpect(content().string(containsString("<h1>성적 · 검증 리포트</h1>")))   // 맨 위 한 줄 요약
                .andExpect(content().string(not(containsString("kra-daily.bat"))));        // 운영자 명령은 방문자에게 안 보임
        mvc.perform(get("/stats").param("date", "20261115").param("box", "3")).andExpect(status().isOk())
                .andExpect(content().string(containsString("이날 당일 상위 3두 박스 · 적중과 회수율")))
                .andExpect(content().string(containsString("쌍승 6조합")))
                .andExpect(content().string(not(containsString("최근 누적 · "))));   // '최근 누적 박스 손익' 카드는 뺐음
        mvc.perform(get("/stats").param("date", "20990101")).andExpect(status().isOk())        // 없는 날은 최근 날로
                .andExpect(content().string(containsString("11월 15일 (일)")));
        mvc.perform(get("/admin")).andExpect(status().isOk());
    }

    @Test
    void scannerSkipsUnchangedFiles() throws Exception {
        java.io.File dir = importService.getDir();
        dir.mkdirs();
        java.nio.file.Files.copy(new ClassPathResource("day-20261115.json").getFile().toPath(),
                new java.io.File(dir, "day-20261115.json").toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        ImportScanner.Result first = scanner.scan(false);
        org.junit.jupiter.api.Assertions.assertEquals(1, first.ok.size(), first.message());
        ImportScanner.Result second = scanner.scan(false);
        org.junit.jupiter.api.Assertions.assertEquals(0, second.ok.size());
        org.junit.jupiter.api.Assertions.assertEquals(1, second.skipped);
        org.junit.jupiter.api.Assertions.assertEquals(1, scanner.scan(true).ok.size());

        // 자동 수집 스크립트가 남긴 상태가 관리 화면에 보인다
        java.nio.file.Files.write(new java.io.File(dir, "collect-status.json").toPath(),
                ("{\"startedAt\":\"2026-11-19 21:40:00\",\"finishedAt\":\"2026-11-19 21:52:10\",\"ok\":true,"
                 + "\"from\":\"2026-11-18\",\"to\":\"2026-11-20\",\"message\":\"완료\",\"log\":\"C:\\\\kra-data\\\\logs\\\\x.log\"}")
                        .getBytes(java.nio.charset.StandardCharsets.UTF_8));
        mvc.perform(get("/admin"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("2026-11-19 21:52:10 끝")));
    }
}
