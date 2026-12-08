package com.sub.gachima.service;

import com.sub.gachima.service.RaceService.EntryView;
import com.sub.gachima.service.RaceService.RaceView;

import java.util.*;

/**
 * 말 비교: 점수 없이 기록·수치를 항목 묶음별 표로. 칸마다 정렬값(data-v)이 있고,
 * 좋고 나쁨이 분명한 항목(레이팅, 기록, 상금, 승률 …)만 가장 좋은 말을 강조한다.
 * 값은 export_web.py cmp_for 의 cmp 와 facts 에서 온다. 모든 말에 값이 없는 열은 뺀다.
 */
public final class HorseCompare {

    public enum Best { HIGH, LOW, NONE }

    public static class Cell {
        public String text = "-", sub, spark;
        public Double v;
        public List<String> chips;
        public boolean best;
        public boolean isEmpty() { return v == null && "-".equals(text) && chips == null; }
        /** 정렬값: 없는 값은 늘 맨 뒤로 가도록 문자열 빈칸 */
        public String getSortKey() { return v == null ? "" : String.valueOf(v); }
    }

    public static class Col {
        public final String label, hint; public final Best best;
        /** 칸 이름표 (묶음:번호) — 화면에서 칸 고르기·기억에 쓴다 */
        public String key, group;
        Col(String label, String hint, Best best) { this.label = label; this.hint = hint; this.best = best; }
    }

    public static class Row {
        public EntryView h;
        public List<Cell> cells = new ArrayList<>();
    }

    public static class Group {
        public final String key, title, note;
        public List<Col> cols = new ArrayList<>();
        public List<Row> rows = new ArrayList<>();
        Group(String key, String title, String note) { this.key = key; this.title = title; this.note = note; }
    }

    public final List<Group> groups = new ArrayList<>();
    /** 경주 조건 안내: 제목 줄(예: "핸디캡 · 국6등급 · 연령오픈"), 부담 방식 풀이, 부담중량 범위 */
    public String condTitle, condText, budamRange;
    /** 한 장짜리 표: 모든 묶음의 칸을 이어 붙인 것 (말 순서는 묶음마다 같음) */
    public final List<Col> allCols = new ArrayList<>();
    public final List<Row> table = new ArrayList<>();

    /** 진료 기록 전체 (경주 전 1년, 최근 것부터). 기록이 있는 말만, 많은 순 */
    public static class Clinic {
        public EntryView h;
        public List<Map<String, String>> items = new ArrayList<>();
        /** 진료 건수 (장제 기록 뺀 것), 장제 건수 */
        public int n, farrier;
    }
    public final List<Clinic> clinics = new ArrayList<>();
    /** 진료 자료를 받은 말 수 (0이면 아직 못 받음) */
    public int clinicChecked;
    public boolean hasExtra;   // 거래가·진료 자료가 들어왔나

    private interface Maker { Cell make(EntryView h); }

    private static final class ColDef {
        final Col col; final Maker maker;
        ColDef(Col col, Maker maker) { this.col = col; this.maker = maker; }
    }

    /** 이 경주의 연도 (다른 해 날짜에는 연도를 붙임) */
    static final ThreadLocal<String> YEAR = new ThreadLocal<>();

