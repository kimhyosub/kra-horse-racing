"""하루치 삼복승 박스(상위 5두 = 10조합) 회수율: 세 가지 기준을 같은 경주로 나란히 비교한다.

  python3 kra-analysis/day_box_trio.py 20261226 [웹폴더 /srv/kra-data/web] [원본폴더 /srv/kra-data/raw] [두수 5]
  (서버에서는 ops-req 의 `py kra-analysis/day_box_trio.py 20261226` 로도 돌릴 수 있다)

기준 (박스에 넣는 말 5두)
  전날 예상 : day-*.json 의 preRank 1~5위
  당일 분석 : 사이트 DayModel 과 같은 계산(시장확률 + 요인 가중치)을 확정 단승 배당으로 다시 한 순위
  인기순    : 확정 단승 배당이 낮은 순 (box_trio.py 와 같은 기준)
회수율 = 적중한 삼복승 확정 배당 합 / (조합 수 × 경주 수). 1조합 1단위로 계산하므로 금액이 아니라 배수다.

주의
  - 경주 뒤에 정해지는 확정 단승 배당으로 순위를 매기므로, 출발 전에 살 수 있던 박스와 다를 수 있다.
  - 삼복승 확정 배당은 all-odds 원본이 경주 뒤에 받아져 있어야 한다. 오늘 날짜면 먼저
      automation/linux/kra-daily.sh --from D --to D --odds-only --refresh --skip-export
    로 그날 것만 다시 받는다 (밤 21:40 수집 전에는 경주 전 스냅샷일 수 있다).
  - 1~3착이 정상으로 정해진 경주만 센다 (동착·실격 경주는 건너뜀). 하루 표본은 작아서 결론을 내리는 근거가 못 된다.
"""
import itertools, json, math, os, sys

DATE = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)
WEB = sys.argv[2] if len(sys.argv) > 2 else '/srv/kra-data/web'
RAW = sys.argv[3] if len(sys.argv) > 3 else '/srv/kra-data/raw'
BOX = int(sys.argv[4]) if len(sys.argv) > 4 else 5
COMBOS = math.comb(BOX, 3)
MEET = {'서울': 1, '제주': 2, '부경': 3, '영천': 4}
BASES = ('전날 예상', '당일 분석', '인기순')


def trio_odds(meet):
    path = os.path.join(RAW, 'all-odds', f'meet{meet}', DATE[:4], f'{DATE}.json')
    out = {}
    if not os.path.exists(path):
        return out
    for x in json.load(open(path, encoding='utf-8')):
        if str(x.get('pool', '')).strip() not in ('삼복승', '삼복승식'):
            continue
        try:
            key = tuple(sorted(int(float(x.get(c) or 0)) for c in ('chulNo', 'chulNo2', 'chulNo3')))
            out[(int(float(x['rcNo'])), key)] = float(x['odds'])
        except (TypeError, ValueError, KeyError):
            pass
    return out


def day_scores(horses, feats, binf, w, track, bwd):
    """DayModel.score() 와 같은 계산 → 확률 높은 순 [(확률, 마번)]"""
    ix = {f: i for i, f in enumerate(feats)}
    k = len(feats)
    a = [h for h in horses if (h.get('finalOdds') or 0) > 0]
    n = len(a)
    if n < 2:
        return []
    wet = track in ('포화', '불량')
    raw = []
    for h in a:
        f = list(h['f'])
        b = bwd.get(str(h['no']))
        def put(name, v):
            if name in ix:
                f[ix[name]] = v
        put('bwd', b)
        put('risky_f', 1.0 if b is not None and b >= 5 else 0.0)
        days = h.get('days')
        put('stable_f', 1.0 if b is not None and -4 <= b <= 4 and days is not None and days <= 35 else 0.0)
        e4 = f[ix['early4']] if 'early4' in ix else None
        put('wet_early', -(0.5 if e4 is None else e4) if wet else 0.0)
        raw.append(f)
    z = [[0.0] * k for _ in range(n)]
    for j in range(k):
        ok = [r[j] for r in raw if r[j] is not None and not (isinstance(r[j], float) and math.isnan(r[j]))]
        fill = sum(ok) / len(ok) if ok else 0.0
        v = [r[j] if r[j] is not None and not (isinstance(r[j], float) and math.isnan(r[j])) else fill for r in raw]
        mean = sum(v) / n
        sd = math.sqrt(sum((x - mean) ** 2 for x in v) / n)
        center_only = feats[j] in binf or sd < 1e-9
        for i in range(n):
            z[i][j] = v[i] - mean if center_only else (v[i] - mean) / sd
    inv = sum(1.0 / h['finalOdds'] for h in a)
    u = [w[0] * math.log((1.0 / h['finalOdds']) / inv) + sum(z[i][j] * w[j + 1] for j in range(k)) for i, h in enumerate(a)]
    mx = max(u)
    ex = [math.exp(x - mx) for x in u]
    se = sum(ex)
    return sorted(((ex[i] / se, a[i]['no']) for i in range(n)), reverse=True)


