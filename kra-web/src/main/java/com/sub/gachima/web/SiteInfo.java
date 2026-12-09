package com.sub.gachima.web;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ModelAttribute;

import javax.servlet.http.HttpServletRequest;

/**
 * 모든 화면 공통: 공개 주소(검색·공유 링크), 애드센스 게시자 ID, 서치 콘솔 확인 코드, 연락처.
 * 값은 환경변수로: GACHIMA_PUBLIC_URL, GACHIMA_ADSENSE_CLIENT(ca-pub-…), GACHIMA_GSC_VERIFY, GACHIMA_CONTACT,
 * GACHIMA_NAVER_VERIFY(네이버 서치어드바이저 메타태그 content 값), GACHIMA_DAUM_VERIFY(다음 웹마스터도구 robots.txt 한 줄),
 * GACHIMA_GA4_ID(구글 애널리틱스 측정 ID G-…), GACHIMA_NAVER_WA(네이버 애널리틱스 사이트 키)
 */
@ControllerAdvice
public class SiteInfo {

    public static class Site {
        public final String url, adsClient, gscVerify, contact;
        public String naverVerify = "", daumVerify = "";
        /** 방문 분석 (넣으면 공개 화면에 스크립트가 붙음) */
        public String ga4 = "", naverWa = "";
        public boolean isGa() { return ga4.matches("G-[A-Z0-9]+"); }
        public boolean isNaverOn() { return naverWa.matches("[a-zA-Z0-9]+"); }
        public boolean isTracking() { return isGa() || isNaverOn(); }
        Site(String url, String adsClient, String gscVerify, String contact) {
            this.url = url; this.adsClient = adsClient; this.gscVerify = gscVerify; this.contact = contact;
        }
        public boolean isAds() { return !adsClient.isEmpty(); }
        /** ads.txt 용: ca-pub-123 → pub-123 */
        public String getPubId() { return adsClient.startsWith("ca-") ? adsClient.substring(3) : adsClient; }
    }

    private final Site site;

    public SiteInfo(@Value("${gachima.public-url:}") String url,
                    @Value("${gachima.ads.client:}") String ads,
                    @Value("${gachima.ads.gsc-verify:}") String gsc,
                    @Value("${gachima.ads.contact:}") String contact,
                    @Value("${gachima.ads.naver-verify:}") String naver,
                    @Value("${gachima.ads.daum-verify:}") String daum,
                    @Value("${gachima.analytics.ga4:}") String ga4,
                    @Value("${gachima.analytics.naver-wa:}") String naverWa) {
        this.site = new Site(trim(url).replaceAll("/+$", ""), trim(ads), trim(gsc), trim(contact).isEmpty() ? "contact@gachima.co.kr" : trim(contact));   // 서버 설정이 비어 있어도 공개 문의 주소는 보이게
        site.naverVerify = trim(naver);
        site.daumVerify = trim(daum);
        site.ga4 = trim(ga4);
        site.naverWa = trim(naverWa);
    }

    private static String trim(String s) { return s == null ? "" : s.trim(); }

    public Site get() { return site; }

    @ModelAttribute("site")
    public Site site() { return site; }

    /** 대표 주소(canonical): 공개 주소 + 경로 (쿼리 제외) */
    @ModelAttribute("canonical")
    public String canonical(HttpServletRequest req) {
        String base = site.url.isEmpty() ? req.getScheme() + "://" + req.getServerName() + (req.getServerPort() == 80 || req.getServerPort() == 443 ? "" : ":" + req.getServerPort()) : site.url;
        return base + req.getRequestURI();
    }
}
