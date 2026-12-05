"""3착 안: 가치마 보정 확률과 연승 배당 확률을 섞으면 더 잘 맞나

  python3 kra-analysis/place_blend.py /srv/kra-data/race-result.csv /srv/kra-data/place-odds.csv

- place_market.py 의 qC(지금 화면, 보정) · qA(연승 배당 1/배당) 를 그대로 쓴다. 8두 이상만.
- 섞는 법 1) 단순 평균 w·qC + (1-w)·qA   2) 로짓 섞기 logit q = a·logit qC + b·logit qA + c
  둘 다 경주 안 합 3 으로 다시 맞춘다.
- 가중치는 연승 배당이 있는 기간의 앞 절반에서 고르고 뒤 절반에서 평가한다.
- 마지막: 섞은 확률 × 확정 연승 배당 이 높은 말만 샀다면 (확정 배당 기준 상한선)
"""
import io, contextlib, os, runpy, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(HERE, 'place_market.py'))
H, cut, renorm, loss = g['H'], g['cut'], g['renorm'], g['loss']
H = H[H['field'] >= 8].sort_values(['rk', 'chulNo']).reset_index(drop=True)
IDX = list(H.groupby('rk').indices.values())
lg = lambda q: np.log(np.clip(q, 1e-4, 1 - 1e-4) / (1 - np.clip(q, 1e-4, 1 - 1e-4)))


def norm3(q):
    out = np.zeros(len(q))
    for idx in IDX: out[idx] = renorm(q[idx], 3)
    return out


cut = H['date'].sort_values().iloc[len(H) // 2]   # 연승 배당이 있는 기간의 앞 절반 / 뒤 절반
tr = (H['date'] < cut).values; te = ~tr
y = H['y'].values; qC = H['qC'].values; qA = H['qA'].values

# 1) 단순 평균
best = None
for w in np.arange(0, 1.01, 0.1):
    q = norm3(w * qC + (1 - w) * qA)
    l = loss(q[tr], y[tr])[0]
    if best is None or l < best[1]: best = (w, l)
w = best[0]
qM = norm3(w * qC + (1 - w) * qA)

# 2) 로짓 섞기 (뉴턴법 로지스틱 회귀, 앞 기간)
X = np.column_stack([lg(qC), lg(qA), np.ones(len(H))])
beta = np.zeros(3)
for _ in range(30):
    p = 1 / (1 + np.exp(-X[tr] @ beta))
    gr = X[tr].T @ (y[tr] - p); Hs = (X[tr] * (p * (1 - p))[:, None]).T @ X[tr]
    st = np.linalg.solve(Hs + 1e-6 * np.eye(3), gr); beta += st
    if np.abs(st).max() < 1e-8: break
qL = norm3(1 / (1 + np.exp(-X @ beta)))
H['qM'], H['qL'] = qM, qL

print(f'8두 이상 · 가중치는 {cut.date()} 전 {H.loc[tr, "rk"].nunique():,}경주로 고르고, 뒤 {H.loc[te, "rk"].nunique():,}경주로 평가\n')
print(f'1) 뒤 기간 3착 안 맞히기 (작을수록 좋음)')
for lab, q in (('지금 화면 (보정)', qC), ('연승 배당', qA), (f'단순 평균 (가치마 {w:.0%})', qM),
               (f'로짓 섞기 ({beta[0]:.2f}·가치마 + {beta[1]:.2f}·연승)', qL)):
    l, b = loss(q[te], y[te])
    print(f'  {lab:<34} 로그손실 {l:.4f}  Brier {b:.4f}')

# 경주 단위 부트스트랩: 로짓 섞기가 지금 화면보다 나은가
T = H[te].copy()
T['dl'] = (-(T['y'] * np.log(np.clip(T['qL'], 1e-6, 1)) + (1 - T['y']) * np.log(np.clip(1 - T['qL'], 1e-6, 1)))
           + (T['y'] * np.log(np.clip(T['qC'], 1e-6, 1)) + (1 - T['y']) * np.log(np.clip(1 - T['qC'], 1e-6, 1))))
per = T.groupby('rk')['dl'].sum().values
rng = np.random.default_rng(0)
bs = [rng.choice(per, len(per)).sum() for _ in range(1000)]
print(f'  로짓 섞기 - 지금 화면: 경주당 로그손실 차 {per.mean():+.4f} (95% 구간 {np.percentile(bs, 2.5) / len(per):+.4f} ~ {np.percentile(bs, 97.5) / len(per):+.4f}, 음수면 섞기가 나음)\n')


def calib(c, title):
    print(title)
    print(f'{"구간":>12} {"출주":>7} {"말한":>6} {"실제":>6} {"±2σ":>5}')
    b = pd.cut(T[c], [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001])
    for lab, x in T.groupby(b, observed=True):
        if len(x) < 50: continue
        sd = 2 * np.sqrt((x[c] * (1 - x[c])).sum()) / len(x)
        print(f'{str(lab):>12} {len(x):>7,} {x[c].mean():>6.1%} {x["y"].mean():>6.1%} {sd:>5.1%}')
    print()


calib('qL', '2) 로짓 섞기 확률 vs 실제 (뒤 기간)')

T['pay'] = np.where(T['y'] == 1, T['po'], 0.0)
T['ev'] = T['qL'] * T['po']
print('3) 섞은 확률 × 확정 연승 배당 (기대값) 구간별로 연승을 샀다면 — 뒤 기간, 확정 배당 기준 상한선')
print(f'{"":>14} {"출주":>7} {"적중":>6} {"평균배당":>7} {"회수율":>6} {"±2σ":>5}')
for lo, hi in ((0, .8), (.8, .9), (.9, 1.0), (1.0, 1.1), (1.1, 1.2), (1.2, 99)):
    x = T[(T['ev'] >= lo) & (T['ev'] < hi)]
    if len(x) < 50: continue
    print(f'{f"{lo:.1f}~{hi:.1f}" if hi < 99 else f"{lo:.1f} 이상":>14} {len(x):>7,} {x["y"].mean():>6.1%} '
          f'{x.loc[x["y"] == 1, "po"].mean():>7.2f} {x["pay"].mean():>6.0%} {2 * x["pay"].std() / np.sqrt(len(x)):>5.0%}')
print('\n읽는 법: 회수율이 ±2σ 를 빼고도 100% 를 넘어야 우연이 아닌 이득. 확정 배당은 경주 뒤에야 알므로 실제로는 이보다 나쁘다.')
