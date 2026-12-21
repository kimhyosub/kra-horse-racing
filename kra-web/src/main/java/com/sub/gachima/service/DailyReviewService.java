package com.sub.gachima.service;

import com.sub.gachima.domain.Entry;
import com.sub.gachima.domain.MeetDay;
import com.sub.gachima.domain.PaperBet;
import com.sub.gachima.service.RaceService.EntryView;
import com.sub.gachima.service.RaceService.RaceRef;
import com.sub.gachima.service.RaceService.RaceView;
import com.sub.gachima.telegram.ChannelPublisher;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * 일간 총평: 경주일 밤(공식 구간 기록이 들어온 뒤) 그날 경주를 자동으로 돌아보는 글.
 *  - 하루 분위기에 따른 첫 문장, 세 줄 요약, 그날 조건에 맞는 장면(깜짝 우승·뒤집기·처음부터 끝까지·접전)
 *  - 오늘의 경주 한 편(가치마가 본 순위 vs 결과, 어떻게 달렸나, 확정 배당)
 *  - 기수·조교사, 경마장별 결과 표, 다음에 볼 말, 가치마 성적표, 용어 하나
 * 글 주소는 daily-YYYYMMDD, 분류 daily. 운영자가 관리 화면에서 고친 글은 다시 쓰지 않는다.
 * 영천은 참고 경마장이라 뺀다.
 */
@Service
public class DailyReviewService {
    private static final Logger log = LoggerFactory.getLogger(DailyReviewService.class);
    static final int REFERENCE_MEET = 4;
    static final ZoneId KST = ZoneId.of("Asia/Seoul");
    static final String[] DOW = {"월", "화", "수", "목", "금", "토", "일"};

    private final RaceService races;
    private final PostService posts;
    private final ObjectProvider<ChannelPublisher> channel;
    private final Clock clock;

    public DailyReviewService(RaceService races, PostService posts, ObjectProvider<ChannelPublisher> channel, Optional<Clock> clock) {
        this.races = races; this.posts = posts; this.channel = channel;
        this.clock = clock.orElse(Clock.system(KST));
    }

    /** 매일 밤 23:10: 최근 7일 경주일 총평을 만들거나 새로 고친다 (오늘 것은 채널에도 알림) */
    @Scheduled(cron = "${gachima.daily-review.cron:0 10 23 * * *}", zone = "Asia/Seoul")
    public void nightly() {
        String today = today();
        String from = LocalDate.now(clock.withZone(KST)).minusDays(7).format(DateTimeFormatter.BASIC_ISO_DATE);
        Set<String> dates = new TreeSet<>();
        for (MeetDay md : races.allMeetDays())
            if (md.getRaceDate().compareTo(from) >= 0 && md.getRaceDate().compareTo(today) <= 0) dates.add(md.getRaceDate());
        for (String d : dates) {
            try {
                Optional<Review> r = build(d);
                if (!r.isPresent()) continue;
                Boolean created = save(r.get());
                if (Boolean.TRUE.equals(created) && d.equals(today)) {
                    ChannelPublisher c = channel.getIfAvailable();
                    if (c != null) c.announceDaily(d, r.get().title, r.get().summary, "/guide/" + r.get().slug);
                }
            } catch (Exception e) {
                log.warn("일간 총평 {} 실패: {}", d, e.toString());
            }
        }
    }

    public Boolean save(Review r) {
        LocalDate d = LocalDate.parse(r.date, DateTimeFormatter.BASIC_ISO_DATE);
        Boolean b = posts.upsertAuto(r.slug, r.title, r.summary, r.body, "daily", d.atTime(22, 0));
        if (b != null) log.info("일간 총평 {} {}", r.date, b ? "새로 씀" : "고침");
        return b;
    }

    public static class Review {
        public String date, slug, title, summary, body;
    }

    static class Meet {
        String name;
        int n, hit, bets, betWins;
        double exp, betRet;
        final List<String> rows = new ArrayList<>();
    }

