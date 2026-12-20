package com.sub.gachima.telegram;

import com.fasterxml.jackson.databind.JsonNode;
import com.sub.gachima.service.PaperService;
import com.sub.gachima.service.RaceService;
import com.sub.gachima.service.RaceService.RaceRef;
import com.sub.gachima.service.RaceService.RaceView;
import com.sub.gachima.service.ScreenshotReader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

import javax.annotation.PreDestroy;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 텔레그램 봇.
 *  - 허용된 대화(GACHIMA_TELEGRAM_CHATS)에서 스크린샷을 보내면: 읽기 → 어느 경주인지 찾기 → 당일 입력으로 바로 저장
 *    → 당일 분석 1·2·3위와 ★ 가치마를 답장, 다른 허용 대화에도 알림
 *  - 웹에서 당일 입력을 저장해도 허용 대화 전부에 같은 요약을 보낸다 (notifyAll)
 *  - 사진 설명(캡션)에 "서울 7", "부경 5R", "다습" 처럼 쓰면 경주·주로를 그대로 쓴다
 *  - 결과: 글로 "서울 7 결과 5-2-7" (취소 4, 단승 6.2 선택), 또는 결과 화면 스크린샷 (캡션 "결과" 또는 화면을 보고 판단)
 *    → 착순 저장 → ★ 모의 기록 정산 → 결과 요약 답장. 공식 결과가 수집되면 그쪽이 덮어쓴다
 * 서버로 들어오는 주소가 필요 없는 long polling 방식이라 집 PC 에서 그대로 돈다.
 */
@Component
public class TelegramBot {
    private static final Logger log = LoggerFactory.getLogger(TelegramBot.class);
    static final ZoneId KST = ZoneId.of("Asia/Seoul");
    static final Map<String, Integer> MEETS = new LinkedHashMap<>();
    static {
        MEETS.put("서울", 1); MEETS.put("제주", 2); MEETS.put("부경", 3); MEETS.put("부산", 3); MEETS.put("영천", 4);
    }

    private final TelegramClient tg;
    private final ScreenshotReader reader;
    private final RaceService races;
    private final Set<Long> chats;
    private final String publicUrl;
    private final Clock clock;
    private volatile boolean running;
    private long offset;
    /** 대화방에서 글로 정한 그날 주로 상태: "20261120-2" → 다습 (웹을 다시 켜면 사라짐) */
    private final Map<String, String> tracks = new java.util.concurrent.ConcurrentHashMap<>();

    public TelegramBot(TelegramClient tg, ScreenshotReader reader, RaceService races,
                       @Value("${gachima.telegram.chats:}") String chats,
                       @Value("${gachima.public-url:}") String publicUrl,
                       Optional<Clock> clock) {
        this.tg = tg; this.reader = reader; this.races = races;
        this.chats = parseChats(chats);
        this.publicUrl = publicUrl == null ? "" : publicUrl.replaceAll("/+$", "");
        this.clock = clock.orElse(Clock.system(KST));
    }

    static Set<Long> parseChats(String s) {
        Set<Long> out = new LinkedHashSet<>();
        if (s != null) for (String x : s.split("[,\\s]+")) if (!x.trim().isEmpty()) out.add(Long.parseLong(x.trim()));
        return out;
    }

    public boolean isEnabled() { return tg.isEnabled(); }
    public Set<Long> getChats() { return Collections.unmodifiableSet(chats); }

    // ---------------- long polling ----------------

    @EventListener(ApplicationReadyEvent.class)
    public void start() {
        if (!tg.isEnabled()) { log.info("텔레그램 봇 꺼짐 (TELEGRAM_BOT_TOKEN 없음)"); return; }
        running = true;
        Thread t = new Thread(this::loop, "telegram-bot");
        t.setDaemon(true);
        t.start();
        log.info("텔레그램 봇 시작, 허용 대화 {}개", chats.size());
    }

    @PreDestroy
    public void stop() { running = false; }

