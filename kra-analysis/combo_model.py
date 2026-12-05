"""복승·쌍승·삼복승·삼쌍승 조합 확률: Harville vs 할인 Harville — 어느 쪽이 실제 1·2·3착을 더 잘 맞히나

  python3 kra-analysis/combo_model.py /srv/kra-data/race-result.csv [시작일 20230101]

- 우승 확률 p: 단승 확정 배당 (1/배당 을 합 1 로). 가치마 당일 분석과 가까운 대리값.
- Harville:      2착 | 1착 i      = p_j / (1 - p_i)
- 할인 Harville: 2착 | 1착 i      = p_j^a / Σ_{k≠i} p_k^a
                 3착 | 1·2착 i,j  = p_k^b / Σ_{m≠i,j} p_m^b      (a, b < 1 이면 강한 말의 2·3착을 덜 믿음)
  a, b 는 앞 절반 경주에서 실제 1·2·3착 로그우도가 가장 큰 값으로 고르고 뒤 절반에서 평가한다.
- 평가 (뒤 절반, 8두 이상, 1·2·3착이 하나씩 정해진 경주)
    승식별 실제 조합의 로그우도 (클수록 좋음)
    모델 1순위 조합 적중률, 상위 3·5·10 조합 안에 실제 조합이 든 비율
    모델이 말한 1순위 조합 확률 vs 실제 적중률 (확률이 맞게 나오나)
"""
import itertools, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
import kra_features as K

SRC = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/race-result.csv'
FROM = sys.argv[2] if len(sys.argv) > 2 else '20230101'

H = K.prepare_history(SRC)
H = H[H['meetc'].isin([1, 2, 3]) & (H['date'] >= pd.Timestamp(FROM[:4] + '-' + FROM[4:6] + '-' + FROM[6:]))].copy()
H = H[(H['field'] >= 8) & (H['winOdds'] > 0)]
R = []
for rk, g in H.groupby('rk'):
    fin = g[~g['dnf']].sort_values('ord')
    o = fin['ord'].values
    if len(fin) < 3 or list(o[:3]) != [1, 2, 3] or (len(o) > 3 and o[3] == 3): continue
    p = 1 / g['winOdds'].values; p = p / p.sum()
    no = list(g['chulNo'].astype(int))
    a, b, c = (no.index(int(x)) for x in fin['chulNo'].values[:3])
    R.append((g['date'].iloc[0], p, (a, b, c)))
R.sort(key=lambda r: r[0])
half = len(R) // 2
TR, TE = R[:half], R[half:]
print(f'{FROM} 이후 8두 이상 {len(R):,}경주 (앞 {len(TR):,} 로 고르고 뒤 {len(TE):,} 로 평가, 나눈 날 {TE[0][0].date()})\n')


def cond(p, excl, lam):
    w = p ** lam
    w[list(excl)] = 0
    return w / w.sum()


def ll_order(rs, a, b):
    """실제 1→2→3 착 로그우도 합 (1착 항은 a,b 와 무관하므로 2·3착만)"""
    s2 = s3 = 0.0
    for _, p, (i, j, k) in rs:
        s2 += np.log(cond(p, [i], a)[j]); s3 += np.log(cond(p, [i, j], b)[k])
    return s2, s3


grid = np.round(np.arange(0.5, 1.21, 0.05), 2)
best_a = max(grid, key=lambda a: ll_order(TR, a, 1)[0])
best_b = max(grid, key=lambda b: ll_order(TR, 1, b)[1])
print(f'고른 값: 2착 a = {best_a}, 3착 b = {best_b}  (1.0 이면 Harville 그대로)\n')


def tri_matrix(p, a, b):
    """모든 (i,j,k) 순서 조합 확률"""
    n = len(p); T = np.zeros((n, n, n))
    for i in range(n):
        c2 = cond(p, [i], a)
        for j in range(n):
            if j == i or c2[j] == 0: continue
            c3 = cond(p, [i, j], b)
            T[i, j, :] = p[i] * c2[j] * c3
    return T


def pools(T):
    n = T.shape[0]
    ex = T.sum(2)                                   # 쌍승 (i→j)
    qn = ex + ex.T                                  # 복승 {i,j}
    out = {'쌍승': {(i, j): ex[i, j] for i in range(n) for j in range(n) if i != j},
           '복승': {(i, j): qn[i, j] for i in range(n) for j in range(i + 1, n)},
           '삼쌍승': {}, '삼복승': {}}
    for i, j, k in itertools.permutations(range(n), 3):
        v = T[i, j, k]
        out['삼쌍승'][(i, j, k)] = v
        key = tuple(sorted((i, j, k)))
        out['삼복승'][key] = out['삼복승'].get(key, 0) + v
    return out


def actual(abc):
    a, b, c = abc
    return {'쌍승': (a, b), '복승': tuple(sorted((a, b))), '삼쌍승': (a, b, c), '삼복승': tuple(sorted((a, b, c)))}


MODELS = {'Harville (지금)': (1.0, 1.0), f'할인 Harville (a={best_a}, b={best_b})': (best_a, best_b)}
PO = ['복승', '쌍승', '삼복승', '삼쌍승']
res = {m: {po: {'ll': 0.0, 'top': np.zeros(4), 'p1': [], 'h1': []} for po in PO} for m in MODELS}
for _, p, abc in TE:
    act = actual(abc)
    for m, (a, b) in MODELS.items():
        P = pools(tri_matrix(p, a, b))
        for po in PO:
            d = P[po]; r = res[m][po]
            r['ll'] += np.log(max(d[act[po]], 1e-12))
            order = sorted(d, key=d.get, reverse=True)
            rank = order.index(act[po]) + 1
            r['top'] += [rank <= 1, rank <= 3, rank <= 5, rank <= 10]
            r['p1'].append(d[order[0]]); r['h1'].append(rank == 1)

n = len(TE)
for po in PO:
    print(f'[{po}]')
    print(f'{"":>32} {"로그우도":>9} {"1순위":>6} {"상위3":>6} {"상위5":>6} {"상위10":>6} {"1순위 말한":>9}')
    for m in MODELS:
        r = res[m][po]
        print(f'{m:>32} {r["ll"] / n:>9.3f} ' + ' '.join(f'{x / n:>6.1%}' for x in r['top']) + f' {np.mean(r["p1"]):>9.1%}')
    print()

# 1순위 조합: 말한 확률 구간별 실제 적중
print('1순위 조합 — 모델이 말한 확률 vs 실제 적중 (뒤 절반)')
for po in PO:
    for m in MODELS:
        r = res[m][po]
        df = pd.DataFrame({'p': r['p1'], 'h': r['h1']})
        df['b'] = pd.qcut(df['p'], 4, duplicates='drop')
        s = ' · '.join(f'{x["p"].mean():.0%}→{x["h"].mean():.0%}' for _, x in df.groupby('b', observed=True))
        print(f'  {po:<4} {m:<32} {s}')
print('\n읽는 법: 로그우도는 클수록(0에 가까울수록), 적중률은 높을수록 좋다. "말한→실제"가 비슷해야 확률을 믿을 수 있다.')