    /** 결과가 다 나온 날만 (오늘이면 모든 경주, 지난 날이면 결과가 있는 경주로) */
    public Optional<Review> build(String date) {
        boolean isToday = date.equals(today());
        List<RaceView> vs = new ArrayList<>();
        for (RaceRef ref : races.racesOn(date)) {
            if (ref.meet == REFERENCE_MEET) continue;
            Optional<RaceView> ov = races.view(date, ref.meet, ref.rcNo);
            if (!ov.isPresent()) continue;
            if (!hasResult(ov.get())) { if (isToday) return Optional.empty(); continue; }
            vs.add(ov.get());
        }
        if (vs.isEmpty()) return Optional.empty();

        Map<String, Meet> meets = new LinkedHashMap<>();
        Meet all = new Meet();
        int favWins = 0, frontWins = 0, frontKnown = 0;
        RaceView bigRace = null; EntryView big = null;
        Map<String, List<String>> jk = new LinkedHashMap<>(), tr = new LinkedHashMap<>();
        List<String> watch = new ArrayList<>(), starNear = new ArrayList<>();
        boolean anyOfficial = false;
        for (RaceView v : vs) {
            Meet m = meets.computeIfAbsent(v.meetName, k -> { Meet x = new Meet(); x.name = k; return x; });
            EntryView w = winner(v);
            String where = where(v);
            // 결과 표 한 줄
            m.rows.add("| " + v.rcNo + " | " + (w == null ? "-" : w.no + "번 " + w.name) + " | " + (w == null || w.jk == null ? "-" : w.jk)
                    + " | " + (w == null || w.finalOdds == null ? "-" : odds(w.finalOdds)) + " | " + div(v, "복승") + " | " + div(v, "삼쌍승") + " |");
            if (w != null) {
                if (popRank(v, w) == 1) favWins++;
                if (w.s1 != null) { frontKnown++; if (w.s1 <= 3) frontWins++; }
                if (w.jk != null && !w.jk.isEmpty()) jk.computeIfAbsent(w.jk, k -> new ArrayList<>()).add(where);
                if (w.tr != null && !w.tr.isEmpty()) tr.computeIfAbsent(w.tr, k -> new ArrayList<>()).add(where);
                if (w.finalOdds != null && (big == null || w.finalOdds > big.finalOdds)) { big = w; bigRace = v; }
            }
            // 다음에 볼 말: 막판이 가장 빨랐는데 자리가 뒤라 3착 밖
            for (EntryView e : v.entries)
                if (e.g1Rank != null && e.g1Rank == 1 && e.ord != null && e.ord > 3 && e.ord <= v.entries.size() && e.s1 != null && e.s1 > v.entries.size() / 2.0)
                    watch.add("- **" + e.name + "** (" + where + " " + e.ord + "착, 초반 " + e.s1 + "위)");
            // 가치마 (짧게)
            EntryView p = pick(v);
            if (p != null) {
                double p1 = v.isScored() ? p.p : p.preP;
                for (Meet x : new Meet[]{m, all}) { x.n++; x.exp += p1; if (p.ord != null && p.ord == 1) x.hit++; }
            }
            for (PaperBet b : v.paperBets) {
                if (!b.isCounted()) continue;
                anyOfficial = true;
                for (Meet x : new Meet[]{m, all}) { x.bets++; if (b.isWin()) { x.betWins++; x.betRet += b.getPayout(); } }
                EntryView h = byNo(v, b.getChulNo());
                if (h != null && h.ord != null && (h.ord == 2 || h.ord == 3))
                    starNear.add(where + "의 " + h.name + eun(h.name) + " " + h.ord + "착까지 올라왔어요");
            }
        }
        int nRaces = vs.size();
        List<Map.Entry<String, List<String>>> topJk = top(jk), topTr = top(tr);

        LocalDate d = LocalDate.parse(date, DateTimeFormatter.BASIC_ISO_DATE);
        String dow = DOW[d.getDayOfWeek().getValue() - 1];
        String label = d.getMonthValue() + "월 " + d.getDayOfMonth() + "일(" + dow + ")";
        String meetNames = String.join("·", meets.keySet());
        boolean bigUpset = big != null && big.finalOdds >= 15;

        Review r = new Review();
        r.date = date;
        r.slug = "daily-" + date;
        List<String> heads = new ArrayList<>();
        if (!topJk.isEmpty() && topJk.get(0).getValue().size() >= 3)
            heads.add(topJk.get(0).getKey() + " 기수 " + topJk.get(0).getValue().size() + "승");
        if (bigUpset) heads.add(where(bigRace) + " 깜짝 우승");
        r.title = label + " 경마 결과 총평 · " + (heads.isEmpty() ? meetNames + " " + nRaces + "경주" : String.join(", ", heads));
        StringBuilder sm = new StringBuilder();
        sm.append("인기 1위 말 ").append(favWins).append("승");
        if (big != null) sm.append(", 최고 배당 ").append(where(bigRace)).append(" 단승 ").append(odds(big.finalOdds)).append("배");
        if (!topJk.isEmpty()) sm.append(", 최다승 기수 ").append(topJk.get(0).getKey()).append(' ').append(topJk.get(0).getValue().size()).append("승");
        sm.append(". ").append(meetNames).append(' ').append(nRaces).append("경주의 장면과 결과, 다시 보고 싶은 말을 정리했어요.");
        r.summary = sm.toString();

        StringBuilder b = new StringBuilder();
        double favRate = 1.0 * favWins / nRaces;
        b.append(dow).append("요일 ").append(meetNames).append(' ').append(nRaces).append("경주를 돌아봤어요. ")
         .append(mood(favRate, frontWins, frontKnown)).append("\n\n");

        b.append("# 오늘을 세 줄로\n\n");
        b.append("- 인기 1위 말은 ").append(nRaces).append("경주 중 **").append(favWins).append("번** 이겼어요. ")
         .append(favRate >= 0.45 ? "평소보다 인기마가 강했어요." : favRate <= 0.22 ? "평소보다 인기마가 자주 밀렸어요." : "평소와 비슷한 흐름이에요.").append('\n');
        if (frontKnown > 0) b.append("- 초반 3위 안에서 달린 말이 **").append(frontWins).append("번** 우승했어요")
                             .append(frontKnown < nRaces ? " (구간 기록이 있는 " + frontKnown + "경주 기준)" : "").append(".\n");
        if (big != null) b.append("- 가장 큰 배당은 ").append(where(bigRace)).append(' ').append(big.name).append("의 **").append(odds(big.finalOdds)).append("배**였어요.\n");
        b.append('\n');

        RaceView featured = featured(vs, big, bigRace);
        List<String> scenes = scenes(vs, featured);
        if (!scenes.isEmpty()) {
            b.append("# 오늘의 장면\n\n");
            for (String sc : scenes) b.append(sc).append("\n\n");
        }

        if (featured != null) featureRace(b, featured);

        b.append("# 오늘의 사람\n\n");
        b.append(people(topJk, "기수")).append("\n\n");
        if (!topTr.isEmpty() && topTr.get(0).getValue().size() >= 2) b.append("조교사는 ").append(names(topTr)).append("이에요.\n\n");

        for (Meet m : meets.values()) {
            b.append("# ").append(m.name).append(" 결과\n\n| R | 1착 | 기수 | 단승 | 복승 | 삼쌍승 |\n|---|---|---|---|---|---|\n");
            for (String row : m.rows) b.append(row).append('\n');
            b.append('\n');
        }
        b.append("배당은 건 돈의 몇 배를 돌려받는지 보여 주는 확정 배당입니다.\n\n");

        if (!watch.isEmpty()) {
            b.append("# 다음에 다시 보고 싶은 말\n\n마지막 200m는 가장 빨랐지만, 뒤에서 출발해 시간이 모자랐던 말들이에요.\n\n");
            for (String l : watch.subList(0, Math.min(5, watch.size()))) b.append(l).append('\n');
            b.append('\n');
        }

        b.append("# 가치마 성적표\n\n");
        double diff = all.hit - all.exp;
        b.append("- **모델 1위 말:** ").append(all.hit).append("승 (예상 ").append(String.format("%.1f", all.exp)).append("승). ")
         .append(diff >= 0.5 ? "예상보다 조금 더 맞았어요." : diff <= -0.5 ? "예상보다 덜 맞았어요." : "예상과 비슷했어요.").append('\n');
        b.append("- **★:** ");
        if (!anyOfficial) b.append("출발 전 입력이 없어 공식 기록이 없어요.");
        else if (all.betWins == 0) b.append(all.bets).append("건 모두 빗나갔어요.");
        else b.append(all.bets).append("건 중 ").append(all.betWins).append("건 적중, 회수율 ").append(pct(all.betRet / all.bets)).append('.');
        if (!starNear.isEmpty()) b.append(" 다만 ").append(starNear.get(0)).append('.');
        b.append("\n\n자세한 숫자는 [검증 리포트](/stats?date=").append(date).append(")에서 볼 수 있어요.\n\n");

        String[] term = TERMS[(int) Math.floorMod(d.toEpochDay(), (long) TERMS.length)];
        b.append("# 오늘의 경마 용어\n\n**").append(term[0]).append(":** ").append(term[1]).append("\n\n");
        b.append("> 한국마사회 공식 기록으로 자동 정리한 글이며, 가치마는 마사회와 관계없는 정보 서비스예요. 지난 기록은 앞으로의 결과를 알려 주지 않아요. 마권 구매는 본인 판단으로, 감당할 수 있는 범위에서만 해 주세요.\n");
        r.body = b.toString();
        return Optional.of(r);
    }