    private void loop() {
        while (running) {
            try {
                for (JsonNode u : tg.getUpdates(offset, 50)) {
                    offset = u.path("update_id").asLong() + 1;
                    try { handle(u); } catch (Exception e) { log.warn("텔레그램 메시지 처리 실패", e); }
                }
            } catch (Exception e) {
                log.warn("텔레그램 연결 오류: {} (5초 뒤 다시)", e.getMessage());
                sleep(5000);
            }
        }
    }

    // ---------------- 메시지 처리 ----------------

    void handle(JsonNode update) throws Exception {
        JsonNode m = update.path("message");
        if (m.isMissingNode()) return;
        long chat = m.path("chat").path("id").asLong();
        long msgId = m.path("message_id").asLong();
        String text = m.path("text").asText(""), caption = m.path("caption").asText("");
        String who = name(m.path("from"));

        if (text.startsWith("/start") || text.startsWith("/id")) {
            tg.sendMessage(chat, "가치마 봇입니다. 이 대화 ID: <code>" + chat + "</code>\n"
                    + (chats.contains(chat) ? "허용된 대화입니다. 경주 배당 스크린샷을 보내 주세요. 캡션에 \"서울 7\"처럼 경주를 적어도 됩니다."
                                            : "아직 허용되지 않았습니다. 주인이 PC 환경변수 GACHIMA_TELEGRAM_CHATS 에 이 ID를 넣어야 합니다."), msgId);
            return;
        }
        String fileId = null;
        if (m.path("photo").isArray() && m.path("photo").size() > 0) fileId = m.path("photo").get(m.path("photo").size() - 1).path("file_id").asText();
        else if (m.path("document").path("mime_type").asText("").startsWith("image/")) fileId = m.path("document").path("file_id").asText();
        if (fileId == null) {
            // 글만 온 경우: "서울 7 결과 5-2-7" 이면 결과, "다습", "제주 포화", "함수율 12" 처럼 짧은 주로 메시지면 그날 주로로 기억
            if (chats.contains(chat) && !text.startsWith("/")) {
                if (RESULT_WORD.matcher(text).find() && text.matches("(?s).*\\d.*")) handleResultText(chat, msgId, text, "tg:" + who);
                else handleTrackText(chat, msgId, text);
            }
            return;   // 그 밖의 글은 조용히 넘어감 (단톡방 잡담)
        }
        if (!chats.contains(chat)) { tg.sendMessage(chat, "허용되지 않은 대화입니다. /id 로 ID를 확인해 주인에게 알려 주세요.", msgId); return; }
        if (!reader.isEnabled()) { tg.sendMessage(chat, "스크린샷 읽기가 꺼져 있습니다 (PC에 ANTHROPIC_API_KEY 필요).", msgId); return; }

        tg.typing(chat);
        LocalDate todayDate = LocalDate.now(clock.withZone(KST));
        Hint hint = parseCaption(caption, todayDate);
        String today = (hint.date != null ? hint.date : todayDate).format(DateTimeFormatter.BASIC_ISO_DATE);
        List<RaceRef> cands = races.racesOn(today);
        if (cands.isEmpty()) {
            tg.sendMessage(chat, (hint.date != null ? "" : "오늘") + "(" + today.substring(4, 6) + "/" + today.substring(6) + ") 경주 데이터가 없습니다. "
                    + (hint.date != null ? "날짜를 확인해 주세요." : "자동 수집이 돌았는지 관리 화면을 확인하거나, 다른 날이면 캡션에 \"11/15 서울 7\"처럼 날짜를 적어 주세요."), msgId);
            return;
        }

        byte[] img = tg.download(fileId);
        String mime = m.path("document").path("mime_type").asText("image/jpeg");
        ScreenshotReader.Reading r = reader.read(Collections.singletonList(new ScreenshotReader.Image(img, mime.startsWith("image/") ? mime : "image/jpeg")),
                null, 0, Collections.<Integer, String>emptyMap());

        LocalDateTime now = LocalDateTime.now(clock.withZone(KST));
        boolean result = hint.result || r.result;
        Choice c = choose(cands, r, hint, now, result);
        if (c == null) { tg.sendMessage(chat, "어느 경주인지 찾지 못했습니다. 캡션에 \"서울 7\"처럼 경주를 적어 다시 보내 주세요.", msgId); return; }
        if (result) { handleResultPhoto(chat, msgId, today, c, r, "tg:" + who); return; }
        if (r.odds.size() < 2) { tg.sendMessage(chat, "배당을 2두 이상 읽지 못했습니다 (" + c.race.meetName + " " + c.race.rcNo + "R). 단승 배당이 보이는 화면으로 다시 보내 주세요.", msgId); return; }

        String msg = saveOdds(today, c, r, hint, "tg:" + who);
        tg.sendMessage(chat, msg, msgId);
        for (Long other : chats) if (other != chat) safeSend(other, msg);
    }

