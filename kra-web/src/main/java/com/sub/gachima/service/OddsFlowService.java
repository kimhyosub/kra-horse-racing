package com.sub.gachima.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sub.gachima.domain.DayInput;
import com.sub.gachima.domain.Entry;
import com.sub.gachima.domain.Race;
import com.sub.gachima.domain.Repositories.DayInputRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.IOException;
import java.time.Duration;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 배당 흐름 (주인 전용): 출발 15·10·5분 전에 저장된 배당을 이어 붙여 말마다 인기 순위가 어떻게 움직였는지 보고,
 * 그렇게 움직인 말이 마지막 배당으로 예상한 것보다 3착 안에 더 자주 들었는지 쌓아서 센다.
 * 기준을 '마지막 배당'으로 두는 이유: 올라온 만큼은 이미 그 배당에 반영돼 있으므로, 그 이상이 있어야 흐름에 정보가 있다.
 */
@Service
public class OddsFlowService {

    /** 출발 몇 분 전 칸: 왼쪽부터 */
    public static final int[] BUCKETS = {15, 10, 5};
    /** 이보다 일찍 넣은 배당은 흐름에 넣지 않는다 (분) */
    static final int EARLIEST = 25;
    /** 이 건수 전에는 차이를 판단하지 않는다 */
    static final int ENOUGH = 100;
    private static final Pattern HHMM = Pattern.compile("(\\d{1,2}):(\\d{2})");

    private final DayInputRepository inputs;
    private final ObjectMapper om;

    public OddsFlowService(DayInputRepository inputs, ObjectMapper om) { this.inputs = inputs; this.om = om; }

    public enum Kind {
        JUMP("크게 올라 3위 안", "3계단 이상 올라 3위 안"),
        ENTER("3위 안 진입", "4위 밖 → 3위 안"),
        /** 진입과 견주는 말: 처음부터 마지막까지 3위 안 */
        STAY("원래 3위 안", "처음부터 마지막까지 3위 안"),
        UP("크게 오름", "순위 3계단 이상 오르거나 배당 25% 이상 하락"),
        DOWN("크게 내림", "순위 3계단 이상 내리거나 배당 33% 이상 상승"),
        STEADY("거의 그대로", "위 오름·내림에 해당 없음"),
        ALL("전체", "비교한 모든 말");

        public final String label, rule;
        Kind(String label, String rule) { this.label = label; this.rule = rule; }
    }

    /** 앞 배당·순위와 마지막 배당·순위로 어떤 움직임인지 */
    static Set<Kind> kinds(int earlyRank, int lateRank, double early, double late) {
        Set<Kind> out = EnumSet.noneOf(Kind.class);
        if (lateRank <= 3 && earlyRank - lateRank >= 3) out.add(Kind.JUMP);
        if (earlyRank >= 4 && lateRank <= 3) out.add(Kind.ENTER);
        if (earlyRank <= 3 && lateRank <= 3) out.add(Kind.STAY);
        if (earlyRank - lateRank >= 3 || late <= early * 0.75) out.add(Kind.UP);
        if (lateRank - earlyRank >= 3 || late >= early * 1.33) out.add(Kind.DOWN);
        if (!out.contains(Kind.UP) && !out.contains(Kind.DOWN)) out.add(Kind.STEADY);
        out.add(Kind.ALL);
        return out;
    }

    /** 배당이 낮은 순서의 순위 (같은 배당은 같은 순위) */
    static Map<Integer, Integer> ranks(Map<Integer, Double> odds, Set<Integer> nos) {
        Map<Integer, Integer> out = new HashMap<>();
        for (Integer no : nos) {
            int r = 1;
            for (Integer other : nos) if (odds.get(other) < odds.get(no)) r++;
            out.put(no, r);
        }
        return out;
    }

    /** 출발 몇 분 전 → 칸 번호 (0=15분, 1=10분, 2=5분), 범위 밖이면 -1. 출발 뒤 입력은 쓰지 않는다 */
    static int bucket(double minutes) {
        if (minutes < 0 || minutes > EARLIEST) return -1;
        return minutes > 12 ? 0 : minutes > 7 ? 1 : 2;
    }

    static LocalDateTime start(String date, String stTime) {
        Matcher m = HHMM.matcher(stTime == null ? "" : stTime);
        if (!m.find()) return null;
        return LocalDate.parse(date, DateTimeFormatter.BASIC_ISO_DATE)
                .atTime(LocalTime.of(Integer.parseInt(m.group(1)) % 24, Integer.parseInt(m.group(2))));
    }