    public static HorseCompare of(RaceView v) {
        YEAR.set(v.date != null && v.date.length() >= 4 ? v.date.substring(0, 4) : null);
        HorseCompare t = new HorseCompare();
        List<EntryView> hs = new ArrayList<>(v.entries);
        hs.sort(Comparator.comparingInt(a -> a.no));
        t.hasExtra = hs.stream().anyMatch(h -> h.cmp.containsKey("amt") || h.cmp.containsKey("clinicN"));

        t.cond(v, hs);
        t.add(hs, new Group("base", "기본", null), Arrays.asList(
                def("나이·성별", null, Best.NONE, h -> {
                    Cell c = new Cell();
                    Integer age = intOf(h.facts.get("age"));
                    String sex = str(h.cmp.get("sex"));
                    if (age == null && sex == null) return c;
                    c.text = (age == null ? "" : age + "세 ") + (sex == null ? "" : sex);
                    c.v = age == null ? null : age.doubleValue();
                    c.sub = str(h.cmp.get("prd"));
                    return c;
                }),
                def("최근 5경주", "왼쪽이 최근", Best.NONE, h -> {
                    Cell c = new Cell();
                    Object r = h.facts.get("recent");
                    if (!(r instanceof List) || ((List<?>) r).isEmpty()) { if (h.firstStart) c.text = "첫 출전"; return c; }
                    c.chips = new ArrayList<>();
                    for (Object o : (List<?>) r) c.chips.add(String.valueOf(o));
                    c.text = "";
                    return c;
                }),
                def("레이팅", "마사회 능력 점수", Best.HIGH, h -> {
                    Double r = dblOf(h.facts.get("rating"));
                    if (r == null || r <= 0) { Cell c = new Cell(); c.text = "아직 없음"; return c; }   // 신마·출전 적은 말은 0(미부여)
                    return num(r, "%.0f", null, false);
                }),
                def("부담중량", "기수 포함 짊어지는 무게", Best.NONE, h -> num(dblOf(h.facts.get("budam")), "%.1f", "kg", false)),
                def("기수", "이름 · 1년 승률", Best.HIGH, h -> person(h.jk, dblOf(h.facts.get("jkWin")), intOf(h.facts.get("jkStarts")))),
                def("조교사", "이름 · 1년 승률", Best.HIGH, h -> person(h.tr, dblOf(h.facts.get("trWin")), intOf(h.facts.get("trStarts"))))));

        t.add(hs, new Group("weight", "마체중", "경주 날 잰 말의 몸무게. 흐름은 최근 5경주"), Arrays.asList(
                def("직전", null, Best.NONE, h -> {
                    List<List<Object>> w = series(h.cmp.get("wt"));
                    if (w.isEmpty()) return new Cell();
                    List<Object> last = w.get(w.size() - 1);
                    Cell c = num(dblOf(last.get(1)), "%.0f", "kg", false);
                    c.sub = String.valueOf(last.get(0));
                    return c;
                }),
                def("흐름", null, Best.NONE, h -> {
                    List<List<Object>> w = series(h.cmp.get("wt"));
                    Cell c = new Cell();
                    if (w.size() < 2) return c;
                    double first = dblOf(w.get(0).get(1)), last = dblOf(w.get(w.size() - 1).get(1));
                    c.spark = spark(w);
                    c.v = last - first;
                    c.text = (c.v > 0 ? "+" : "") + String.format("%.0f", c.v) + "kg";
                    c.sub = w.size() + "경주";
                    return c;
                }),
                def("평균", null, Best.NONE, h -> {
                    List<List<Object>> w = series(h.cmp.get("wt"));
                    if (w.isEmpty()) return new Cell();
                    double s = 0; for (List<Object> x : w) s += dblOf(x.get(1));
                    return num(s / w.size(), "%.0f", "kg", false);
                }),
                def("오늘 증감", "당일 입력", Best.NONE, h -> {
                    if (h.inputBwd == null) return new Cell();
                    Cell c = new Cell();
                    c.v = h.inputBwd;
                    c.text = (h.inputBwd > 0 ? "+" : "") + String.format("%.0f", h.inputBwd) + "kg";
                    return c;
                })));

        t.add(hs, new Group("speed", "속도 · 오늘 " + v.dist + "m", "기록은 초. 막판 200m·초반 순위·1착과 차이는 최근 4경주 평균. 오늘 거리 환산은 경마장·거리별 기준 기록 비율과 그날 주로 빠르기로 계산한 추정(평균 오차 약 1.3~1.4초). 그 말이 1년 안에 오늘 거리를 뛴 적이 있으면 그 기록을 35% 섞음"), Arrays.asList(
                def("같은 거리 최고", null, Best.LOW, h -> {
                    Map<String, Object> b = obj(h.cmp.get("best"));
                    Double tm = dblOf(b.get("t"));
                    if (tm == null) return new Cell();
                    Cell c = new Cell(); c.v = tm; c.text = time(tm);
                    c.sub = intOf(b.get("n")) + "전 · " + md(str(b.get("d")));
                    return c;
                }),
                def("같은 거리 최근", "최근 3번 평균", Best.LOW, h -> {
                    Map<String, Object> r = obj(h.cmp.get("recent"));
                    Double tm = dblOf(r.get("t"));
                    if (tm == null) return new Cell();
                    Cell c = new Cell(); c.v = tm; c.text = time(tm);
                    Double best = dblOf(obj(h.cmp.get("best")).get("t"));
                    int n = intOf(r.get("n")) == null ? 0 : intOf(r.get("n"));
                    c.sub = (n > 1 ? n + "번 평균" : "1번") + (best != null && tm - best >= 0.95 ? String.format(" · 최고보다 %.1f초 느림", tm - best) : "");
                    return c;
                }),
                def("직전 기록", null, Best.NONE, h -> {
                    Map<String, Object> l = obj(h.cmp.get("last"));
                    Double tm = dblOf(l.get("t"));
                    if (tm == null) return new Cell();
                    Cell c = new Cell(); c.v = tm; c.text = time(tm);
                    c.sub = intOf(l.get("dist")) + "m · " + md(str(l.get("d")));
                    return c;
                }),
                def("오늘 거리 환산", "직전이 다른 거리·경마장이었던 말만", Best.NONE, h -> {
                    Map<String, Object> cv = obj(h.cmp.get("conv"));
                    Double tm = dblOf(cv.get("t"));
                    Cell c = new Cell();
                    if (tm != null) {
                        c.v = tm; c.text = time(tm);
                        String fm = str(cv.get("fromMeet"));
                        Integer mix = intOf(cv.get("mix"));
                        c.sub = (fm == null ? "" : fm + " ") + intOf(cv.get("from")) + "m 기록 → " + v.dist + "m"
                                + (mix != null && mix > 0 ? " · 같은 거리 " + mix + "번 섞음" : "");
                    }
                    return c;
                }),
                def("막판 200m", "빠를수록 작음", Best.LOW, h -> num(dblOf(h.cmp.get("g1f")), "%.2f", "초", false)),
                def("초반 순위", "출발 직후 몇 번째", Best.NONE, h -> num(dblOf(h.cmp.get("s1")), "%.1f", "위", false)),
                def("선두 확률", "초반 200m 1위로 나설 확률", Best.NONE, h -> {
                    Double p = dblOf(h.facts.get("lead"));
                    return p == null ? new Cell() : num(p * 100, "%.0f", "%", false);
                }),
                def("1착과 차이", null, Best.LOW, h -> num(dblOf(h.cmp.get("gap")), "%.1f", "초", false))));

        t.add(hs, new Group("record", "전적", "1-2-3착 횟수"), Arrays.asList(
                def("통산", null, Best.HIGH, h -> rec(h.cmp, "T")),
                def("최근 1년", null, Best.HIGH, h -> rec(h.cmp, "Y")),
                def("같은 거리", "±100m 입상/출전", Best.NONE, h -> {
                    Integer n = intOf(h.facts.get("distStarts")), p = intOf(h.facts.get("distTop3"));
                    if (n == null) return new Cell();
                    Cell c = new Cell(); c.v = n == 0 ? 0 : (double) p / n;
                    c.text = p + "/" + n;
                    return c;
                })));

        t.add(hs, new Group("money", "상금 · 가격", "상금은 착순 상금 합계"), Arrays.asList(
                def("통산 상금", null, Best.HIGH, h -> won(dblOf(obj(h.cmp.get("prize")).get("T")))),
                def("1년 상금", null, Best.HIGH, h -> won(dblOf(obj(h.cmp.get("prize")).get("Y")))),
                def("최근 거래가", "경매·개별 거래", Best.NONE, h -> {
                    Cell c = won(dblOf(h.cmp.get("amt")));
                    String kind = str(h.cmp.get("amtKind"));
                    if (c.v == null && kind != null) c.text = kind;      // 자가생산 등 거래 없음
                    else if (c.v != null) c.sub = kind;
                    return c;
                }),
                def("혈통", "부마 · 모마", Best.NONE, h -> {
                    String s = str(h.cmp.get("sire")), d = str(h.cmp.get("dam"));
                    Cell c = new Cell();
                    if (s == null && d == null) return c;
                    c.text = s == null ? "-" : s; c.sub = d;
                    return c;
                })));

        t.add(hs, new Group("state", "상태 · 이력", null), Arrays.asList(
                def("쉰 날", "지난 경주 뒤", Best.NONE, h -> {
                    if (h.firstStart) { Cell c = new Cell(); c.text = "첫 출전"; return c; }
                    return num(dblOf(h.facts.get("days")), "%.0f", "일", false);
                }),
                def("진료 기록", clinicHint(hs), Best.NONE, h -> {
                    Integer n = intOf(h.cmp.get("clinicN"));
                    if (n == null) return new Cell();
                    Cell c = new Cell(); c.v = n.doubleValue(); c.text = n + "건";
                    List<?> items = h.cmp.get("clinic") instanceof List ? (List<?>) h.cmp.get("clinic") : Collections.emptyList();
                    for (Object o : items) {                         // 가장 최근 진료 (장제 기록은 건너뜀)
                        Map<String, Object> x = obj(o);
                        if (x.get("f") != null) continue;
                        c.sub = md(str(x.get("d"))) + " " + (str(x.get("ill")) == null ? "" : str(x.get("ill")));
                        break;
                    }
                    return c;
                }),
                def("심판 지적", "최근 180일", Best.NONE, h -> num(dblOf(h.facts.get("ref180")), "%.0f", "건", true))));
        for (EntryView h : hs) {
            if (!h.cmp.containsKey("clinicN")) continue;
            t.clinicChecked++;
            Object o = h.cmp.get("clinic");
            if (!(o instanceof List) || ((List<?>) o).isEmpty()) continue;
            Clinic c = new Clinic(); c.h = h;
            for (Object x : (List<?>) o) {
                Map<String, Object> m = obj(x);
                Map<String, String> it = new LinkedHashMap<>();
                it.put("d", str(m.get("d")) == null ? "" : str(m.get("d")).replace('-', '.'));
                it.put("ill", str(m.get("ill")) == null ? "(병명 없음)" : str(m.get("ill")));
                it.put("place", str(m.get("place")));
                if (m.get("f") != null) { it.put("f", "1"); c.farrier++; } else c.n++;
                ClinicTerms.Explain ex = ClinicTerms.explain(str(m.get("ill")));
                if (ex != null) { it.put("x", ex.text); it.put("lv", ex.getLevelKey()); it.put("lvl", ex.getLevelLabel()); }
                c.items.add(it);
            }
            t.clinics.add(c);
        }
        t.clinicSince = since(hs) == null ? null : since(hs).replace('-', '.');
        t.clinics.sort((a, b) -> b.n != a.n ? b.n - a.n : a.h.no - b.h.no);
        return t;
    }