    /** 배당 화면을 읽은 값을 그 경주 당일 입력으로 저장하고, 알림 글(1·2·3위·★)을 돌려준다 — 텔레그램·자동 캡처 공통 */
    String saveOdds(String today, Choice c, ScreenshotReader.Reading r, Hint hint, String by) {
        List<String> warn = new ArrayList<>();
        warn.add(c.how);
        String track = hint.track != null ? hint.track : r.track;
        if (track == null) track = tracks.get(today + "-" + c.race.meet);   // 대화방에서 글로 정한 주로
        if (track == null) {
            track = races.lastManualTrack(today, c.race.meet).orElse("건조");
            warn.add("주로 상태를 못 읽어 '" + track + "'(으)로 계산했습니다. 다르면 \"" + c.race.meetName + " 다습\"처럼 글로 보내 두면 이후 사진에 적용됩니다.");
        }
        List<Integer> missing = new ArrayList<>();
        for (Integer no : c.race.names.keySet()) if (!r.odds.containsKey(no)) missing.add(no);
        if (!missing.isEmpty()) warn.add("배당을 못 읽은 마번 " + missing + " 은 출전 취소로 계산했습니다.");

        Map<Integer, String> odds = new HashMap<>(), bwd = new HashMap<>();
        for (Integer no : c.race.names.keySet()) {
            odds.put(no, r.odds.containsKey(no) ? String.valueOf(r.odds.get(no)) : "");
            bwd.put(no, r.bwd.containsKey(no) ? String.valueOf(r.bwd.get(no)) : "");
        }
        races.saveInput(today, c.race.meet, c.race.rcNo, track, odds, bwd, by);
        RaceView v = races.view(today, c.race.meet, c.race.rcNo).orElseThrow(IllegalStateException::new);
        return RaceSummary.of(v, publicUrl, by, warn);
    }

    // ---------------- 자동 캡처 (PC + 폰, 출발 10분·3분 전) ----------------

    /** 자동 캡처 처리 결과 */
    public static class Shot {
        public final boolean ok; public final String race, message;
        Shot(boolean ok, String race, String message) { this.ok = ok; this.race = race; this.message = message; }
    }

