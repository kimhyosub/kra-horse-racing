"""배당 흐름 분석: 출발 전 배당이 내리거나 오른 말은 그 뒤 어떻게 됐나

  python3 kra-analysis/odds_flow.py [DB파일(확장자 없이), 기본 /srv/kra-data/db/gachima]

- DB 는 임시 폴더에 복사해서 H2 Shell 로 읽는다 (운영 DB 는 건드리지 않는다). H2 jar 는 ~/.m2 에서 찾는다.
- 흐름의 정의는 배당 흐름 화면(OddsFlowService)과 같다: 직접 넣은 배당만, 출발 25분 안, 15·10·5분 칸마다 마지막 것,
  첫 칸 → 마지막 칸 비교. 내림 = 마지막/처음 ≤ 0.75, 오름 = ≥ 1.33.
- 1) 마지막 사진 → 확정 배당: 같은 방향으로 더 가는가
  2) ★ 모의 기록을 흐름별로 (단승, 확정 배당 정산)
  3) 내린 폭(25·40·50%)과 인기마·비인기마별 3착 안·단승 적중과 회수율
  4) 처음 인기 1위였던 말의 배당이 오를 때 (오른 폭별, 1위 자리를 잃은 경우)
  5) 언제 내렸는가: 15→10분에 내린 말 vs 10→5분에 내린 말 (세 칸이 다 있는 경주만)
  6) 배당이 오른 말(33%·50%·2배 이상)의 1착 비율과 예상, 마지막 인기 순위별 (+ 10→5분 30% 급등)
- 기준값은 마지막 배당에서 만든 것: 우승 확률 = 1/배당 비율, 3착 안 = Harville + 보정(Top3Calib 와 같은 표).
- 앞 절반 / 뒤 절반(경주일 기준)을 따로 보여 준다. 두 쪽에서 같은 방향이 아니면 믿지 않는다.
"""
import csv, glob, json, math, os, shutil, subprocess, sys, tempfile
from datetime import datetime
from statistics import median

DB = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/db/gachima'
X = [0.038, 0.074, 0.124, 0.174, 0.224, 0.274, 0.324, 0.374, 0.424, 0.475, 0.525, 0.575, 0.625, 0.674, 0.724, 0.774, 0.825, 0.874, 0.924, 0.967]
Y = [0.040, 0.088, 0.151, 0.214, 0.249, 0.305, 0.339, 0.369, 0.419, 0.458, 0.491, 0.546, 0.557, 0.589, 0.640, 0.673, 0.706, 0.764, 0.834, 0.913]

QUERIES = {
    'snap': "select i.race_id, i.created_at, i.odds_json from day_input i where i.source='manual' order by i.created_at, i.id",
    'race': "select r.id, m.race_date, m.meet, r.rc_no, r.st_time from race r join meet_day m on m.id=r.meet_day_id",
    'entry': "select race_id, chul_no, finish_ord, final_odds from entry",
    'bet': "select race_date, meet, rc_no, chul_no, bet_odds from paper_bet",
}