    static final String[][] TERMS = {
            {"선행", "출발하자마자 앞자리를 잡고 달리는 방식이에요."},
            {"추입", "뒤에서 힘을 아꼈다가 마지막에 따라잡는 방식이에요."},
            {"인기 순위", "단승 배당이 낮은 순서예요. 많은 사람이 고른 말일수록 배당이 낮아져요."},
            {"단승", "1착 말 한 마리를 맞히는 승식이에요."},
            {"연승", "고른 말이 3착 안에 들면 맞는 승식이에요. 출전 말이 적으면 2착 안까지만 인정돼요."},
            {"복승", "1착과 2착 두 마리를 순서 없이 맞히는 승식이에요."},
            {"삼복승", "1·2·3착 세 마리를 순서 없이 맞히는 승식이에요."},
            {"다습·포화", "주로에 물기가 많은 상태예요. 모래에 물이 밸수록 기록이 달라질 수 있어요."},
            {"부담중량", "말이 짊어지고 달리는 무게예요. 기수와 장비 무게가 포함돼요."},
    };

    /** 하루 분위기 한 문장 */
    static String mood(double favRate, int frontWins, int frontKnown) {
        double front = frontKnown == 0 ? 0.5 : 1.0 * frontWins / frontKnown;
        if (favRate <= 0.22) return "예상 밖 결과가 유난히 많은 하루였어요.";
        if (favRate >= 0.45) return "인기를 모은 말들이 힘을 낸 하루였어요.";
        if (front >= 0.6) return "앞서 달린 말이 끝까지 버틴 경주가 많았는데, 중간중간 반가운 반전도 있었어요.";
        if (front <= 0.35) return "뒤에서 따라온 말들의 역전이 자주 나온 하루였어요.";
        return "앞서 달린 말과 뒤에서 쫓은 말이 고르게 힘을 낸 하루였어요.";
    }