    /**
     * 자동 캡처로 올라온 배당 스크린샷. 찍는 쪽이 어느 경주인지 알고 찍으므로 그 경주로 저장하고
     * (화면에서 읽은 경마장·경주가 다르면 저장하지 않음) 텔레그램 허용 대화에 결과를 알린다.
     * 실패하면 "수동으로 올려 주세요" 알림을 보낸다.
     */
    public Shot autoShot(List<ScreenshotReader.Image> imgs, String date, int meet, int rc, String by) {
        String label = date.substring(4, 6) + "/" + date.substring(6) + " " + meetName(meet) + " " + rc + "R";
        try {
            if (!reader.isEnabled()) return fail(label, "스크린샷 읽기가 꺼져 있습니다 (ANTHROPIC_API_KEY 필요)");
            RaceRef race = null;
            for (RaceRef x : races.racesOn(date)) if (x.meet == meet && x.rcNo == rc) race = x;
            if (race == null) return fail(label, "이 경주 데이터가 없습니다");
            label = date.substring(4, 6) + "/" + date.substring(6) + " " + race.meetName + " " + rc + "R";
            ScreenshotReader.Reading r = reader.read(imgs, race.meetName, rc, race.names);
            if (r.result) return fail(label, "결과 화면이 찍혔습니다");
            if (r.raceNoSeen != null && r.raceNoSeen != rc) return fail(label, "화면의 경주 번호가 " + r.raceNoSeen + "R 입니다 (다른 경주 화면)");
            Integer seenMeet = r.meetSeen == null ? null : meetOf(r.meetSeen);
            if (seenMeet != null && seenMeet != meet) return fail(label, "화면의 경마장이 " + r.meetSeen + " 입니다 (다른 경마장 화면)");
            if (r.odds.size() < 2) return fail(label, "배당을 2두 이상 읽지 못했습니다");
            // 출전표 화면은 경주 번호가 스크롤로 가려질 수 있어 말 이름으로도 확인: 읽은 이름의 절반 넘게 맞아야 함
            int seen = 0, match = 0;
            for (Map.Entry<Integer, String> e : r.names.entrySet()) {
                if (e.getValue() == null || e.getValue().trim().isEmpty()) continue;
                seen++;
                if (same(race.names.get(e.getKey()), e.getValue())) match++;
            }
            if (seen >= 2 && match * 2 <= seen) return fail(label, "화면의 말 이름이 이 경주 출전마와 다릅니다 (" + match + "/" + seen + "두 일치)");
            Hint hint = new Hint();
            hint.meet = meet; hint.rc = rc; hint.date = LocalDate.parse(date, DateTimeFormatter.BASIC_ISO_DATE);
            String msg = saveOdds(date, new Choice(race, "자동 캡처로 " + race.meetName + " " + rc + "R 를 찍었습니다."), r, hint, by);
            for (Long chat : chats) safeSend(chat, msg);
            return new Shot(true, label, "저장했습니다");
        } catch (Exception e) {
            log.warn("자동 캡처 처리 실패 {}", label, e);
            return fail(label, "처리 중 오류: " + e.getMessage());
        }
    }

    private Shot fail(String label, String why) {
        String msg = "⚠️ 자동 캡처 " + label + ": " + why + ". 필요하면 배당 화면을 직접 보내 주세요.";
        tellAll(msg);
        return new Shot(false, label, why);
    }

    /** 허용 대화 모두에게 알림 (텔레그램이 꺼져 있으면 아무것도 안 함) */
    void tellAll(String msg) {
        if (tg.isEnabled()) for (Long chat : chats) safeSend(chat, msg);
    }

    private static String meetName(int meet) { return meet == 1 ? "서울" : meet == 2 ? "제주" : meet == 3 ? "부경" : meet == 4 ? "영천" : meet + "번 경마장"; }

    // ---------------- 결과 ----------------

    static final Pattern RESULT_WORD = Pattern.compile("결과|착순");

    /** 글로 받은 결과: 날짜·경마장·경주, 착순(마번 순서), 취소 마번, 1착 단승 배당 */
    static class ResultText {
        Hint hint;
        final List<Integer> order = new ArrayList<>();
        final Set<Integer> scratched = new TreeSet<>();
        Double winOdds;
    }

