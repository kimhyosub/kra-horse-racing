package com.sub.gachima.service;

import com.sub.gachima.domain.Repositories.VisitStatRepository;
import com.sub.gachima.domain.VisitStat;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import javax.annotation.PreDestroy;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.LongAdder;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

/**
 * 가치마 자체 방문 통계. 공개 화면 GET 요청을 화면 종류·경주·유입 경로·기기별로 세어 하루 단위 합계만 저장한다.
 * 방문자 수는 (날마다 바뀌는 비밀값 + IP + 브라우저) 해시를 메모리에서만 세고, IP·해시는 저장하지 않는다.
 * 1분마다 DB에 모아 쓴다. 봇·관리자 화면·정적 파일은 세지 않는다.
 */
@Service
public class VisitCounter {

    private static final Logger log = LoggerFactory.getLogger(VisitCounter.class);
    static final ZoneId KST = ZoneId.of("Asia/Seoul");
    static final DateTimeFormatter D8 = DateTimeFormatter.BASIC_ISO_DATE;
    private static final Pattern RACE = Pattern.compile("^/r/(\\d{8})/(\\d)/(\\d{1,2})(/score|/compare)?/?$");
    private static final Pattern BOT = Pattern.compile("(?i)bot|crawl|spider|slurp|yeti|daum|facebookexternalhit|preview|curl|wget|python|java/|okhttp|headless|lighthouse|monitor|uptime|scan");

    private final VisitStatRepository repo;
    private final TransactionTemplate tx;
    private final Map<String, LongAdder> buf = new ConcurrentHashMap<>();
    private final Set<String> uvSet = ConcurrentHashMap.newKeySet();
    private volatile String uvDay = "";
    private volatile long uvBase;
    private volatile byte[] salt = new byte[0];

    public VisitCounter(VisitStatRepository repo, TransactionTemplate tx) {
        this.repo = repo;
        this.tx = tx;
    }

    /** 요청 하나 기록. ref 는 Referer 헤더, host 는 우리 사이트 주소 (내부 이동은 유입으로 안 셈) */
    public void record(String uri, String mode, String ref, String host, String ua, String ip) {
        if (ua == null || ua.isEmpty() || BOT.matcher(ua).find()) return;
        String page = page(uri, mode);
        if (page == null) return;
        String day = LocalDate.now(KST).format(D8);
        add(day, "pv", "all");
        add(day, "page", page);
        String race = race(uri);
        if (race != null) add(day, "race", race);
        String src = source(ref, host);
        if (src != null) {   // 바깥에서 들어온 첫 화면만 유입·기기로 센다
            add(day, "ref", src);
            add(day, "dev", ua.contains("Mobi") ? "모바일" : "PC");
        }
        countVisitor(day, ip + "|" + ua);
    }

    private void add(String day, String kind, String k) {
        buf.computeIfAbsent(day + "\t" + kind + "\t" + k, x -> new LongAdder()).increment();
    }

    private synchronized void rollDay(String day) {
        if (day.equals(uvDay)) return;
        if (!uvDay.isEmpty()) flush();                  // 어제 방문자 수를 먼저 확정
        uvSet.clear();
        byte[] s = new byte[16]; new SecureRandom().nextBytes(s); salt = s;
        uvBase = repo.findByDayAndKindAndK(day, "uv", "all").map(VisitStat::getCnt).orElse(0L);   // 재시작 전 숫자 이어 가기
        uvDay = day;
    }

    private void countVisitor(String day, String who) {
        if (!day.equals(uvDay)) rollDay(day);
        uvSet.add(hash(who));
    }