    /** 오늘의 경주: 배당이 가장 컸던 경주(10배 이상), 아니면 ★ 가 있던 경주, 그것도 없으면 가치마가 가장 자신 있던 경주 */
    static RaceView featured(List<RaceView> vs, EntryView big, RaceView bigRace) {
        if (big != null && big.finalOdds >= 10 && pick(bigRace) != null) return bigRace;
        for (RaceView v : vs) if (!v.paperBets.isEmpty() && pick(v) != null && winner(v) != null) return v;
        RaceView best = null;
        for (RaceView v : vs) if (pick(v) != null && winner(v) != null && (best == null || p1(v) > p1(best))) best = v;
        return best;
    }

    /** 그날 조건에 맞는 장면만. 한 경주는 한 번, 오늘의 경주는 뺀다 */
    static List<String> scenes(List<RaceView> vs, RaceView featured) {
        List<String> out = new ArrayList<>();
        Set<RaceView> used = new HashSet<>();
        if (featured != null) used.add(featured);

        RaceView upsetR = null; EntryView upset = null;
        for (RaceView v : vs) {
            EntryView w = winner(v);
            if (used.contains(v) || w == null || w.finalOdds == null || w.finalOdds < 15) continue;
            if (upset == null || w.finalOdds > upset.finalOdds) { upset = w; upsetR = v; }
        }
        if (upset != null) {
            used.add(upsetR);
            out.add("### 깜짝 우승: " + where(upsetR) + " " + upset.name + "\n\n인기 " + popRank(upsetR, upset) + "위, 단승 " + odds(upset.finalOdds) + "배였던 말이 우승했어요."
                    + (upset.s1 == null ? "" : " " + RaceRecap.path(upset) + kick(upset) + ".") + " " + raceLink(upsetR));
        }

        RaceView turnR = null; EntryView turn = null;
        for (RaceView v : vs) {
            EntryView w = winner(v);
            if (used.contains(v) || w == null || w.s1 == null || w.s1 < 5 || w.s1 <= v.entries.size() / 2.0) continue;
            if (turn == null || w.s1 > turn.s1) { turn = w; turnR = v; }
        }
        if (turn != null) {
            used.add(turnR);
            out.add("### 뒤집기: " + where(turnR) + " " + turn.name + "\n\n초반 " + turn.s1 + "위" + (turn.c4 == null ? "" : ", 4코너 " + turn.c4 + "위")
                    + "에 있던 말이 끝내 우승까지 갔어요." + (turn.g1Rank != null && turn.g1Rank == 1 ? " 마지막 200m가 가장 빨랐어요." : "") + " " + raceLink(turnR));
        }

        RaceView wireR = null; EntryView wire = null;
        for (RaceView v : vs) {
            EntryView w = winner(v);
            if (used.contains(v) || w == null || w.finalOdds == null || w.finalOdds > 2.0 || w.s1 == null || w.s1 != 1 || (w.c4 != null && w.c4 != 1)) continue;
            if (wire == null || w.finalOdds < wire.finalOdds) { wire = w; wireR = v; }
        }
        if (wire != null) {
            used.add(wireR);
            out.add("### 처음부터 끝까지: " + where(wireR) + " " + wire.name + "\n\n단승 " + odds(wire.finalOdds) + "배의 기대를 받았고, 초반 선두를 지켜 그대로 들어왔어요. " + raceLink(wireR));
        }

        RaceView closeR = null; EntryView second = null;
        for (RaceView v : vs) {
            if (used.contains(v) || winner(v) == null) continue;
            for (EntryView e : v.entries)
                if (e.ord != null && e.ord == 2 && e.gap != null && e.gap <= 0.1 && (second == null || e.gap < second.gap)) { second = e; closeR = v; }
        }
        if (second != null) {
            EntryView w = winner(closeR);
            out.add("### 접전: " + where(closeR) + "\n\n" + w.name + ga(w.name) + " " + second.name + eul(second.name) + " "
                    + (second.gap == 0 ? "기록이 같을 만큼 아슬아슬하게" : String.format("%.1f초 차로", second.gap)) + " 앞섰어요. " + raceLink(closeR));
        }
        return out;
    }