    /** 부담 종류 풀이 (출전표의 budam 값: 핸디캡, 별정A~D, 마령, 정량 …) */
    static String budamText(String b) {
        if (b == null) return null;
        if (b.contains("핸디")) return "핸디캡 경주: 레이팅이 높은 강한 말일수록 무거운 짐을 지워 차이를 줄인 경주입니다. 레이팅과 부담중량을 함께 보세요. 레이팅에 비해 가벼운 말이 조건상 유리합니다.";
        if (b.contains("별정")) return "별정 경주: 정해진 기본 무게에 조건(그동안의 성적·상금 등)에 따라 무게를 더하거나 빼고, 암말·어린 말은 덜어 준 경주입니다. 부담중량 차이가 핸디캡보다 작은 편입니다.";
        if (b.contains("마령")) return "마령 경주: 나이와 성별로만 무게를 정한 경주입니다. 같은 나이·성별이면 같은 무게라, 무게 보정 없이 실력 그대로 겨룹니다.";
        if (b.contains("정량")) return "정량 경주: 정해진 무게를 지는 경주입니다(성별 등 일부만 조정). 실력 차이가 그대로 드러납니다.";
        return null;
    }

    void cond(RaceView v, List<EntryView> hs) {
        List<String> parts = new ArrayList<>();
        for (String x : Arrays.asList(v.budamType, v.rankCond, v.ageCond, v.sexCond)) if (x != null && !x.isEmpty()) parts.add(x);
        condTitle = parts.isEmpty() ? null : String.join(" · ", parts);
        condText = budamText(v.budamType);
        double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
        for (EntryView h : hs) { Double b = dblOf(h.facts.get("budam")); if (b != null && b > 0) { lo = Math.min(lo, b); hi = Math.max(hi, b); } }
        if (hi > 0) budamRange = hi - lo < 0.05 ? String.format("부담중량 모두 %.1fkg", hi)
                : String.format("부담중량 %.1f~%.1fkg (차이 %.1fkg)", lo, hi, hi - lo);
    }