    /**
     * "서울 7 결과 5-2-7", "결과 부경3R 4 1 9 취소 6", "11/15 서울 7 결과 3,2,1 단승 8.8", "제주 2 결과 1착 5 2착 3 3착 8".
     * 경주 번호는 "R/경주"가 붙은 숫자, 없으면 맨 앞 숫자. 나머지 숫자가 1착부터 차례로 마번.
     */
    static ResultText parseResult(String s, LocalDate today) {
        ResultText out = new ResultText();
        Matcher w = Pattern.compile("단승\\s*(?:\\d{1,2}\\s*번\\s*)?(\\d{1,3}(?:\\.\\d)?)\\s*배?|(\\d{1,3}\\.\\d)\\s*배").matcher(s);
        if (w.find()) { out.winOdds = Double.valueOf(w.group(1) != null ? w.group(1) : w.group(2)); s = s.substring(0, w.start()) + " " + s.substring(w.end()); }
        Matcher x = Pattern.compile("(?:취소|제외)\\s*((?:\\d{1,2}\\s*번?\\s*[,·/]?\\s*)+)").matcher(s);
        if (x.find()) {
            for (String n : x.group(1).split("\\D+")) if (!n.isEmpty()) out.scratched.add(Integer.parseInt(n));
            s = s.substring(0, x.start()) + " " + s.substring(x.end());
        }
        // "결과" 앞은 경주, 뒤는 착순. "결과 서울 7 5-2-7" 처럼 앞에 오면 뒤쪽 첫 경주 번호까지를 경주로 본다
        Matcher k = RESULT_WORD.matcher(s);
        String head = s, tail = "";
        if (k.find()) { head = s.substring(0, k.start()); tail = s.substring(k.end()); }
        if (!head.matches("(?s).*\\d.*")) {
            Matcher rm = Pattern.compile("\\d{1,2}\\s*(?:R|r|경주)|\\d{1,2}").matcher(tail);
            if (rm.find()) { head = head + " " + tail.substring(0, rm.end()); tail = tail.substring(rm.end()); }
        }
        out.hint = parseCaption(head, today);
        out.hint.result = true;
        s = tail;
        Matcher pairs = Pattern.compile("([1-9])\\s*착\\s*(\\d{1,2})").matcher(s);
        Map<Integer, Integer> byPlace = new TreeMap<>();
        while (pairs.find()) byPlace.put(Integer.parseInt(pairs.group(1)), Integer.parseInt(pairs.group(2)));
        if (!byPlace.isEmpty()) out.order.addAll(byPlace.values());
        else {
            Matcher n = Pattern.compile("\\d{1,2}").matcher(s);
            while (n.find()) out.order.add(Integer.parseInt(n.group()));
        }
        return out;
    }

    static final String RESULT_HELP = "결과는 \"서울 7 결과 5-2-7\"처럼 경마장·경주·착순(1착부터 마번)을 적어 주세요. "
            + "취소마는 \"취소 4\", 1착 확정 배당은 \"단승 6.2\"를 덧붙이면 됩니다. 결과 화면 스크린샷에 캡션 \"결과\"를 달아 보내도 됩니다.";

    void handleResultText(long chat, long msgId, String text, String by) throws Exception {
        LocalDate todayDate = LocalDate.now(clock.withZone(KST));
        ResultText rt = parseResult(text, todayDate);
        if (rt.hint.rc == null || rt.order.isEmpty()) { tg.sendMessage(chat, RESULT_HELP, msgId); return; }
        String date = (rt.hint.date != null ? rt.hint.date : todayDate).format(DateTimeFormatter.BASIC_ISO_DATE);
        List<RaceRef> pool = new ArrayList<>();
        for (RaceRef c : races.racesOn(date)) if (c.rcNo == rt.hint.rc && (rt.hint.meet == null || c.meet == rt.hint.meet)) pool.add(c);
        if (pool.isEmpty()) {
            tg.sendMessage(chat, "(" + date.substring(4, 6) + "/" + date.substring(6) + ") " + (rt.hint.meet == null ? "" : "그 경마장 ") + rt.hint.rc + "경주 데이터가 없습니다.", msgId);
            return;
        }
        if (pool.size() > 1) {
            List<String> names = new ArrayList<>();
            for (RaceRef c : pool) names.add(c.meetName);
            tg.sendMessage(chat, String.join("·", names) + " 모두 " + rt.hint.rc + "경주가 있습니다. \"" + names.get(0) + " " + rt.hint.rc + " 결과 …\"처럼 경마장을 적어 주세요.", msgId);
            return;
        }
        RaceRef race = pool.get(0);
        Set<Integer> seen = new HashSet<>();
        for (Integer no : rt.order) if (!seen.add(no)) { tg.sendMessage(chat, no + "번이 두 번 적혀 있습니다. " + RESULT_HELP, msgId); return; }
        Map<Integer, Integer> ords = new LinkedHashMap<>();
        for (int i = 0; i < rt.order.size(); i++) ords.put(rt.order.get(i), i + 1);
        Map<Integer, Double> fin = new HashMap<>();
        List<String> warn = new ArrayList<>();
        if (rt.winOdds != null) fin.put(rt.order.get(0), rt.winOdds);
        saveAndReply(chat, msgId, date, race, ords, rt.scratched, fin, by, warn);
    }