    /** 한 화면: 고른 날의 경주별 흐름 + 지금까지 모든 날의 기록. date 가 없거나 자료가 없는 날이면 가장 최근 날 */
    @Transactional(readOnly = true)
    public Page page(String date) {
        Map<Race, List<DayInput>> byRace = new LinkedHashMap<>();
        // createdAt 은 서버를 -Duser.timezone=Asia/Seoul 로 띄워 한국 시각이다 (stTime 과 같은 시계)
        for (DayInput in : inputs.findBySourceOrderByCreatedAtAscIdAsc(RaceService.SRC_MANUAL))
            byRace.computeIfAbsent(in.getRace(), k -> new ArrayList<>()).add(in);

        List<RaceFlow> flows = new ArrayList<>();
        for (Map.Entry<Race, List<DayInput>> e : byRace.entrySet()) {
            RaceFlow f = flow(e.getKey(), e.getValue());
            if (f != null) flows.add(f);
        }

        Page p = new Page();
        for (Kind k : Kind.values()) p.tallies.add(new Tally(k));
        for (RaceFlow f : flows) {
            if (!f.done) continue;
            boolean counted = false;
            for (Row r : f.rows) {
                if (!r.compared || !r.ran) continue;
                for (Tally t : p.tallies) if (r.kinds.contains(t.kind)) t.add(r.expected, r.hit);
                counted = true;
            }
            if (counted) p.races++;
        }
        Map<Kind, Tally> byKind = new EnumMap<>(Kind.class);
        for (Tally t : p.tallies) byKind.put(t.kind, t);
        for (RaceFlow f : flows)
            for (Row r : f.rows)
                for (Kind k : new Kind[]{Kind.JUMP, Kind.ENTER, Kind.UP, Kind.DOWN})
                    if (r.compared && r.kinds.contains(k)) { r.record = byKind.get(k); break; }

        TreeSet<String> dates = new TreeSet<>(Collections.reverseOrder());
        for (RaceFlow f : flows) dates.add(f.date);
        p.dates.addAll(dates);
        p.date = date != null && dates.contains(date) ? date : dates.isEmpty() ? null : dates.first();
        for (RaceFlow f : flows) if (f.date.equals(p.date)) p.flows.add(f);
        p.flows.sort(Comparator.comparing((RaceFlow f) -> f.stTime).reversed().thenComparingInt(f -> f.meet));
        return p;
    }

    /** 경주 하나. 출발 전 배당이 하나도 없으면 null */
    private RaceFlow flow(Race race, List<DayInput> list) {
        String date = race.getMeetDay().getRaceDate();
        LocalDateTime start = start(date, race.getStTime());
        if (start == null) return null;
        DayInput[] pick = new DayInput[BUCKETS.length];
        for (DayInput in : list) {   // 오래된 것부터라 칸마다 마지막 것이 남는다
            if (in.getCreatedAt() == null) continue;
            int b = bucket(Duration.between(in.getCreatedAt(), start).getSeconds() / 60.0);
            if (b >= 0 && !odds(in).isEmpty()) pick[b] = in;
        }
        RaceFlow f = new RaceFlow();
        f.date = date; f.meet = race.getMeetDay().getMeet(); f.meetName = race.getMeetDay().getMeetName();
        f.rcNo = race.getRcNo(); f.stTime = race.getStTime();
        List<Map<Integer, Double>> snaps = new ArrayList<>();
        for (int b = 0; b < BUCKETS.length; b++) {
            if (pick[b] == null) continue;
            long min = Math.round(Duration.between(pick[b].getCreatedAt(), start).getSeconds() / 60.0);
            f.columns.add(new Column(BUCKETS[b], min));
            snaps.add(odds(pick[b]));
        }
        if (snaps.isEmpty()) return null;

        Map<Integer, Double> first = snaps.get(0), last = snaps.get(snaps.size() - 1);
        // 순위는 앞·마지막 모두에 있는 말끼리 (한쪽 사진에서 빠진 말 때문에 순위가 뛰지 않게)
        Set<Integer> common = new TreeSet<>(last.keySet());
        common.retainAll(first.keySet());
        boolean two = snaps.size() >= 2;
        Map<Integer, Integer> early = ranks(first, common), late = ranks(last, common);

        List<Integer> nos = new ArrayList<>(last.keySet());
        double[] win = new double[nos.size()];
        for (int i = 0; i < nos.size(); i++) win[i] = 1 / last.get(nos.get(i));
        double[] top3 = Top3Calib.of(win);

        int field = race.getEntries().size();
        Map<Integer, Entry> entries = new HashMap<>();
        for (Entry e : race.getEntries()) {
            entries.put(e.getChulNo(), e);
            if (Entry.isResult(e.getFinishOrd(), field)) f.done = true;
        }
        for (int i = 0; i < nos.size(); i++) {
            int no = nos.get(i);
            Entry e = entries.get(no);
            if (e == null) continue;
            Row r = new Row();
            r.no = no; r.name = e.getHrName();
            for (Map<Integer, Double> s : snaps) r.odds.add(s.get(no));
            r.lateOdds = last.get(no);
            r.expected = top3 == null ? 0 : top3[i];
            if (two && common.contains(no)) {
                r.compared = true;
                r.earlyRank = early.get(no); r.lateRank = late.get(no);
                r.kinds = kinds(r.earlyRank, r.lateRank, first.get(no), last.get(no));
            }
            r.ord = e.getFinishOrd();
            r.ran = Entry.isResult(r.ord, field);
            r.hit = r.ran && r.ord <= 3;
            f.rows.add(r);
        }
        f.rows.sort(Comparator.comparingDouble((Row r) -> r.lateOdds).thenComparingInt(r -> r.no));
        return f;
    }

