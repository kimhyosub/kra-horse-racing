"""삼복승 박스 지난 경주 검증: 출전 N두 경주에서 인기 상위 k두를 삼복승 박스로 샀다면

  python3 kra-analysis/box_trio.py /srv/kra-data/race-result.csv /srv/kra-data/raw [두수 9] [박스 5 또는 3-7] [1조합 금액 300]

- 박스에 넣는 말: 단승 확정 배당 순위 상위 k두 (인기 1~k위). 확정 배당은 경주 뒤에 정해지므로
  실제로 살 때(마감 전 배당)와 순위가 조금 다를 수 있다 — 대략적인 기준선.
- 적중: 실제 1·2·3착 세 마리가 모두 박스 안. 받는 돈 = 그 조합의 삼복승 확정 배당 × 1조합 금액.
- 삼복승 배당은 all-odds 원본(확정배당 통합정보)이 있는 날만 계산한다.
"""
import itertools, json, math, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
import kra_features as K

SRC = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/race-result.csv'
RAW = sys.argv[2] if len(sys.argv) > 2 else '/srv/kra-data/raw'
N = int(sys.argv[3]) if len(sys.argv) > 3 else 9
_b = sys.argv[4] if len(sys.argv) > 4 else '5'   # '5' = 인기 1~5위, '3-7' = 인기 3~7위
LO, HI = (int(v) for v in _b.split('-')) if '-' in _b else (1, int(_b))
BOX = HI - LO + 1
UNIT = int(sys.argv[5]) if len(sys.argv) > 5 else 300
NAME = {1: '서울', 2: '제주', 3: '부경', 4: '영천'}
COMBOS = math.comb(BOX, 3)

H = K.prepare_history(SRC)
H = H[(H['field'] == N) & (H['winOdds'] > 0)].copy()
_cache = {}


def trio_odds(meet, date):
    key = (meet, date)
    if key not in _cache:
        p = os.path.join(RAW, 'all-odds', f'meet{meet}', date[:4], f'{date}.json')
        d = {}
        if os.path.exists(p):
            try:
                for x in json.load(open(p, encoding='utf-8')):
                    if str(x.get('pool', '')).strip() not in ('삼복승', '삼복승식'):
                        continue
                    try:
                        rc = int(float(x['rcNo'])); od = float(x['odds'])
                        t = tuple(sorted(int(float(x.get(c) or 0)) for c in ('chulNo', 'chulNo2', 'chulNo3')))
                    except (KeyError, TypeError, ValueError):
                        continue
                    if od > 0 and min(t) > 0:
                        d[(rc, t)] = od
            except ValueError:
                pass
        _cache[key] = d
    return _cache[key]


rows = []
for rk, g in H.groupby('rk'):
    fin = g[~g['dnf']].sort_values('ord')
    if len(fin) < 3 or list(fin['ord'].values[:3]) != [1, 2, 3] or (len(fin) > 3 and fin['ord'].values[3] == 3):
        continue
    meet = int(g['meetc'].iloc[0]); date = g['date'].iloc[0].strftime('%Y%m%d'); rc = int(g['rcNo'].iloc[0])
    to = trio_odds(meet, date)
    if not to:
        continue
    trio = tuple(sorted(int(x) for x in fin['chulNo'].values[:3]))
    od = to.get((rc, trio))
    if od is None:
        continue
    top = set(int(x) for x in g.sort_values('winOdds')['chulNo'].values[LO - 1:HI])
    hit = set(trio) <= top
    fav_rank = sorted(g['winOdds'].rank(method='first')[g['chulNo'].isin(trio)].astype(int))
    rows.append({'meet': meet, 'date': g['date'].iloc[0], 'hit': hit, 'odds': od,
                 'ret': od * UNIT if hit else 0.0, 'cost': COMBOS * UNIT, 'worst': max(fav_rank)})
D = pd.DataFrame(rows)
if D.empty:
    print('계산할 경주가 없습니다 (all-odds 원본 확인)'); sys.exit()

cost = D['cost'].sum(); ret = D['ret'].sum()
r = D['ret'] / D['cost']
print(f'출전 {N}두 경주 · 인기 {LO}~{HI}위 {BOX}두 삼복승 박스 ({COMBOS}조합 × {UNIT:,}원 = 경주당 {COMBOS * UNIT:,}원)')
print(f'기간 {D["date"].min().date()} ~ {D["date"].max().date()} · 삼복승 확정 배당이 있는 {len(D):,}경주\n')
print(f'  적중        {D["hit"].sum():,}경주 / {len(D):,}경주 = {D["hit"].mean():.1%}')
print(f'  산 돈       {cost:,.0f}원')
print(f'  받은 돈     {ret:,.0f}원')
print(f'  손익        {ret - cost:+,.0f}원')
print(f'  회수율      {ret / cost:.1%}  (±2σ {2 * r.std() / math.sqrt(len(r)):.0%})')
h = D[D['hit']]
if len(h):
    print(f'  맞았을 때 삼복승 배당  평균 {h["odds"].mean():.1f}배 · 중간값 {h["odds"].median():.1f}배 · 최고 {h["odds"].max():.1f}배')
    print(f'  맞았을 때 받은 돈      평균 {h["ret"].mean():,.0f}원 (경주당 산 돈 {COMBOS * UNIT:,}원)')
    print(f'  본전 넘은 경주         {(h["ret"] > COMBOS * UNIT).sum():,}경주 / 적중 {len(h):,}경주')
print()
print('경마장별')
for m, x in D.groupby('meet'):
    print(f'  {NAME.get(m, m)}  {len(x):>5,}경주  적중 {x["hit"].mean():5.1%}  회수율 {x["ret"].sum() / x["cost"].sum():6.1%}')
print()
print('1~3착 중 가장 인기 없던 말의 인기 순위 (박스 밖이면 못 맞힘)')
for w, x in D.groupby('worst'):
    print(f'  {w}위까지  {len(x):>5,}경주 ({len(x) / len(D):5.1%})  평균 삼복승 배당 {x["odds"].mean():7.1f}배')
print()
print('참고: 인기 순위는 확정 단승 배당 기준이라, 실제 마감 전 배당으로 고른 박스와 조금 다를 수 있습니다.')