    private String hash(String s) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            md.update(salt);
            byte[] h = md.digest(s.getBytes(StandardCharsets.UTF_8));
            return Base64.getEncoder().encodeToString(Arrays.copyOf(h, 12));
        } catch (Exception e) {
            return s;
        }
    }

    /** 모인 숫자를 DB에 더한다 */
    @Scheduled(fixedDelay = 60_000, initialDelay = 60_000)
    public synchronized void flush() {
        try {
            Map<String, Long> take = new HashMap<>();
            for (Map.Entry<String, LongAdder> e : buf.entrySet()) {
                long n = e.getValue().sumThenReset();
                if (n > 0) take.put(e.getKey(), n);
            }
            String day = uvDay; long uv = uvBase + uvSet.size();
            if (take.isEmpty() && day.isEmpty()) return;
            tx.executeWithoutResult(st -> {
                for (Map.Entry<String, Long> e : take.entrySet()) {
                    String[] p = e.getKey().split("\t", 3);
                    VisitStat v = repo.findByDayAndKindAndK(p[0], p[1], p[2]).orElseGet(() -> new VisitStat(p[0], p[1], p[2]));
                    v.setCnt(v.getCnt() + e.getValue());
                    repo.save(v);
                }
                if (!day.isEmpty() && uv > 0) {
                    VisitStat v = repo.findByDayAndKindAndK(day, "uv", "all").orElseGet(() -> new VisitStat(day, "uv", "all"));
                    if (uv > v.getCnt()) { v.setCnt(uv); repo.save(v); }
                }
            });
        } catch (Exception e) {
            log.warn("방문 통계 저장 실패: {}", e.toString());
        }
    }

    @PreDestroy
    public void close() { flush(); }

    // ---- 분류 ----

    /** 공개 화면 이름. 세지 않을 주소면 null */
    static String page(String uri, String mode) {
        if (uri == null) return null;
        String u = uri.length() > 1 && uri.endsWith("/") ? uri.substring(0, uri.length() - 1) : uri;
        if (u.startsWith("/admin") || u.startsWith("/login") || u.startsWith("/logout") || u.startsWith("/api")
                || u.startsWith("/error") || u.startsWith("/actuator")) return null;
        if (u.lastIndexOf('.') > u.lastIndexOf('/')) return null;            // favicon.ico, ads.txt, *.css …
        if (u.equals("/") || u.isEmpty()) return "홈";
        Matcher m = RACE.matcher(u);
        if (m.matches()) {
            String sub = m.group(4);
            if ("/score".equals(sub)) return "경주 · 점수표";
            if ("/compare".equals(sub)) return "경주 · 말 비교";
            return "day".equals(mode) ? "경주 · 당일 분석" : "경주 · 전날 예상";
        }
        if (u.equals("/stats")) return "성적 (검증 리포트)";
        if (u.equals("/guide")) return "가이드 목록";
        if (u.startsWith("/guide/")) return "가이드 · " + cut(u.substring(7), 80);
        if (u.equals("/about")) return "이용안내";
        if (u.equals("/model")) return "모델 가중치";
        return cut(u, 100);
    }

    /** /r/20261205/1/7… → "20261205/1/7" */
    static String race(String uri) {
        if (uri == null) return null;
        Matcher m = RACE.matcher(uri);
        return m.matches() ? m.group(1) + "/" + m.group(2) + "/" + m.group(3) : null;
    }

    /** 유입 경로. 우리 사이트 안에서 이동한 것이면 null */
    static String source(String ref, String host) {
        if (ref == null || ref.trim().isEmpty()) return "직접 방문 (주소·즐겨찾기·앱)";
        String h;
        try {
            h = java.net.URI.create(ref.trim()).getHost();
        } catch (Exception e) {
            return "기타";
        }
        if (h == null) return "기타";
        h = h.toLowerCase(Locale.ROOT);
        if (host != null && !host.isEmpty() && (h.equals(host) || h.endsWith("." + host) || h.endsWith("gachima.co.kr"))) return null;
        if (h.contains("search.naver")) return "네이버 검색";
        if (h.contains("blog.naver")) return "네이버 블로그";
        if (h.contains("naver")) return "네이버 (기타)";
        if (h.contains("instagram")) return "인스타그램";
        if (h.equals("t.me") || h.contains("telegram")) return "텔레그램";
        if (h.contains("google")) return "구글";
        if (h.contains("daum")) return "다음";
        if (h.contains("bing")) return "빙";
        if (h.contains("facebook")) return "페이스북";
        if (h.contains("kakao")) return "카카오";
        return cut(h, 100);
    }

    private static String cut(String s, int n) { return s.length() > n ? s.substring(0, n) : s; }

    // ---- 관리자 화면 ----

    public static class DayRow {
        public String day, label; public long uv, pv, mobile, entries;
        public String getMobilePct() { return entries == 0 ? "-" : Math.round(100.0 * mobile / entries) + "%"; }
    }

    public static class Top {
        public String k, link; public long cnt; public int pct;
    }

    public static class Report {
        public List<DayRow> days = new ArrayList<>();
        public List<Top> pages = new ArrayList<>(), races = new ArrayList<>(), refs = new ArrayList<>();
        public long uv7, pv7;
        public int topDays;
    }

    /** 최근 n일 날짜별 + 최근 top일 순위 */
    public Report report(int n, int top) {
        flush();
        LocalDate today = LocalDate.now(KST);
        String from = today.minusDays(n - 1).format(D8), fromTop = today.minusDays(top - 1).format(D8);
        List<VisitStat> all = repo.findByDayGreaterThanEqual(from);
        Report r = new Report();
        r.topDays = top;
        Map<String, DayRow> byDay = new LinkedHashMap<>();
        for (int i = 0; i < n; i++) {
            LocalDate d = today.minusDays(i);
            DayRow row = new DayRow();
            row.day = d.format(D8);
            row.label = d.getMonthValue() + "/" + d.getDayOfMonth() + " (" + "월화수목금토일".charAt(d.getDayOfWeek().getValue() - 1) + ")";
            byDay.put(row.day, row);
        }
        Map<String, Long> pages = new HashMap<>(), races = new HashMap<>(), refs = new HashMap<>();
        for (VisitStat v : all) {
            DayRow row = byDay.get(v.getDay());
            if (row == null) continue;
            switch (v.getKind()) {
                case "uv": row.uv = v.getCnt(); break;
                case "pv": row.pv = v.getCnt(); break;
                case "dev": row.entries += v.getCnt(); if ("모바일".equals(v.getK())) row.mobile += v.getCnt(); break;
                default:
            }
            if (v.getDay().compareTo(fromTop) < 0) continue;
            if ("page".equals(v.getKind())) pages.merge(v.getK(), v.getCnt(), Long::sum);
            if ("race".equals(v.getKind())) races.merge(v.getK(), v.getCnt(), Long::sum);
            if ("ref".equals(v.getKind())) refs.merge(v.getK(), v.getCnt(), Long::sum);
        }
        r.days.addAll(byDay.values());
        for (DayRow d : r.days) if (d.day.compareTo(fromTop) >= 0) { r.uv7 += d.uv; r.pv7 += d.pv; }
        r.pages = top(pages, 15, null);
        r.races = top(races, 10, k -> "/r/" + k);
        r.refs = top(refs, 12, null);
        return r;
    }

    private static List<Top> top(Map<String, Long> m, int n, java.util.function.Function<String, String> link) {
        long sum = m.values().stream().mapToLong(Long::longValue).sum();
        return m.entrySet().stream().sorted(Map.Entry.<String, Long>comparingByValue().reversed()).limit(n).map(e -> {
            Top t = new Top(); t.k = e.getKey(); t.cnt = e.getValue(); t.pct = sum == 0 ? 0 : (int) Math.round(100.0 * e.getValue() / sum);
            t.link = link == null ? null : link.apply(e.getKey());
            return t;
        }).collect(Collectors.toList());
    }
}