def main():
    path = os.path.join(WEB, f'day-{DATE}.json')
    if not os.path.exists(path):
        sys.exit(f'웹용 파일이 없습니다: {path}')
    d = json.load(open(path, encoding='utf-8'))
    feats, binf = d['feats'], set(d['bin'])
    tot = {b: [0, 0, 0.0] for b in BASES}
    per = []
    rows = []
    skipped = 0
    for m in d['meets']:
        meet = MEET.get(m['name'])
        if not meet:
            continue
        trio = trio_odds(meet)
        mine = {b: [0, 0, 0.0] for b in BASES}
        for r in m['races']:
            fin = sorted([h for h in r['horses'] if h.get('ord') and 0 < h['ord'] < 90], key=lambda h: h['ord'])
            if len(fin) < 3 or [h['ord'] for h in fin[:3]] != [1, 2, 3]:
                continue
            win = tuple(sorted(h['no'] for h in fin[:3]))
            od = trio.get((r['rcNo'], win))
            if od is None:
                skipped += 1
                continue
            final = r.get('final') or {}
            sc = day_scores(r['horses'], feats, binf, m['dayWeights'], final.get('track'), final.get('bwd') or {})
            tops = {
                '전날 예상': [h['no'] for h in sorted([h for h in r['horses'] if h.get('preRank')], key=lambda h: h['preRank'])[:BOX]],
                '당일 분석': [no for _, no in sc[:BOX]],
                '인기순': [h['no'] for h in sorted([h for h in r['horses'] if h.get('finalOdds')], key=lambda h: h['finalOdds'])[:BOX]],
            }
            hits = {b: set(win) <= set(tops[b]) for b in BASES}
            for b in BASES:
                for acc in (mine[b], tot[b]):
                    acc[0] += 1
                    acc[1] += hits[b]
                    acc[2] += od if hits[b] else 0.0
            rows.append((m['name'], r['rcNo'], win, od, hits))
        per.append((m['name'], mine))
    if not rows:
        sys.exit('계산할 경주가 없습니다 (결과·삼복승 확정 배당 확인)')
    print(f'{DATE} 삼복승 {BOX}두 박스({COMBOS}조합) 회수율 — 경주 {tot[BASES[0]][0]}개' + (f', 배당 없어 건너뜀 {skipped}' if skipped else ''))
    print(f'{"":8}' + ''.join(f'{b:>14}' for b in BASES))
    for name, mine in per:
        print(f'{name + " " + str(mine[BASES[0]][0]) + "R":8}' + ''.join(
            f'{mine[b][1]:>5}적중 {100 * mine[b][2] / (COMBOS * mine[b][0]):>4.0f}%' if mine[b][0] else f'{"-":>14}' for b in BASES))
    print(f'{"합계":8}' + ''.join(f'{tot[b][1]:>5}적중 {100 * tot[b][2] / (COMBOS * tot[b][0]):>4.1f}%' for b in BASES))
    print('\n경주별 (맞힌 조합과 확정 배당, O=적중)')
    for name, rc, win, od, hits in rows:
        mark = ' '.join(f'{b}:{"O" if hits[b] else "-"}' for b in BASES)
        print(f'  {name} {rc:>2}R  {"-".join(map(str, win)):>8}  {od:>6.1f}배  {mark}')


if __name__ == '__main__':
    main()