    void handleResultPhoto(long chat, long msgId, String date, Choice c, ScreenshotReader.Reading r, String by) throws Exception {
        if (r.ord.isEmpty()) {
            tg.sendMessage(chat, "착순을 읽지 못했습니다 (" + c.race.meetName + " " + c.race.rcNo + "R). 순위가 보이는 화면으로 다시 보내거나, " + RESULT_HELP, msgId);
            return;
        }
        Map<Integer, Integer> ords = new LinkedHashMap<>();
        Set<Integer> places = new HashSet<>();
        for (Map.Entry<Integer, Integer> e : r.ord.entrySet())
            if (c.race.names.containsKey(e.getKey()) && places.add(e.getValue())) ords.put(e.getKey(), e.getValue());   // 동착은 첫 말만
        List<String> warn = new ArrayList<>();
        warn.add(c.how);
        Integer winner = null;
        for (Map.Entry<Integer, Integer> e : ords.entrySet()) if (e.getValue() == 1) winner = e.getKey();
        if (winner == null) warn.add("1착을 읽지 못했습니다. 다르면 \"" + c.race.meetName + " " + c.race.rcNo + " 결과 5-2-7\"처럼 글로 다시 보내 주세요.");
        else if (!r.odds.containsKey(winner)) warn.add("1착 확정 단승 배당을 못 읽어, ★ 적중이면 기록할 때 배당으로 정산합니다.");
        saveAndReply(chat, msgId, date, c.race, ords, r.scratched, r.odds, by, warn);
    }

    private void saveAndReply(long chat, long msgId, String date, RaceRef race, Map<Integer, Integer> ords, Set<Integer> scratched,
                              Map<Integer, Double> fin, String by, List<String> warn) throws Exception {
        try {
            races.saveResult(date, race.meet, race.rcNo, ords, scratched, fin);
        } catch (IllegalArgumentException e) {
            tg.sendMessage(chat, race.meetName + " " + race.rcNo + "R: " + e.getMessage() + ". " + RESULT_HELP, msgId);
            return;
        }
        RaceView v = races.view(date, race.meet, race.rcNo).orElseThrow(IllegalStateException::new);
        String msg = RaceSummary.result(v, publicUrl, by, warn);
        tg.sendMessage(chat, msg, msgId);
        for (Long other : chats) if (other != chat) safeSend(other, msg);
    }

    /** "다습" / "제주 포화" / "함수율 12" / "부경 8%" → 오늘 그 경마장(없으면 오늘 경주가 있는 경마장 전부)의 주로 */
    void handleTrackText(long chat, long msgId, String text) throws Exception {
        String t = text.trim();
        if (t.isEmpty() || t.length() > 20) return;
        String track = trackOf(t);
        if (track == null) return;
        LocalDate day = LocalDate.now(clock.withZone(KST));
        String date = day.format(DateTimeFormatter.BASIC_ISO_DATE);
        Integer meet = meetOf(t);
        Map<Integer, String> meets = new TreeMap<>();
        for (RaceRef r : races.racesOn(date)) if (meet == null || r.meet == meet) meets.put(r.meet, r.meetName);
        if (meets.isEmpty()) { tg.sendMessage(chat, "오늘 " + (meet == null ? "" : "그 경마장 ") + "경주 데이터가 없어 주로를 정하지 못했습니다.", msgId); return; }
        for (Integer m : meets.keySet()) tracks.put(date + "-" + m, track);
        tg.sendMessage(chat, String.join("·", meets.values()) + " 주로를 <b>" + track + "</b>(으)로 정했습니다. 이후 스크린샷에 적용합니다"
                + (meet == null && meets.size() > 1 ? " (경마장마다 다르면 \"제주 다습\"처럼 따로 보내 주세요)" : "") + ".", msgId);
    }