    /** 오늘의 경주 한 편 */
    private static void featureRace(StringBuilder b, RaceView v) {
        EntryView w = winner(v), pick = pick(v);
        boolean day = v.isScored();
        List<EntryView> order = day ? v.dayOrder : v.preOrder;
        int pop = popRank(v, w);
        b.append("# 오늘의 경주: ").append(where(v)).append("\n\n");
        b.append(v.dist).append("m, ").append(v.entries.size()).append("두가 달렸고 ").append(pop > 0 ? "인기 " + pop + "위 " : "")
         .append("**").append(w.no).append("번 ").append(w.name).append("**").append(ga(w.name)).append(" 우승했어요.\n\n");

        Set<Integer> stars = new HashSet<>();
        for (PaperBet p : v.paperBets) stars.add(p.getChulNo());
        List<EntryView> rows = new ArrayList<>();
        for (int i = 0; i < order.size(); i++) {
            EntryView e = order.get(i);
            if (i < 3 || e.no == w.no || stars.contains(e.no)) rows.add(e);
        }
        // 출발 전 입력이 없으면 확정 배당으로 뒤에 계산한 것이라 '봤다'고 쓰지 않는다
        boolean after = day && RaceService.SRC_FINAL.equals(v.inputSource);
        b.append(after ? "### 확정 배당으로 다시 계산하면\n\n" : "### 가치마는 이렇게 봤어요\n\n");
        b.append(day ? "| 모델 순위 | 말 | 우승 확률 | " + (after ? "확정" : "분석") + " 배당 | 결과 |\n|---|---|---|---|---|\n" : "| 모델 순위 | 말 | 우승 확률 | 결과 |\n|---|---|---|---|\n");
        for (EntryView e : rows) {
            b.append("| ").append(order.indexOf(e) + 1).append("위 | ").append(e.no).append("번 ").append(e.name).append(stars.contains(e.no) ? " ★" : "")
             .append(" | ").append(String.format("%.1f%%", (day ? e.p : e.preP) * 100));
            if (day) b.append(" | ").append(odds(e.odds)).append("배");
            b.append(" | ").append(e.ord == null ? "-" : RaceRecap.ordText(e)).append(" |\n");
        }
        b.append('\n');
        if (day && !after) b.append("분석 배당은 출발 전 마지막 입력")
                .append(v.inputAt == null ? "" : "(" + v.inputAt.format(DateTimeFormatter.ofPattern("HH:mm")) + ")")
                .append(" 기준이라 확정 배당과 다를 수 있어요.\n\n");

        b.append("### 어떻게 달렸나\n\n");
        List<EntryView> told = new ArrayList<>();
        told.add(w);
        if (pick.no != w.no) told.add(pick);
        for (EntryView e : rows) if (stars.contains(e.no) && !told.contains(e)) told.add(e);
        for (EntryView e : told) {
            String why = soft(RaceRecap.reason(v, e));
            if (why.isEmpty()) continue;
            String who = e.no == w.no ? "우승" : e.no == pick.no ? "가치마 1위" : "★";
            b.append("- **").append(who).append(' ').append(e.name).append(":** ").append(why).append('\n');
        }
        b.append('\n');

        StringBuilder pay = new StringBuilder();
        for (RaceService.Payout p : v.payouts)
            if (p.type.equals("단승") || p.type.equals("복승") || p.type.equals("삼복승") || p.type.equals("삼쌍승"))
                pay.append("| ").append(p.type).append(" | ").append(p.combo).append(" | ").append(p.getOddsText()).append(" |\n");
        if (pay.length() > 0) b.append("### 확정 배당\n\n| 승식 | 조합 | 배당 |\n|---|---|---|\n").append(pay).append('\n');
        b.append(raceLink(v)).append("\n\n");
    }

