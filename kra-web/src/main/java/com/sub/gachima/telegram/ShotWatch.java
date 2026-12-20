package com.sub.gachima.telegram;

import com.sub.gachima.service.RaceService;
import com.sub.gachima.service.RaceService.RaceRef;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 자동 캡처 끊김 감시. 출발 2분 전까지 그 경주 사진이 서버에 한 번도 안 오면 텔레그램으로 알린다
 * (폰 잠금·매크로 멈춤·동기화 끊김·PC 꺼짐을 모두 잡는다).
 * 끊긴 동안에는 다시 알리지 않고(하루 한 번), 사진이 다시 오면 알려 준다.
 * 읽기에 실패한 사진은 TelegramBot.autoShot 이 따로 알리므로 여기서는 '도착'으로 친다.
 */
@Component
public class ShotWatch {
    static final ZoneId KST = ZoneId.of("Asia/Seoul");
    static final Pattern HHMM = Pattern.compile("(\\d{1,2}):(\\d{2})");

    private final RaceService races;
    private final TelegramBot bot;
    private final boolean enabled;
    private final Clock clock;
    private final ZonedDateTime started;
    private final Set<String> received = new HashSet<>(), checked = new HashSet<>();
    private String downDate;    // 끊김을 알린 날짜 (정상이면 null)

    @Autowired
    public ShotWatch(RaceService races, TelegramBot bot,
                     @Value("${gachima.shot.token:}") String token,
                     @Value("${gachima.shot.watch:true}") boolean watch,
                     Optional<Clock> clock) {
        this.races = races; this.bot = bot;
        this.enabled = watch && !token.trim().isEmpty();
        this.clock = clock.orElse(Clock.system(KST));
        this.started = now();
    }

    private ZonedDateTime now() { return ZonedDateTime.now(clock.withZone(KST)); }

    private static String key(String date, int meet, int rc) { return date + "/" + meet + "/" + rc; }

    /** 자동 캡처 사진이 도착했다 */
    public synchronized void received(String date, int meet, int rc) {
        received.add(key(date, meet, rc));
        if (date.equals(downDate)) bot.tellAll("✅ 자동 캡처 사진이 다시 들어옵니다.");
        downDate = null;
    }

    @Scheduled(initialDelay = 60_000, fixedDelay = 60_000)
    public synchronized void check() {
        if (!enabled) return;
        ZonedDateTime now = now();
        String date = now.toLocalDate().format(DateTimeFormatter.BASIC_ISO_DATE);   // Zoned 그대로면 +0900 이 붙는다
        for (RaceRef r : races.racesOn(date)) {
            Matcher m = HHMM.matcher(r.stTime == null ? "" : r.stTime);
            if (!m.find()) continue;
            ZonedDateTime start = now.toLocalDate()
                    .atTime(Integer.parseInt(m.group(1)), Integer.parseInt(m.group(2))).atZone(KST);
            if (now.isBefore(start.minusMinutes(2)) || now.isAfter(start.plusMinutes(5))) continue;
            // 서버가 막 켜졌으면(배포 등) 그 전에 온 사진을 모르므로 판단하지 않는다
            if (started.isAfter(start.minusMinutes(16))) continue;
            String key = key(date, r.meet, r.rcNo);
            if (!checked.add(key + "@" + r.stTime) || received.contains(key) || date.equals(downDate)) continue;
            downDate = date;
            bot.tellAll("⚠️ 자동 캡처 " + r.meetName + " " + r.rcNo + "R(" + r.stTime + " 출발) 사진이 오지 않았습니다. "
                    + "폰 화면 잠금, 매크로, '휴대폰과 연결', PC 를 확인해 주세요.");
        }
    }
}