    /** 주로 낱말 또는 함수율(%)을 5단계로 */
    static String trackOf(String s) {
        for (String t : RaceService.TRACKS) if (s.contains(t)) return t;
        Matcher m = Pattern.compile("(?:함수율\\s*(\\d{1,2})\\s*%?|(\\d{1,2})\\s*%)").matcher(s);
        if (!m.find()) return null;
        int v = Integer.parseInt(m.group(1) != null ? m.group(1) : m.group(2));
        return v <= 5 ? "건조" : v <= 9 ? "양호" : v <= 14 ? "다습" : v <= 19 ? "포화" : "불량";
    }

    /** 웹에서 저장했을 때: 허용 대화 전부에 요약 */
    public void notifyAll(String date, int meet, int rc, String by) {
        if (!tg.isEnabled() || chats.isEmpty()) return;
        Thread t = new Thread(() -> {
            try {
                races.view(date, meet, rc).ifPresent(v -> {
                    String msg = RaceSummary.of(v, publicUrl, by, null);
                    for (Long c : chats) safeSend(c, msg);
                });
            } catch (RuntimeException e) {
                log.warn("텔레그램 알림 실패", e);
            }
        }, "telegram-notify");
        t.setDaemon(true);
        t.start();
    }

    private void safeSend(long chat, String msg) {
        try { tg.sendMessage(chat, msg, null); } catch (Exception e) { log.warn("텔레그램 전송 실패 {}: {}", chat, e.getMessage()); }
    }

    // ---------------- 어느 경주인가 ----------------

    static class Hint { Integer meet, rc; String track; LocalDate date; boolean result; }

    static Hint parseCaption(String s) { return parseCaption(s, LocalDate.now(KST)); }

    /** 캡션: "서울 7", "부경5R", "제주 3경주 다습", "7", "11/15 서울7", "11월 15일 서울 7" */
    static Hint parseCaption(String s, LocalDate today) {
        Hint h = new Hint();
        if (s == null) return h;
        Matcher dm = Pattern.compile("(\\d{1,2})\\s*(?:[/.\\-]|월)\\s*(\\d{1,2})\\s*일?").matcher(s);
        if (dm.find()) {
            try {
                LocalDate d = LocalDate.of(today.getYear(), Integer.parseInt(dm.group(1)), Integer.parseInt(dm.group(2)));
                if (d.isAfter(today.plusDays(7))) d = d.minusYears(1);   // 1월에 "12/28" 처럼 작년 날짜
                h.date = d;
                s = s.substring(0, dm.start()) + " " + s.substring(dm.end());   // 날짜 숫자를 경주 번호로 읽지 않게
            } catch (java.time.DateTimeException ignore) { /* 날짜가 아님 */ }
        }
        for (Map.Entry<String, Integer> e : MEETS.entrySet()) if (s.contains(e.getKey())) { h.meet = e.getValue(); break; }
        h.result = RESULT_WORD.matcher(s).find();
        h.track = trackOf(s);
        if (h.track != null) s = s.replaceAll("함수율\\s*\\d{1,2}\\s*%?|\\d{1,2}\\s*%", " ");   // 함수율 숫자를 경주 번호로 읽지 않게
        Matcher mm = Pattern.compile("(\\d{1,2})\\s*(?:R|r|경주)?").matcher(s);
        if (mm.find()) { int n = Integer.parseInt(mm.group(1)); if (n >= 1 && n <= 20) h.rc = n; }
        return h;
    }

    static class Choice {
        final RaceRef race; final String how;
        Choice(RaceRef race, String how) { this.race = race; this.how = how; }
    }

    /**
     * 순서: 캡션 경마장·경주 → 화면의 경마장·경주 번호 → 마명 일치 → 출발 전 가장 가까운 경주.
     * 마릿수(배당을 읽은 수)가 출전마 수와 같은지도 본다.
     */
    static Choice choose(List<RaceRef> cands, ScreenshotReader.Reading r, Hint hint, LocalDateTime now) {
        return choose(cands, r, hint, now, false);
    }

