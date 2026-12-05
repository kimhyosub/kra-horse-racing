"""3착 안 보정 검증: 인기 1위 우승 확률 구간(20/30/40/50%…)별로 나눠서도 보정이 맞나

  python3 kra-analysis/top3_by_fav.py /srv/kra-data/race-result.csv

보정표는 앞 절반 경주로 만들고, 뒤 절반 경주에서 구간별로 말한 확률·보정·실제를 비교한다.
"""
import io, contextlib, runpy, sys
import numpy as np, pandas as pd
SRC = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/race-result.csv'
sys.argv = ['top3_calib.py', SRC]
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(__file__.replace('top3_by_fav.py', 'top3_calib.py'))
A, B, knots, apply = g['A'], g['B'].copy(), g['knots'], g['apply']
_, kx, ky = knots(A)


def renorm(q, p):
    q = q.copy(); fixed = np.zeros(len(q), bool)
    for _ in range(len(q)):
        k = (3 - q[fixed].sum()) / q[~fixed].sum(); q[~fixed] *= k
        over = (~fixed) & (q > .99)
        if not over.any(): break
        q[over] = .99; fixed |= over
    return np.maximum(q, p)


B['q'] = 0.0
for _, idx in B.groupby('rk').indices.items():
    B.iloc[idx, B.columns.get_loc('q')] = renorm(apply(B['hp'].values[idx], kx, ky), B['p'].values[idx])
B['fav'] = B.groupby('rk')['p'].transform('max')
B['fb'] = pd.cut(B['fav'], [0, .2, .3, .4, .5, .65, 1.01], labels=['~20%', '20~30%', '30~40%', '40~50%', '50~65%', '65%~'])
B['rank'] = B.groupby('rk')['p'].rank(ascending=False, method='first').clip(upper=4).astype(int)
B['rank'] = B['rank'].map({1: '인기 1위', 2: '인기 2위', 3: '인기 3위', 4: '4위 이하'})

print(f'뒤 절반 {B["rk"].nunique():,}경주로 검증 (보정표는 앞 절반으로 만듦)\n')
print(f'{"1위 확률":>8} {"":>8} {"출주":>6} {"보정 전":>7} {"보정 후":>7} {"실제":>6} {"±2σ":>5}')
for fb, x in B.groupby('fb', observed=True):
    print(f'{fb:>8} {"(경주수":>8} {x["rk"].nunique():>5,})')
    for r in ['인기 1위', '인기 2위', '인기 3위', '4위 이하']:
        y = x[x['rank'] == r]
        if len(y) < 50: continue
        sd = 2 * np.sqrt(y['q'].mul(1 - y['q']).sum()) / len(y)
        print(f'{"":>8} {r:>8} {len(y):>6,} {y["hp"].mean():>7.1%} {y["q"].mean():>7.1%} {y["y"].mean():>6.1%} {sd:>5.1%}')
    print()
for c in ('hp', 'q'):
    q = B[c].clip(1e-6, 1 - 1e-6)
    print(c, '로그손실', round(-(B['y'] * np.log(q) + (1 - B['y']) * np.log(1 - q)).mean(), 4))