    private Map<Integer, Double> odds(DayInput in) {
        if (in.getOddsJson() == null || in.getOddsJson().isEmpty()) return Collections.emptyMap();
        try {
            Map<Integer, Double> m = om.readValue(in.getOddsJson(), new TypeReference<Map<Integer, Double>>() {});
            m.values().removeIf(v -> v == null || v < 1.0);
            return m;
        } catch (IOException e) { return Collections.emptyMap(); }
    }

    // ---------------- 화면용 값 ----------------

    public static class Page {
        public String date;
        public final List<String> dates = new ArrayList<>();
        public final List<RaceFlow> flows = new ArrayList<>();
        public final List<Tally> tallies = new ArrayList<>();
        /** 기록에 들어간 경주 수 (결과가 있고 배당이 두 번 이상) */
        public int races;
        public String label(String d) { return d.substring(4, 6) + "." + d.substring(6); }
    }

    public static class RaceFlow {
        public String date, meetName, stTime;
        public int meet, rcNo;
        public boolean done;
        public final List<Column> columns = new ArrayList<>();
        public final List<Row> rows = new ArrayList<>();
    }

    public static class Column {
        public final int bucket; public final long minutes;
        Column(int bucket, long minutes) { this.bucket = bucket; this.minutes = minutes; }
    }

    public static class Row {
        public int no, earlyRank, lateRank;
        public String name;
        public Integer ord;
        public boolean compared, ran, hit;
        public double lateOdds, expected;
        /** 칸마다의 배당 (그 사진에 없으면 null) */
        public final List<Double> odds = new ArrayList<>();
        public Set<Kind> kinds = EnumSet.noneOf(Kind.class);
        /** 이 말처럼 움직인 말들의 지금까지 기록 (움직임이 없으면 null) */
        public Tally record;
        public boolean isUp() { return kinds.contains(Kind.UP) || kinds.contains(Kind.ENTER); }
        public boolean isDown() { return kinds.contains(Kind.DOWN); }
        public String getMove() { return !compared ? "-" : earlyRank + "위 → " + lateRank + "위"; }
        public String getExpectedText() { return Math.round(expected * 100) + "%"; }
        public String getOrdLabel() { return !ran ? "" : ord >= Entry.ORD_OUT ? "착외" : ord + "착"; }
    }

    public static class Tally {
        public final Kind kind;
        public int n, hits;
        double exp, var;
        Tally(Kind kind) { this.kind = kind; }
        void add(double q, boolean hit) { n++; if (hit) hits++; exp += q; var += q * (1 - q); }
        private static String pct(double v) { return Math.round(v * 100) + "%"; }
        public String getActualText() { return n == 0 ? "-" : pct((double) hits / n); }
        public String getExpectedText() { return n == 0 ? "-" : pct(exp / n); }
        public String getDiffText() { return n == 0 ? "-" : String.format("%+.0f%%p", (hits - exp) / n * 100); }
        /** 우연으로도 생길 수 있는 범위(표준편차의 2배)와 비교 */
        public String getVerdict() {
            if (n < ENOUGH) return "아직 판단 이름 (" + ENOUGH + "건부터)";
            if (Math.abs(hits - exp) <= 2 * Math.sqrt(var)) return "배당 예상과 차이 없음";
            return hits > exp ? "예상보다 자주" : "예상보다 덜";
        }
    }
}