def export():
    jars = sorted(glob.glob(os.path.expanduser('~/.m2/repository/com/h2database/h2/*/h2-*.jar')))
    if not jars:
        sys.exit('H2 jar 가 없습니다 (~/.m2)')
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(DB + '.mv.db', os.path.join(tmp, 'copy.mv.db'))
        out = {}
        for name, q in QUERIES.items():
            path = os.path.join(tmp, name + '.csv')
            sql = "call csvwrite('%s', '%s', 'charset=UTF-8')" % (path, q.replace("'", "''"))
            subprocess.run(['java', '-cp', jars[-1], 'org.h2.tools.Shell', '-url',
                            'jdbc:h2:%s/copy;CASE_INSENSITIVE_IDENTIFIERS=TRUE' % tmp, '-user', 'sa', '-password', '', '-sql', sql],
                           check=True, stdout=subprocess.DEVNULL, timeout=120)
            with open(path, encoding='utf-8', newline='') as f:
                out[name] = [{k.lower(): v for k, v in row.items()} for row in csv.DictReader(f)]
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def top3(win):
    """우승 확률 → 보정한 3착 안 확률 (Top3Calib.of 와 같다)"""
    n = len(win)
    s = sum(win)
    p = [w / s for w in win]
    if n <= 3:
        return [1.0] * n
    t = [0.0] * n
    for a in range(n):
        t[a] += p[a]
        for b in range(n):
            if b == a or p[a] >= 1:
                continue
            pb = p[a] * p[b] / (1 - p[a])
            t[b] += pb
            rest = 1 - p[a] - p[b]
            if rest <= 1e-12:
                continue
            for c in range(n):
                if c != a and c != b:
                    t[c] += pb * p[c] / rest
    xs, ys = [0.0] + X + [1.0], [0.0] + Y + [1.0]

    def one(v):
        v = min(1.0, max(0.0, v))
        for i in range(1, len(xs)):
            if v <= xs[i]:
                return ys[i - 1] + (ys[i] - ys[i - 1]) * (v - xs[i - 1]) / (xs[i] - xs[i - 1])
        return 1.0

    q = [one(v) for v in t]
    fixed = [False] * n
    for _ in range(n):
        done = sum(q[i] for i in range(n) if fixed[i])
        free = sum(q[i] for i in range(n) if not fixed[i])
        if free <= 0:
            break
        k = (3 - done) / free
        again = False
        for i in range(n):
            if fixed[i]:
                continue
            q[i] *= k
            if q[i] > 0.99:
                q[i], fixed[i], again = 0.99, True, True
        if not again:
            break
    return [max(a, b) for a, b in zip(q, p)]


def parse_time(s):
    return datetime.strptime(s[:19], '%Y-%m-%d %H:%M:%S')


def build(data):
    races = {r['id']: r for r in data['race']}
    entries = {}
    for e in data['entry']:
        entries.setdefault(e['race_id'], {})[int(e['chul_no'])] = e
    picks, lastmin = {}, {}
    for s in data['snap']:   # 오래된 것부터라 칸마다 마지막 것이 남는다
        r = races.get(s['race_id'])
        if not r or ':' not in r['st_time']:
            continue
        hh, mm = r['st_time'].strip()[:5].split(':')
        start = datetime.strptime(r['race_date'], '%Y%m%d').replace(hour=int(hh), minute=int(mm))
        m = (start - parse_time(s['created_at'])).total_seconds() / 60
        odds = {int(k): float(v) for k, v in json.loads(s['odds_json'] or '{}').items() if v and float(v) >= 1}
        if m < 0 or m > 25 or not odds:
            continue
        b = 0 if m > 12 else 1 if m > 7 else 2
        picks.setdefault(s['race_id'], {})[b] = (m, odds)

    horses = []
    for rid, pick in picks.items():
        if len(pick) < 2:
            continue
        r, es = races[rid], entries.get(rid, {})
        ords = {no: int(e['finish_ord']) for no, e in es.items() if e['finish_ord']}
        field = len(es)
        ran = {no for no, o in ords.items() if 1 <= o <= field or o == 99}
        if not ran:
            continue
        keys = sorted(pick)
        byb = {b: pick[b][1] for b in pick}
        first, (lm, last) = pick[keys[0]][1], pick[keys[-1]]
        lastmin[rid] = lm
        common = set(first) & set(last)
        nos = list(last)
        q = dict(zip(nos, top3([1 / last[n] for n in nos])))
        total = sum(1 / last[n] for n in nos)
        rank = lambda odds, n: 1 + sum(1 for o in common if odds[o] < odds[n])
        for no in common & ran:
            final = es[no]['final_odds']
            horses.append(dict(
                rid=rid, date=r['race_date'], key=(r['race_date'], int(r['meet']), int(r['rc_no']), no),
                first=first[no], last=last[no], final=float(final) if final else None,
                erank=rank(first, no), lrank=rank(last, no), ratio=last[no] / first[no],
                o=[byb[b].get(no) if b in byb else None for b in (0, 1, 2)],
                p=1 / last[no] / total, q=q[no], win=ords[no] == 1, top=ords[no] <= 3))
    return horses, lastmin


def move(h):
    return '내림' if h['ratio'] <= 0.75 else '오름' if h['ratio'] >= 1.33 else '그대로'


def halves(hs, cut):
    return (('전체', hs), ('앞 절반', [h for h in hs if h['date'] < cut]), ('뒤 절반', [h for h in hs if h['date'] >= cut]))


