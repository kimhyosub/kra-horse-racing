"""'3착 안 N%' 표시 보정표 만들기: Harville 3착 안 확률 → 실제 3착 안 비율

  python3 kra-analysis/top3_calib.py /srv/kra-data/race-result.csv [시작일 20230101]

- 화면 표시(RaceService.top3)와 같게 출전 두수와 상관없이 늘 '3착 안'으로 계산한다.
- 단승 확정 배당에서 만든 우승 확률을 쓴다 (당일 분석과 가까운 대리값).
- 5% 단위 구간마다 (말한 확률 평균, 실제 비율)을 구하고 단조 증가로 맞춘 뒤(PAV),
  Java 에 그대로 붙일 수 있는 매듭(knot) 배열을 찍는다. 앞 절반으로 만들고 뒤 절반으로 확인한다.
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
import kra_features as K

SRC = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/race-result.csv'
FROM = sys.argv[2] if len(sys.argv) > 2 else '20230101'

H = K.prepare_history(SRC)
H = H[H['meetc'].isin([1, 2, 3]) & (H['date'] >= pd.Timestamp(FROM[:4] + '-' + FROM[4:6] + '-' + FROM[6:]))].copy()
rk = H.groupby('rk')
H = H[(rk['win'].transform('sum') == 1) & (H['field'] >= 5) & (H['winOdds'] > 0)].copy()
H['imp'] = 1 / H['winOdds']
H['p'] = H['imp'] / H.groupby('rk')['imp'].transform('sum')
H = H.sort_values(['rk', 'chulNo']).reset_index(drop=True)


def harville3(p):
    p = np.asarray(p, float); n = len(p); t = np.zeros(n)
    for a in range(n):
        t[a] += p[a]
        if p[a] >= 1: continue
        for b in range(n):
            if b == a: continue
            pb = p[a] * p[b] / (1 - p[a]); t[b] += pb
            rest = 1 - p[a] - p[b]
            if rest <= 1e-12: continue
            for c in range(n):
                if c != a and c != b: t[c] += pb * p[c] / rest
    return np.minimum(1, t)


hv = np.zeros(len(H))
for _, idx in H.groupby('rk').indices.items():
    hv[idx] = harville3(H['p'].values[idx])
H['hp'] = hv
H['y'] = H['top3'].astype(float)


def knots(df):
    df = df.copy()
    df['b'] = np.minimum((df['hp'] * 20).astype(int), 19)
    g = df.groupby('b').agg(x=('hp', 'mean'), y=('y', 'mean'), n=('y', 'size')).reset_index()
    g = g[g['n'] >= 30]
    # PAV: 가중 단조 회귀
    xs, ys, ws = list(g['x']), list(g['y']), list(g['n'].astype(float))
    blocks = [[x, y, w] for x, y, w in zip(xs, ys, ws)]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][1] > blocks[i + 1][1]:
            a, b = blocks[i], blocks[i + 1]; w = a[2] + b[2]
            blocks[i] = [(a[0] * a[2] + b[0] * b[2]) / w, (a[1] * a[2] + b[1] * b[2]) / w, w]
            del blocks[i + 1]; i = max(i - 1, 0)
        else:
            i += 1
    return g, np.array([b[0] for b in blocks]), np.array([b[1] for b in blocks])


def apply(x, kx, ky):
    kx = np.concatenate([[0], kx, [1]]); ky = np.concatenate([[0], ky, [1]])
    return np.interp(x, kx, ky)


dates = H['date'].sort_values()
cut = dates.iloc[len(dates) // 2]
A, B = H[H['date'] < cut], H[H['date'] >= cut]
g, kx, ky = knots(A)
print(f'{FROM} 이후 {H["rk"].nunique():,}경주, 출주 {len(H):,}건 · 보정표는 {cut.date()} 전 절반으로 만듦\n')
print(f'{"구간":>8} {"출주":>7} {"말한 확률":>9} {"실제":>7}')
for _, r in g.iterrows():
    print(f'{int(r["b"]) * 5:>3}~{int(r["b"]) * 5 + 5:<3}% {int(r["n"]):>7,} {r["x"]:>9.1%} {r["y"]:>7.1%}')


def score(df, f):
    q = np.clip(f(df['hp'].values), 1e-6, 1 - 1e-6)
    return np.mean((q - df['y']) ** 2), -np.mean(df['y'] * np.log(q) + (1 - df['y']) * np.log(1 - q))


b0 = score(B, lambda x: x); b1 = score(B, lambda x: apply(x, kx, ky))
print(f'\n뒤 절반 확인 — Brier {b0[0]:.4f} → {b1[0]:.4f}, 로그손실 {b0[1]:.4f} → {b1[1]:.4f}')
B = B.copy(); B['q'] = apply(B['hp'].values, kx, ky)
B['b'] = pd.cut(B['hp'], [0, .2, .4, .6, .7, .8, .9, 1.0001])
print(f'{"구간":>12} {"출주":>7} {"말한":>6} {"보정":>6} {"실제":>6}')
for b, x in B.groupby('b', observed=True):
    print(f'{str(b):>12} {len(x):>7,} {x["hp"].mean():>6.1%} {x["q"].mean():>6.1%} {x["y"].mean():>6.1%}')

# 전체로 다시 만들어 Java 용 매듭 출력
_, kx, ky = knots(H)
print('\nJava (RaceService.T3_X / T3_Y):')
print('static final double[] T3_X = {' + ', '.join(f'{v:.3f}' for v in kx) + '};')
print('static final double[] T3_Y = {' + ', '.join(f'{v:.3f}' for v in ky) + '};')
