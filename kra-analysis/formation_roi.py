"""포메이션 회수율: 삼복 7쌍(500원) + 삼쌍 12쌍(300원) — 과거 경주에 그대로 샀다면

  python kra-analysis/formation_roi.py [race-result.csv] [all-odds.csv] [시작일 20230101]

순위: 그날 단승 확정 배당이 낮은 순서 (1=가장 인기). 가치마 당일 분석의 대리값이다.
 - 삼복 7쌍: 1·2 + {3,4,5}, 1·3 + {4,5}, 2·3 + {4,5}  (5두 중 3두 조합 10개에서 1·4·5, 2·4·5, 3·4·5 뺀 것)
 - 삼쌍 12쌍: 1착·2착이 (1,2) (2,1) (1,3) (3,1) 이고 3착은 나머지 3두 (5두 안)
 - 기준: 같은 5두 박스(삼복 10쌍) 회수율도 같이 낸다 → 지난번 5두 박스(74~78%)와 맞춰 보는 용도
배당은 확정 배당(1 은 원금 그대로): 환급 = 배당 × 건 금액.
1·2·3착이 하나씩 정해지고 출전 5두 이상, 해당 조합 배당이 있는 경주만 쓴다.
"""
import itertools, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
import kra_features as K

RES = sys.argv[1] if len(sys.argv) > 1 else r'C:\kra-data\race-result.csv'
ODD = sys.argv[2] if len(sys.argv) > 2 else r'C:\kra-data\all-odds.csv'
FROM = sys.argv[3] if len(sys.argv) > 3 else '20230101'
TRIO, TRI = 500, 300

H = K.prepare_history(RES)
H = H[H['meetc'].isin([1, 2, 3]) & (H['date'] >= pd.Timestamp(FROM[:4] + '-' + FROM[4:6] + '-' + FROM[6:]))]
H = H[H['winOdds'] > 0]

races = {}
for rk, g in H.groupby('rk'):
    if len(g) < 5: continue
    fin = g[~g['dnf']].sort_values('ord')
    o = fin['ord'].values
    if len(fin) < 3 or list(o[:3]) != [1, 2, 3] or (len(o) > 3 and o[3] == 3): continue   # 동착·결과 불명 제외
    rank = g.sort_values(['winOdds', 'chulNo'])['chulNo'].astype(int).tolist()[:5]
    pw = 1 / g['winOdds'].values; p1 = pw.max() / pw.sum()      # 1위 인기마 우승 확률 (단승 배당 역수를 합 1 로)
    a, b, c = (int(x) for x in fin['chulNo'].values[:3])
    races[rk] = dict(date=g['date'].iloc[0], n=len(g), rank=rank, fin=(a, b, c), p1=p1)
print(f'{FROM} 이후 {len(races):,}경주 (5두 이상, 1·2·3착이 하나씩 정해진 경주)')

# 맞은 경주에서만 배당이 필요하다 → 실제 1·2·3착 조합의 배당
want = {}
for rk, d in races.items():
    a, b, c = d['fin']
    want[(rk, '삼쌍승식', a, b, c)] = None
    want[(rk, '삼복승식') + tuple(sorted((a, b, c)))] = None
parts = []
for ch in pd.read_csv(ODD, encoding='utf-8-sig', dtype=str, chunksize=1_000_000,
                      usecols=['src_meet', 'rcDate', 'rcNo', 'chulNo', 'chulNo2', 'chulNo3', 'odds', 'pool']):
    ch = ch[ch['pool'].isin(['삼복승식', '삼쌍승식'])]
    if len(ch): parts.append(ch)
O = pd.concat(parts)
O['rk'] = O['src_meet'] + '-' + O['rcDate'] + '-' + O['rcNo']
O = O[O['rk'].isin(races)]
for c in ['chulNo', 'chulNo2', 'chulNo3']: O[c] = O[c].astype(int)
O['odds'] = O['odds'].astype(float)
odds = {}
for rk, pool, x, y, z, v in zip(O['rk'], O['pool'], O['chulNo'], O['chulNo2'], O['chulNo3'], O['odds']):
    key = (rk, pool, x, y, z) if pool == '삼쌍승식' else (rk, pool) + tuple(sorted((x, y, z)))
    odds[key] = v

rows = []
for rk, d in races.items():
    a, b, c = d['fin']
    ot = odds.get((rk, '삼쌍승식', a, b, c)); ob = odds.get((rk, '삼복승식') + tuple(sorted((a, b, c))))
    if ot is None or ob is None: continue
    r1, r2, r3, r4, r5 = d['rank']
    top5 = set(d['rank'])
    s = {a, b, c}
    trio7 = s <= top5 and len(s & {r4, r5}) <= 1
    box10 = s <= top5
    tri12 = (a, b) in {(r1, r2), (r2, r1), (r1, r3), (r3, r1)} and c in top5 - {a, b}
    # 1위 확률이 높은 경주용: 삼복 5쌍(1·2+345, 1·3+45), 삼쌍 9쌍(1착 1위, 2착 2·3·4위, 3착 나머지 5두 안)
    trio5 = s in ({r1, r2, r3}, {r1, r2, r4}, {r1, r2, r5}, {r1, r3, r4}, {r1, r3, r5})
    tri9 = a == r1 and b in {r2, r3, r4} and c in top5 - {a, b}
    rows.append(dict(rk=rk, year=d['date'].year, n=d['n'], trio7=trio7, box10=box10, tri12=tri12,
                     trio5=trio5, tri9=tri9, p1=d['p1'], ob=ob, ot=ot))