    /** 진료 기록이 있는 기간: "10/31 이후" (자료가 한 달 남짓부터 쌓여 가므로 기간을 밝힌다) */
    public String clinicSince;

    static String since(List<EntryView> hs) {
        for (EntryView h : hs) { String s = str(h.cmp.get("clinicFrom")); if (s != null) return s; }
        return null;
    }

    static String clinicHint(List<EntryView> hs) {
        String s = since(hs);
        return s == null ? "경주 전 진료" : md(s) + " 이후";
    }

    private void add(List<EntryView> hs, Group g, List<ColDef> defs) {
        List<List<Cell>> byCol = new ArrayList<>();
        List<Col> keep = new ArrayList<>();
        for (ColDef d : defs) {
            List<Cell> cells = new ArrayList<>();
            for (EntryView h : hs) cells.add(d.maker.make(h));
            if (cells.stream().allMatch(Cell::isEmpty)) continue;   // 모든 말에 없으면 열을 뺀다
            markBest(cells, d.col.best);
            byCol.add(cells); keep.add(d.col);
        }
        if (keep.isEmpty()) return;
        for (int i = 0; i < keep.size(); i++) { keep.get(i).key = g.key + i; keep.get(i).group = g.key; }
        g.cols = keep;
        allCols.addAll(keep);
        for (int i = 0; i < hs.size(); i++) {
            Row r = new Row(); r.h = hs.get(i);
            for (List<Cell> cells : byCol) r.cells.add(cells.get(i));
            g.rows.add(r);
            if (table.size() <= i) { Row all = new Row(); all.h = r.h; table.add(all); }
            table.get(i).cells.addAll(r.cells);
        }
        groups.add(g);
    }