def stat(hs):
    """말 수, 3착 안 실제/예상(±2표준편차), 단승 적중 실제/예상, 단승 회수율(확정 배당)"""
    n = len(hs)
    if not n:
        return '말 0'
    hit, exp = sum(h['top'] for h in hs), sum(h['q'] for h in hs)
    sd = math.sqrt(sum(h['q'] * (1 - h['q']) for h in hs))
    w, we = sum(h['win'] for h in hs), sum(h['p'] for h in hs)
    paid = [h for h in hs if h['final']]
    roi = sum(h['final'] for h in paid if h['win']) / len(paid) * 100 if paid else 0
    return '말 %4d | 3착 안 %4.1f%% (예상 %4.1f%% ±%4.1f) | 단승 %3d회 (예상 %5.1f) | 단승 회수율 %3.0f%%' % (
        n, hit / n * 100, exp / n * 100, 2 * sd / n * 100, w, we, roi)


def main():
    data = export()
    hs, lastmin = build(data)
    dates = sorted(h['date'] for h in hs)
    cut = dates[len(dates) // 2]
    print('비교한 경주 %d, 말 %d, 기간 %s~%s (뒤 절반은 %s 부터)' % (len({h['rid'] for h in hs}), len(hs), dates[0], dates[-1], cut))
    ms = sorted(lastmin.values())
    print('마지막 사진 시각: 출발 %.1f분 전(중앙값), 4분의 3은 %.1f분 안' % (median(ms), ms[len(ms) * 3 // 4]))

    print('\n== 1) 마지막 사진 뒤 확정 배당까지 ==')
    for name, part in halves([h for h in hs if h['final']], cut):
        print('[%s]' % name)
        for m in ('내림', '그대로', '오름'):
            g = [h for h in part if move(h) == m]
            if not g:
                continue
            r = [h['final'] / h['last'] for h in g]
            print('  %-4s 말 %4d | 확정/마지막 중앙값 %.2f | 더 내림(≤0.9) %2.0f%% · 비슷 %2.0f%% · 되오름(≥1.1) %2.0f%%' % (
                m, len(g), median(r), 100 * sum(x <= 0.9 for x in r) / len(r),
                100 * sum(0.9 < x < 1.1 for x in r) / len(r), 100 * sum(x >= 1.1 for x in r) / len(r)))

    print('\n== 2) ★ 모의 기록을 흐름별로 ==')
    stars = {(b['race_date'], int(b['meet']), int(b['rc_no']), int(b['chul_no'])) for b in data['bet']}
    st = [h for h in hs if h['key'] in stars]
    print('★ %d건 중 흐름을 비교할 수 있는 것 %d건' % (len(stars), len(st)))
    for name, part in halves(st, cut):
        print('[%s]' % name)
        for m in ('내림', '그대로', '오름'):
            g = [h for h in part if move(h) == m]
            drop = [h['final'] / h['last'] for h in g if h['final']]
            print('  %-4s %s | 확정/마지막 %s' % (m, stat(g), '%.2f' % median(drop) if drop else '-'))

    print('\n== 3) 내린 폭과 인기 ==')
    groups = [('25% 이상 내림', lambda h: h['ratio'] <= 0.75), ('40% 이상 내림', lambda h: h['ratio'] <= 0.6),
              ('50% 이상 내림', lambda h: h['ratio'] <= 0.5), ('33% 이상 오름', lambda h: h['ratio'] >= 1.33),
              ('모든 말', lambda h: True)]
    pops = [('전체 순위', lambda h: True), ('마지막 1~3위', lambda h: h['lrank'] <= 3), ('마지막 4위 밖', lambda h: h['lrank'] >= 4)]
    for pname, pop in pops:
        for name, part in halves([h for h in hs if pop(h)], cut):
            print('[%s · %s]' % (pname, name))
            for gname, f in groups:
                print('  %-10s %s' % (gname, stat([h for h in part if f(h)])))


    print('\n== 4) 처음 인기 1위였던 말의 배당이 오를 때 ==')
    fav = [h for h in hs if h['erank'] == 1]
    groups = [('처음 1위 전체', lambda h: True), ('15% 이상 오름', lambda h: h['ratio'] >= 1.15),
              ('33% 이상 오름', lambda h: h['ratio'] >= 1.33), ('1위 자리를 잃음', lambda h: h['lrank'] >= 2),
              ('1위 자리 지킴', lambda h: h['lrank'] == 1), ('1위 지키며 내림', lambda h: h['lrank'] == 1 and h['ratio'] <= 0.9)]
    for name, part in halves(fav, cut):
        print('[%s]' % name)
        for gname, f in groups:
            print('  %-12s %s' % (gname, stat([h for h in part if f(h)])))

    print('\n== 5) 언제 내렸는가 (15·10·5분 세 칸이 다 있는 경주) ==')
    tri = [h for h in hs if all(x for x in h['o'])]
    print('세 칸이 다 있는 말 %d (경주 %d)' % (len(tri), len({h['rid'] for h in tri})))
    for h in tri:
        h['r1'], h['r2'] = h['o'][1] / h['o'][0], h['o'][2] / h['o'][1]
    groups = [('일찍 내림(15→10 ≤0.85, 10→5 >0.92)', lambda h: h['r1'] <= 0.85 and h['r2'] > 0.92),
              ('늦게 내림(10→5 ≤0.85, 15→10 >0.92)', lambda h: h['r2'] <= 0.85 and h['r1'] > 0.92),
              ('계속 내림(둘 다 ≤0.92)', lambda h: h['r1'] <= 0.92 and h['r2'] <= 0.92),
              ('일찍 올라감(15→10 ≥1.18, 10→5 <1.09)', lambda h: h['r1'] >= 1.18 and h['r2'] < 1.09),
              ('늦게 올라감(10→5 ≥1.18, 15→10 <1.09)', lambda h: h['r2'] >= 1.18 and h['r1'] < 1.09),
              ('모든 말', lambda h: True)]
    for name, part in halves(tri, cut):
        print('[%s]' % name)
        for gname, f in groups:
            print('  %-24s %s' % (gname, stat([h for h in part if f(h)])))
    rise_win(hs, cut)


def wstat(hs):
    """말 수, 1착 실제(회·%) / 예상(회·% ±2표준편차), 단승 회수율(확정 배당)"""
    n = len(hs)
    if not n:
        return '말 0'
    w, e = sum(h['win'] for h in hs), sum(h['p'] for h in hs)
    sd = math.sqrt(sum(h['p'] * (1 - h['p']) for h in hs))
    paid = [h for h in hs if h['final']]
    roi = sum(h['final'] for h in paid if h['win']) / len(paid) * 100 if paid else 0
    return '말 %4d | 1착 %3d회 %4.1f%% (예상 %5.1f회 %4.1f%% ±%4.1f회) | 단승 회수율 %3.0f%%' % (
        n, w, w / n * 100, e, e / n * 100, 2 * sd, roi)


def rise_win(hs, cut):
    print('\n== 6) 배당이 오른 말의 1착 비율 ==')
    pops = [('전체', lambda h: True), ('마지막 1~3위', lambda h: h['lrank'] <= 3),
            ('마지막 4~6위', lambda h: 4 <= h['lrank'] <= 6), ('마지막 7위 이하', lambda h: h['lrank'] >= 7)]
    rises = [('33%↑', lambda h: h['ratio'] >= 1.33), ('50%↑', lambda h: h['ratio'] >= 1.5), ('2배↑', lambda h: h['ratio'] >= 2.0)]
    for pn, pf in pops:
        print('[%s]' % pn)
        for gn, gf in rises:
            a = [h for h in hs if pf(h) and gf(h)]
            for name, part in (('전체', a), ('앞반', [h for h in a if h['date'] < cut]), ('뒤반', [h for h in a if h['date'] >= cut])):
                print('  %-5s %s %s' % (gn if name == '전체' else '', name, wstat(part)))
    print('[마지막 구간(10→5분)에서 30%↑ 급등, 세 칸 있는 경주]')
    tri = [h for h in hs if all(h['o'])]
    for pn, pf in pops:
        print('  %-8s %s' % (pn, wstat([h for h in tri if pf(h) and h['o'][2] / h['o'][1] >= 1.3])))


if __name__ == '__main__':
    main()
