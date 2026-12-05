"""3착 안 확률: 단승 → Harville(→ 보정) vs 연승 배당 직접 — 어느 쪽이 실제에 더 가까운가

  python3 kra-analysis/place_market.py /srv/kra-data/race-result.csv /srv/kra-data/place-odds.csv

- 8두 이상 경주만 (연승 = 3착 안). 7두 이하는 연승이 2착 안이라 따로 짧게 본다.
- 연승 배당 → 확률: 1/배당 을 경주 안 합 3 으로 (A), 1/(배당-1) 비율로 (B, 남는 몫 기준)
- 비교 지표: 로그손실·Brier (작을수록 좋음), 확률 구간별 '말한 확률 vs 실제'
- 보정표(Top3Calib)는 앞 절반으로 만들었으므로 공정하게 뒤 절반 경주에서 비교한다.
- 마지막: 가치마 보정 확률 × 연승 배당 이 높은 말만 샀다면 (확정 배당 기준 상한선)
"""
import io, contextlib, os, runpy, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/race-result.csv'
PO = sys.argv[2] if len(sys.argv) > 2 else '/srv/kra-data/place-odds.csv'
sys.argv = ['top3_calib.py', SRC]
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(HERE, 'top3_calib.py'))
H, A, knots, apply, cut = g['H'], g['A'], g['knots'], g['apply'], g['cut']
_, kx, ky = knots(A)

P = pd.read_csv(PO, dtype={'rcDate': str})
P['rk'] = P['meet'].astype(str) + '-' + P['rcDate'] + '-' + P['rcNo'].astype(str)
P = P[P['plcOdds'] > 0][['rk', 'chulNo', 'plcOdds']].rename(columns={'plcOdds': 'po'})
H = H.drop(columns=[c for c in ('po',) if c in H.columns]).merge(P, on=['rk', 'chulNo'], how='left')
cover = H.groupby('rk')['po'].apply(lambda s: s.notna().all())
H = H[H['rk'].isin(cover[cover].index)].copy()
print(f'연승 배당이 모든 말에 있는 경주 {H["rk"].nunique():,}개 ({H["date"].min().date()} ~ {H["date"].max().date()})')

# 확정 배당 확인: 들어온 말의 연승 배당 = 경주성적의 확정 연승 배당?
if 'plcOdds' in H.columns:
    pr = pd.to_numeric(H['plcOdds'], errors='coerce')
    m = (H['y'] == 1) & (pr > 0)
    same = (np.abs(H.loc[m, 'po'] - pr[m]) <= 0.05).mean()
    print(f'들어온 말의 연승 배당이 경주성적 확정 연승 배당과 같은 비율 {same:.1%}  (높으면 이 파일 = 확정 배당)\n')


def renorm(q, k, p=None):
    q = q.astype(float).copy(); fixed = np.zeros(len(q), bool)
    for _ in range(len(q)):
        free = ~fixed
        if q[free].sum() <= 0: break
        q[free] *= (k - q[fixed].sum()) / q[free].sum()
        over = free & (q > .99)
        if not over.any(): break
        q[over] = .99; fixed |= over
    return q if p is None else np.maximum(q, p)


H['k'] = np.where(H['field'] >= 8, 3, 2)
H['y2'] = ((H['ord'] <= H['k']) & ~H['dnf']).astype(float)    # 연승 적중 (7두 이하는 2착 안)
cols = {'qA': [], 'qB': [], 'qC': []}
H = H.sort_values(['rk', 'chulNo']).reset_index(drop=True)
qa = np.zeros(len(H)); qb = np.zeros(len(H)); qc = np.zeros(len(H))
for _, idx in H.groupby('rk').indices.items():
    o = H['po'].values[idx]; k = int(H['k'].values[idx[0]])
    qa[idx] = renorm(1 / o, k)
    qb[idx] = renorm(1 / np.maximum(o - 1, 0.05), k)
    qc[idx] = renorm(apply(H['hp'].values[idx], kx, ky), 3, H['p'].values[idx])
H['qA'], H['qB'], H['qC'] = qa, qb, qc


def loss(q, y):
    q = np.clip(q, 1e-6, 1 - 1e-6)
    return -np.mean(y * np.log(q) + (1 - y) * np.log(1 - q)), np.mean((q - y) ** 2)


T = H[(H['date'] >= cut) & (H['field'] >= 8)].copy()
print(f'1) 8두 이상, 뒤 절반 {T["rk"].nunique():,}경주 — 3착 안 맞히기 (작을수록 좋음)')
for lab, c in (('단승 → Harville (보정 전)', 'hp'), ('단승 → Harville → 보정 (지금 화면)', 'qC'),
               ('연승 배당 A: 1/배당', 'qA'), ('연승 배당 B: 1/(배당-1)', 'qB')):
    l, b = loss(T[c].values, T['y'].values)
    print(f'  {lab:<30} 로그손실 {l:.4f}  Brier {b:.4f}')
print()


def calib(df, c, title):
    print(title)
    print(f'{"구간":>12} {"출주":>7} {"말한":>6} {"실제":>6} {"±2σ":>5}')
    b = pd.cut(df[c], [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001])
    for lab, x in df.groupby(b, observed=True):
        if len(x) < 50: continue
        sd = 2 * np.sqrt((x[c] * (1 - x[c])).sum()) / len(x)
        print(f'{str(lab):>12} {len(x):>7,} {x[c].mean():>6.1%} {x["y"].mean():>6.1%} {sd:>5.1%}')
    print()


calib(T, 'qA', '2) 연승 배당 A 가 말한 3착 안 확률 vs 실제')
calib(T, 'qC', '3) 지금 화면(보정) 확률 vs 실제 — 같은 경주')

# 7두 이하: 연승 = 2착 안
S = H[(H['date'] >= cut) & (H['field'] <= 7)]
if len(S):
    l, b = loss(S['qA'].values, S['y2'].values)
    print(f'4) 7두 이하 {S["rk"].nunique():,}경주 — 연승 배당 A 의 2착 안: 로그손실 {l:.4f}, 말한 평균 {S["qA"].mean():.1%} / 실제 {S["y2"].mean():.1%}\n')

# 두 확률이 다를 때 누가 맞나
T['gap'] = T['qC'] - T['qA']
T['gb'] = pd.cut(T['gap'], [-1, -.10, -.05, -.02, .02, .05, .10, 1], labels=['가치마 10%p↓', '5~10%p↓', '2~5%p↓', '비슷', '2~5%p↑', '5~10%p↑', '가치마 10%p↑'])
print('5) 가치마(보정) - 연승 배당 차이별: 실제는 누구 편인가, 그 말 연승을 샀다면 (확정 배당 기준)')
print(f'{"":>12} {"출주":>7} {"가치마":>6} {"연승":>6} {"실제":>6} {"회수율":>6} {"±2σ":>5}')
T['pay'] = np.where(T['y'] == 1, T['po'], 0.0)
for lab, x in T.groupby('gb', observed=True):
    if len(x) < 50: continue
    print(f'{lab:>12} {len(x):>7,} {x["qC"].mean():>6.1%} {x["qA"].mean():>6.1%} {x["y"].mean():>6.1%} '
          f'{x["pay"].mean():>6.0%} {2 * x["pay"].std() / np.sqrt(len(x)):>5.0%}')
print('\n읽는 법: 로그손실이 더 작은 쪽이 3착 안을 더 잘 맞힌다. 회수율은 ±2σ 를 빼고도 100% 를 넘어야 우연이 아닌 이득.')