    /** 값이 있는 말이 3두 이상일 때만, 가장 좋은 값(동률 포함)을 강조 */
    static void markBest(List<Cell> cells, Best best) {
        if (best == Best.NONE) return;
        List<Cell> has = new ArrayList<>();
        for (Cell c : cells) if (c.v != null) has.add(c);
        if (has.size() < 3) return;
        double top = best == Best.HIGH ? has.stream().mapToDouble(c -> c.v).max().getAsDouble()
                : has.stream().mapToDouble(c -> c.v).min().getAsDouble();
        if (has.stream().allMatch(c -> c.v == top)) return;   // 다 같으면 강조 안 함
        for (Cell c : has) if (Math.abs(c.v - top) < 1e-9) c.best = true;
    }

    private static ColDef def(String label, String hint, Best best, Maker m) { return new ColDef(new Col(label, hint, best), m); }

    /** 기수·조교사: 이름을 크게, 아래에 "1년 승률 12.0% (250전)" */
    static Cell person(String name, Double win, Integer starts) {
        Cell c = new Cell();
        if (name == null && win == null) return c;
        c.text = name == null ? "-" : name;
        c.v = win;
        if (win != null) c.sub = String.format("승률 %.1f%%", win) + (starts != null && starts > 0 ? " · " + starts + "전" : "");
        return c;
    }