    /** result=true 면 결과 화면: 출발 시각이 이미 지난 경주 중 가장 최근 것을 더 높게 본다 */
    static Choice choose(List<RaceRef> cands, ScreenshotReader.Reading r, Hint hint, LocalDateTime now, boolean result) {
        Integer meet = hint.meet != null ? hint.meet : (r.meetSeen == null ? null : meetOf(r.meetSeen));
        Integer rc = hint.rc != null ? hint.rc : r.raceNoSeen;
        List<RaceRef> pool = new ArrayList<>();
        for (RaceRef c : cands) if ((meet == null || c.meet == meet) && (rc == null || c.rcNo == rc)) pool.add(c);
        if (pool.isEmpty() && rc != null) for (RaceRef c : cands) if (c.rcNo == rc) pool.add(c);   // 경마장을 잘못 읽었을 때
        if (pool.isEmpty()) pool.addAll(cands);

        RaceRef best = null; double bestScore = -1e9; int bestNames = 0;
        for (RaceRef c : pool) {
            int names = 0;
            for (Map.Entry<Integer, String> e : r.names.entrySet())
                if (same(c.names.get(e.getKey()), e.getValue())) names++;
            double score = names * 10;
            int seen = Math.max(r.odds.size(), r.names.size());
            if (seen > 0 && seen == c.names.size()) score += 5;
            LocalDateTime st = start(c);
            if (st != null) {
                long min = Duration.between(now, st).toMinutes();
                if (result) {
                    if (min <= 0) score += 3 - Math.min(-min, 600) / 200.0;   // 이미 출발한 경주, 최근일수록
                    else score -= 5 + Math.min(min, 600) / 200.0;
                } else if (min >= -3) score += 3 - Math.min(min, 600) / 200.0;   // 출발 전(또는 막 출발), 가까울수록
                else score -= 5 + Math.min(-min, 600) / 200.0;          // 이미 지난 경주
            }
            if (score > bestScore) { bestScore = score; best = c; bestNames = names; }
        }
        if (best == null) return null;
        String how;
        if (hint.meet != null && hint.rc != null) how = "캡션대로 " + best.meetName + " " + best.rcNo + "R";
        else if (pool.size() == 1 && rc != null) how = "화면의 경주 번호로 " + best.meetName + " " + best.rcNo + "R";
        else if (bestNames >= 2) how = "마명 " + bestNames + "개가 맞아 " + best.meetName + " " + best.rcNo + "R";
        else if (result) how = "가장 최근에 출발한 " + best.meetName + " " + best.rcNo + "R 로 골랐습니다. 다르면 캡션에 \"부경 5 결과\"처럼 적어 다시 보내 주세요";
        else how = "출발 시각이 가장 가까워 " + best.meetName + " " + best.rcNo + "R 로 골랐습니다. 다르면 캡션에 \"부경 5\"처럼 적어 다시 보내 주세요";
        return new Choice(best, how);
    }

    static Integer meetOf(String s) {
        for (Map.Entry<String, Integer> e : MEETS.entrySet()) if (s.contains(e.getKey())) return e.getValue();
        return null;
    }

    static boolean same(String a, String b) {
        if (a == null || b == null) return false;
        String x = a.replaceAll("\\s", ""), y = b.replaceAll("\\s", "");
        return !x.isEmpty() && (x.equals(y) || (y.length() >= 2 && (x.contains(y) || y.contains(x))));
    }

    static LocalDateTime start(RaceRef c) {
        try {
            String t = c.stTime == null ? "" : c.stTime.trim();
            if (!t.matches("\\d{1,2}:\\d{2}")) return null;
            String[] hm = t.split(":");
            return LocalDate.parse(c.date, DateTimeFormatter.BASIC_ISO_DATE).atTime(Integer.parseInt(hm[0]), Integer.parseInt(hm[1]));
        } catch (RuntimeException e) {
            return null;
        }
    }

    private static String name(JsonNode from) {
        String n = from.path("first_name").asText("");
        if (n.isEmpty()) n = from.path("username").asText("telegram");
        return n.length() > 20 ? n.substring(0, 20) : n;
    }

    private static void sleep(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }
}