R = pd.DataFrame(rows)
print(f'배당까지 확인된 경주 {len(R):,}\n')


def show(title, df):
    n = len(df)
    if n == 0: return
    sp = {'삼복 7쌍': (7 * TRIO, (df['trio7'] * df['ob'] * TRIO).sum(), df['trio7'].sum()),
          '삼쌍 12쌍': (12 * TRI, (df['tri12'] * df['ot'] * TRI).sum(), df['tri12'].sum()),
          '5두 박스(삼복 10쌍, 500원)': (10 * TRIO, (df['box10'] * df['ob'] * TRIO).sum(), df['box10'].sum())}
    print(f'[{title}] {n:,}경주')
    for k, (stake, pay, hit) in sp.items():
        print(f'  {k:<22} 적중 {hit / n * 100:5.1f}% ({int(hit):,}회)  회수율 {pay / (stake * n) * 100:6.1f}%')
    st = 7 * TRIO + 12 * TRI
    pay = (df['trio7'] * df['ob'] * TRIO).sum() + (df['tri12'] * df['ot'] * TRI).sum()
    print(f'  {"둘 합침 (경주당 %d원)" % st:<22} 회수율 {pay / (st * n) * 100:6.1f}%')
    # 맞춘 경주 환급 분포 (맞은 건당 환급 배수, 중앙값)
    for k, flag, col, amt in (('삼복', 'trio7', 'ob', TRIO), ('삼쌍', 'tri12', 'ot', TRI)):
        h = df[df[flag]]
        if len(h): print(f'  {k} 맞았을 때 배당 중앙값 {h[col].median():.1f}배, 평균 {h[col].mean():.1f}배, 최대 {h[col].max():.0f}배')
    print()


show('전체', R)

# ---- 1위 확률 40% 기준 나누기 ----
SETS = {'삼복 5쌍': ('trio5', 'ob', TRIO, 5), '삼쌍 9쌍': ('tri9', 'ot', TRI, 9),
        '삼복 7쌍': ('trio7', 'ob', TRIO, 7), '삼쌍 12쌍': ('tri12', 'ot', TRI, 12)}


def pay(df, key):
    f, col, amt, _ = SETS[key]
    return (df[f] * df[col] * amt).sum()


def stake(key):
    return SETS[key][3] * SETS[key][2]


def block(title, df):
    n = len(df)
    if n == 0: return
    print(f'[{title}] {n:,}경주')
    for k, (f, col, amt, cnt) in SETS.items():
        print(f'  {k:<8} 적중 {df[f].mean() * 100:5.1f}%  회수율 {pay(df, k) / (stake(k) * n) * 100:6.1f}%')
    for a, b in (('삼복 5쌍', '삼쌍 9쌍'), ('삼복 7쌍', '삼쌍 12쌍')):
        st = stake(a) + stake(b)
        print(f'  {a}+{b} (경주당 {st:,}원) 회수율 {(pay(df, a) + pay(df, b)) / (st * n) * 100:6.1f}%')
    print()


T = 0.40
hi, lo = R[R['p1'] >= T], R[R['p1'] < T]
print(f'1위 확률 {T:.0%} 이상 {len(hi):,}경주 ({len(hi) / len(R) * 100:.0f}%), 미만 {len(lo):,}경주')
block('1위 확률 40% 이상', hi)
block('1위 확률 40% 미만', lo)
# 규칙: 40% 이상이면 5쌍+9쌍, 미만이면 7쌍+12쌍
st_hi, st_lo = stake('삼복 5쌍') + stake('삼쌍 9쌍'), stake('삼복 7쌍') + stake('삼쌍 12쌍')
pay_r = pay(hi, '삼복 5쌍') + pay(hi, '삼쌍 9쌍') + pay(lo, '삼복 7쌍') + pay(lo, '삼쌍 12쌍')
st_r = st_hi * len(hi) + st_lo * len(lo)
print(f'규칙 합침(40% 이상 5+9쌍, 미만 7+12쌍): 회수율 {pay_r / st_r * 100:.1f}%  (경주당 평균 {st_r / len(R):,.0f}원)')
for y, g in R.groupby('year'):
    h, l = g[g['p1'] >= T], g[g['p1'] < T]
    pr = pay(h, '삼복 5쌍') + pay(h, '삼쌍 9쌍') + pay(l, '삼복 7쌍') + pay(l, '삼쌍 12쌍')
    sr = st_hi * len(h) + st_lo * len(l)
    print(f'  {y}년 {len(g):,}경주 (40% 이상 {len(h):,}) 회수율 {pr / sr * 100:.1f}%')
print()
for th in (0.35, 0.45):
    h, l = R[R['p1'] >= th], R[R['p1'] < th]
    pr = pay(h, '삼복 5쌍') + pay(h, '삼쌍 9쌍') + pay(l, '삼복 7쌍') + pay(l, '삼쌍 12쌍')
    sr = st_hi * len(h) + st_lo * len(l)
    print(f'기준 {th:.0%}로 바꾸면: 이상 {len(h):,}경주, 회수율 {pr / sr * 100:.1f}%')