    static Cell num(Double v, String fmt, String unit, boolean zeroIsValue) {
        Cell c = new Cell();
        if (v == null) return c;
        c.v = v;
        c.text = String.format(fmt, v) + (unit == null ? "" : unit);
        return c;
    }

    /** 1-2-3착: 정렬·강조는 승률 */
    static Cell rec(Map<String, Object> cmp, String per) {
        Object o = obj(cmp.get("rec")).get(per);
        Cell c = new Cell();
        if (!(o instanceof List) || ((List<?>) o).size() < 4) return c;
        List<?> r = (List<?>) o;
        int n = intOf(r.get(0)), w = intOf(r.get(1));
        c.text = n + "전 " + intOf(r.get(1)) + "-" + intOf(r.get(2)) + "-" + intOf(r.get(3));
        if (n > 0) { c.v = 100.0 * w / n; c.sub = "승률 " + Math.round(c.v) + "%"; }
        else c.text = "0전";
        return c;
    }

    /** 원 → "1억 6,500만" / "3,500만" */
    static Cell won(Double v) {
        Cell c = new Cell();
        if (v == null || v <= 0) return c;
        c.v = v;
        long man = Math.round(v / 10000);
        long eok = man / 10000, rest = man % 10000;
        c.text = eok > 0 ? eok + "억" + (rest > 0 ? String.format(" %,d만", rest) : "") : String.format("%,d만", man);
        return c;
    }

    /** 72.4 → 1:12.4 */
    static String time(double s) {
        int m = (int) (s / 60);
        double r = s - m * 60;
        return m > 0 ? String.format("%d:%04.1f", m, r) : String.format("%.1f", r);
    }

    /** 2026-11-15 → 11/15, 경주와 다른 해면 25년 11/15 */
    static String md(String d) {
        if (d == null || d.length() < 10) return "";
        String y = YEAR.get();
        String pre = y != null && !d.startsWith(y) ? d.substring(2, 4) + "년 " : "";
        return pre + Integer.parseInt(d.substring(5, 7)) + "/" + Integer.parseInt(d.substring(8, 10));
    }

    /** 마체중 흐름 작은 선 (SVG path, 60×18) */
    static String spark(List<List<Object>> w) {
        double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
        for (List<Object> x : w) { double b = dblOf(x.get(1)); lo = Math.min(lo, b); hi = Math.max(hi, b); }
        double span = Math.max(hi - lo, 6);   // 몇 kg 차이를 너무 크게 보이지 않게
        double mid = (hi + lo) / 2;
        StringBuilder p = new StringBuilder();
        for (int i = 0; i < w.size(); i++) {
            double x = 2 + 56.0 * i / (w.size() - 1);
            double y = 9 - (dblOf(w.get(i).get(1)) - mid) / span * 14;
            p.append(i == 0 ? "M" : " L").append(String.format(Locale.ROOT, "%.1f %.1f", x, y));
        }
        return p.toString();
    }

    @SuppressWarnings("unchecked")
    static List<List<Object>> series(Object o) {
        List<List<Object>> out = new ArrayList<>();
        if (!(o instanceof List)) return out;
        for (Object x : (List<?>) o)
            if (x instanceof List && ((List<?>) x).size() >= 2 && ((List<?>) x).get(1) instanceof Number) out.add((List<Object>) x);
        return out;
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> obj(Object o) { return o instanceof Map ? (Map<String, Object>) o : Collections.emptyMap(); }
    static String str(Object o) { return o == null || String.valueOf(o).isEmpty() ? null : String.valueOf(o); }
    static Integer intOf(Object o) { return o instanceof Number ? ((Number) o).intValue() : null; }
    static Double dblOf(Object o) { return o instanceof Number ? ((Number) o).doubleValue() : null; }
}
