package com.sub.gachima.web;

import com.sub.gachima.service.RaceService;
import com.sub.gachima.service.RaceService.RaceRef;
import com.sub.gachima.service.ScreenshotReader;
import com.sub.gachima.telegram.ShotWatch;
import com.sub.gachima.telegram.TelegramBot;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 자동 스크린샷 (PC + 안드로이드 폰, 출발 전) 용 API. 사진이 끊기면 ShotWatch 가 알린다. 토큰(X-Gachima-Token) 으로만 쓴다.
 *  - GET  /api/shot/schedule?date=YYYYMMDD : 그날 경주와 찍을 시각
 *  - POST /api/shot (file 1~4장, date, meet, rc) : 출전표(맨 위 경주 번호 + 스크롤한 단승 표) → 읽어서 당일 입력 저장
 * 토큰이 설정되지 않았으면(GACHIMA_SHOT_TOKEN 비어 있음) 둘 다 404.
 */
@RestController
@RequestMapping("/api/shot")
public class ShotApiController {
    private static final Logger log = LoggerFactory.getLogger(ShotApiController.class);
    static final ZoneId KST = ZoneId.of("Asia/Seoul");
    static final Pattern HHMM = Pattern.compile("(\\d{1,2}):(\\d{2})");
    static final Set<String> TYPES = new HashSet<>(Arrays.asList("image/png", "image/jpeg", "image/webp"));

    private final RaceService races;
    private final TelegramBot bot;
    private final ShotWatch watch;
    private final byte[] token;
    private final List<Integer> minutes = new ArrayList<>();
    private final Clock clock;

    public ShotApiController(RaceService races, TelegramBot bot, ShotWatch watch,
                             @Value("${gachima.shot.token:}") String token,
                             @Value("${gachima.shot.minutes:10,3}") String minutes,
                             Optional<Clock> clock) {
        this.races = races; this.bot = bot; this.watch = watch;
        this.token = token.trim().getBytes(StandardCharsets.UTF_8);
        for (String m : minutes.split("[,\\s]+")) if (!m.trim().isEmpty()) this.minutes.add(Integer.parseInt(m.trim()));
        this.clock = clock.orElse(Clock.system(KST));
    }

    /** 토큰이 없으면 API 자체가 없는 것처럼, 틀리면 401 */
    private ResponseEntity<Map<String, Object>> check(String given) {
        if (token.length == 0) return ResponseEntity.status(HttpStatus.NOT_FOUND).build();
        byte[] g = given == null ? new byte[0] : given.trim().getBytes(StandardCharsets.UTF_8);
        if (!MessageDigest.isEqual(token, g)) {
            log.warn("자동 캡처 API: 토큰이 맞지 않습니다");
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(Collections.<String, Object>singletonMap("error", "토큰이 맞지 않습니다"));
        }
        return null;
    }

    private String today() { return LocalDate.now(clock.withZone(KST)).format(DateTimeFormatter.BASIC_ISO_DATE); }

    @GetMapping("/schedule")
    public ResponseEntity<Map<String, Object>> schedule(@RequestHeader(value = "X-Gachima-Token", required = false) String t,
                                                        @RequestParam(required = false) String date) {
        ResponseEntity<Map<String, Object>> bad = check(t);
        if (bad != null) return bad;
        String d = date == null || date.isEmpty() ? today() : date;
        List<Map<String, Object>> list = new ArrayList<>();
        for (RaceRef r : races.racesOn(d)) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("date", d); m.put("meet", r.meet); m.put("meetName", r.meetName); m.put("rc", r.rcNo); m.put("stTime", r.stTime);
            List<String> at = new ArrayList<>();
            Matcher x = HHMM.matcher(r.stTime == null ? "" : r.stTime);
            if (x.find()) {
                LocalTime st = LocalTime.of(Integer.parseInt(x.group(1)), Integer.parseInt(x.group(2)));
                for (int mm : minutes) at.add(st.minusMinutes(mm).toString());
            }
            m.put("captureAt", at);
            list.add(m);
        }
        list.sort(Comparator.comparing(m -> String.valueOf(m.get("stTime"))));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("date", d);
        out.put("minutesBefore", minutes);
        out.put("races", list);
        return ResponseEntity.ok(out);
    }

    @PostMapping
    public ResponseEntity<Map<String, Object>> upload(@RequestHeader(value = "X-Gachima-Token", required = false) String t,
                                                      @RequestParam(value = "file", required = false) List<MultipartFile> files,
                                                      @RequestParam(required = false) String date,
                                                      @RequestParam(required = false) Integer meet, @RequestParam(required = false) Integer rc,
                                                      @RequestParam(defaultValue = "pc") String device) throws Exception {
        ResponseEntity<Map<String, Object>> bad = check(t);   // 토큰부터: 빈 요청·잘못된 요청도 토큰이 없으면 401
        if (bad != null) return bad;
        if (meet == null || rc == null)
            return ResponseEntity.badRequest().body(Collections.<String, Object>singletonMap("error", "meet, rc 가 필요합니다"));
        if (files == null || files.isEmpty() || files.size() > 4)
            return ResponseEntity.badRequest().body(Collections.<String, Object>singletonMap("error", "스크린샷 1~4장이 필요합니다"));
        List<ScreenshotReader.Image> imgs = new ArrayList<>();
        for (MultipartFile f : files) {
            String ct = f.getContentType() == null ? "" : f.getContentType().toLowerCase(Locale.ROOT);
            if (f.isEmpty() || !TYPES.contains(ct))
                return ResponseEntity.badRequest().body(Collections.<String, Object>singletonMap("error", "PNG/JPG/WEBP 스크린샷만 받습니다"));
            imgs.add(new ScreenshotReader.Image(f.getBytes(), ct));
        }
        String d = date == null || date.isEmpty() ? today() : date;
        if (!d.matches("\\d{8}")) return ResponseEntity.badRequest().body(Collections.<String, Object>singletonMap("error", "date 는 YYYYMMDD"));
        String by = "auto:" + device.replaceAll("[^A-Za-z0-9_-]", "").substring(0, Math.min(16, device.replaceAll("[^A-Za-z0-9_-]", "").length()));
        watch.received(d, meet, rc);
        TelegramBot.Shot s = bot.autoShot(imgs, d, meet, rc, by);
        log.info("자동 캡처 {} {}: {}", s.race, s.ok ? "저장" : "실패", s.message);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("ok", s.ok); out.put("race", s.race); out.put("message", s.message);
        return ResponseEntity.status(s.ok ? HttpStatus.OK : HttpStatus.UNPROCESSABLE_ENTITY).body(out);
    }
}