    static String people(List<Map.Entry<String, List<String>>> l, String role) {
        if (l.isEmpty() || l.get(0).getValue().size() < 2) return "여러 " + role + "가 1승씩 고르게 나눠 가졌어요.";
        List<String> first = l.get(0).getValue();
        String rest = names(l.subList(1, l.size()));
        String s = "**" + l.get(0).getKey() + " " + role + "**" + (inARow(first)
                ? "가 " + String.join("·", first) + "을 내리 이겼어요."
                : "가 " + first.size() + "승(" + String.join("·", first) + ")으로 가장 많이 이겼어요.");
        return rest.isEmpty() ? s : s + " " + rest + "도 힘을 냈어요.";
    }

    /** "부경 3R", "부경 4R", "부경 5R" 처럼 같은 경마장에서 잇따른 3승 이상인가 */
    static boolean inARow(List<String> where) {
        if (where.size() < 3) return false;
        for (int i = 1; i < where.size(); i++) {
            String[] a = where.get(i - 1).split(" "), c = where.get(i).split(" ");
            if (!a[0].equals(c[0]) || Integer.parseInt(c[1].replace("R", "")) != Integer.parseInt(a[1].replace("R", "")) + 1) return false;
        }
        return true;
    }

    /** 경주 화면과 같이 쓰는 문장을 총평 말투(~어요)로 */
    static String soft(String s) { return s.replace("렸습니다", "렸어요").replace("했습니다", "했어요").replace("경주입니다", "경주예요"); }
    static String where(RaceView v) { return v.meetName + " " + v.rcNo + "R"; }
    static String kick(EntryView e) { return RaceRecap.kick(e); }
    static String ga(String w) { return RaceRecap.ga(w); }
    static String eul(String w) { return "이".equals(RaceRecap.ga(w)) ? "을" : "를"; }
    static String eun(String w) { return "이".equals(RaceRecap.ga(w)) ? "은" : "는"; }

    /** 승수 많은 순 (같으면 먼저 나온 순) */
    static List<Map.Entry<String, List<String>>> top(Map<String, List<String>> m) {
        List<Map.Entry<String, List<String>>> l = new ArrayList<>(m.entrySet());
        l.sort((a, b) -> Integer.compare(b.getValue().size(), a.getValue().size()));
        return l;
    }
    /** 2승 이상만: 문세영 3승 (서울 2R·5R·9R), … */
    static String names(List<Map.Entry<String, List<String>>> l) {
        StringBuilder b = new StringBuilder();
        for (Map.Entry<String, List<String>> e : l) {
            if (e.getValue().size() < 2) break;
            if (b.length() > 0) b.append(", ");
            b.append("**").append(e.getKey()).append(' ').append(e.getValue().size()).append("승** (").append(String.join("·", e.getValue())).append(')');
        }
        return b.toString();
    }
    /** 확정 배당이 낮은 순 인기 순위 (배당 없으면 0) */
    static int popRank(RaceView v, EntryView e) {
        if (e.finalOdds == null) return 0;
        int r = 1;
        for (EntryView x : v.entries) if (x.finalOdds != null && x.finalOdds < e.finalOdds) r++;
        return r;
    }
    static String div(RaceView v, String k) { Double x = v.divs.get(k); return x == null ? "-" : x >= 100 ? String.format("%,.0f", x) : odds(x); }

    static EntryView pick(RaceView v) {
        if (v.isScored()) return v.dayOrder.get(0);
        return v.preOrder == null || v.preOrder.isEmpty() ? null : v.preOrder.get(0);
    }
    static double p1(RaceView v) { EntryView p = pick(v); return v.isScored() ? p.p : p.preP; }
    static boolean hasResult(RaceView v) { return v.entries.stream().anyMatch(x -> Entry.isResult(x.ord, v.entries.size()) && x.ord < Entry.ORD_OUT); }
    static EntryView winner(RaceView v) { for (EntryView e : v.entries) if (e.ord != null && e.ord == 1) return e; return null; }
    static EntryView byNo(RaceView v, int no) { for (EntryView e : v.entries) if (e.no == no) return e; return null; }
    static String rankOf(RaceView v, EntryView e) {
        List<EntryView> order = v.isScored() ? v.dayOrder : v.preOrder;
        for (int i = 0; i < order.size(); i++) if (order.get(i).no == e.no) return (i + 1) + "위";
        return "-";
    }
    static String raceLink(RaceView v) { return "[경주 보기](/r/" + v.date + "/" + v.meet + "/" + v.rcNo + (v.isScored() ? "?mode=day" : "") + ")"; }
    static String pct(double x) { return String.format("%.0f%%", x * 100); }
    static String odds(double o) { return String.format("%.1f", o); }
    private String today() { return LocalDate.now(clock.withZone(KST)).format(DateTimeFormatter.BASIC_ISO_DATE); }
}
