"""누가 실제로 초반 선두에 설까 — 경주 전 정보로 예측하고, 그 예측이 배당보다 나은지 본다

  python3 kra-analysis/lead_analysis.py /srv/kra-data/race-result.csv [학습 시작 20230101] [검증 시작 20250701]

배경: pace_analysis.py 에서 '실제로 초반 맨 앞에 나선 말'은 승률 약 22%, 배당 대비 1.4~1.5배였다.
      경주 전에는 모르는 정보라, 경주 전에 그걸 얼마나 맞힐 수 있느냐가 관건이다.

1) 목표: 이번 경주에서 초반 200m 1위 (S1F 순위 1)
2) 경주 전에 알 수 있는 요인 (모두 이번 경주 전 기록만, 경주 안에서 표준화)
     style   최근 4경주 초반 위치 평균 (0 맨 앞 ~ 1 맨 뒤)     ← pace_analysis 의 기준 (비교 기준선)
     last    직전 경주 초반 위치
     best    최근 4경주 중 가장 앞선 초반 위치
     led4    최근 4경주 중 실제 초반 1위였던 비율
     s1t     최근 4경주 초반 200m 기록 평균 (초, 빠를수록 작음)
     gate    마번(게이트) / 출전 두수   · inner  마번 1~3
     dchg    거리 변화 log(오늘 거리 / 직전 거리)
     runs    log(1 + 이전 출전 수)
     rating, budam
   → 경주 안 조건부 로짓(소프트맥스)으로 '이 말이 선두에 설 확률'을 학습 (검증 기간 앞 데이터만)
3) 검증 기간에서
   - 선두 맞히기: 모델 1순위 vs 기준선(style 이 가장 앞선 말) vs 인기 1위
   - 모델이 꼽은 '선두 후보'의 실제 성적: 승률 · 배당 대비 · 단승 회수율 (±2σ)
   - 모델과 기준선이 다른 말을 꼽은 경주만 따로 (모델이 더 아는 부분)
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
import kra_features as K

SRC = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/race-result.csv'
FROM = pd.Timestamp(sys.argv[2]) if len(sys.argv) > 2 else pd.Timestamp('2023-01-01')
CUT = pd.Timestamp(sys.argv[3]) if len(sys.argv) > 3 else pd.Timestamp('2025-07-01')
NAME = {1: '서울', 2: '제주', 3: '부경'}

H = K.prepare_history(SRC)
H = H[H['meetc'].isin([1, 2, 3])].copy()
H['s1ord'] = np.where(H['meetc'] == 3, H['buS1fOrd'], H['sjS1fOrd'])
H['s1t'] = np.select([H['meetc'] == 1, H['meetc'] == 3, H['meetc'] == 2], [H['seS1fAccTime'], H['buS1fAccTime'], H['jeS1fTime']], np.nan)
H.loc[(H['s1t'] <= 5) | (H['s1t'] >= 30), 's1t'] = np.nan
H['led'] = (H['s1ord'] == 1).astype(float)
H.loc[~(H['s1ord'] > 0), 'led'] = np.nan

H = H.sort_values(['hrNo', 'date', 'rcNo']).reset_index(drop=True)
g = H.groupby('hrNo')
prev = lambda c: g[c].shift(1)
H['style'] = g['early_pos'].transform(lambda s: s.shift(1).rolling(4, min_periods=2).mean())
H['last'] = prev('early_pos')
H['best'] = g['early_pos'].transform(lambda s: s.shift(1).rolling(4, min_periods=1).min())
H['led4'] = g['led'].transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
H['s1t_p'] = g['s1t'].transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
H['dchg'] = np.log(H['rcDist'] / prev('rcDist'))
H['runs'] = np.log1p(g.cumcount())
H['gate'] = H['chulNo'] / H['field']
H['inner'] = (H['chulNo'] <= 3).astype(float)

FEATS = ['style', 'last', 'best', 'led4', 's1t_p', 'gate', 'inner', 'dchg', 'runs', 'rating', 'wgBudam']
H = H[H['date'] >= FROM].copy()
# 경주 조건: 선두가 하나로 정해지고, 우승마 하나, 5두 이상, 유형 아는 말 70% 이상
rk = H.groupby('rk')
H = H[(rk['led'].transform('sum') == 1) & (rk['win'].transform('sum') == 1) & (H['field'] >= 5)
      & (rk['style'].transform(lambda s: s.notna().mean()) >= 0.7)].copy()
H = H.sort_values(['rk', 'chulNo']).reset_index(drop=True)

# 경주 안 표준화 (빈 값 = 경주 평균 → 0)
X = np.zeros((len(H), len(FEATS)))
for j, f in enumerate(FEATS):
    v = pd.to_numeric(H[f], errors='coerce')
    m = v.groupby(H['rk']).transform('mean'); s = v.groupby(H['rk']).transform('std')
    z = ((v - m) / s.where(s > 1e-9)).fillna(0) if f != 'inner' else (v - m).fillna(0)
    X[:, j] = z.clip(-4, 4).values
ridx = H['rk'].astype('category').cat.codes.values
y = H['led'].values


def softmax_by(u, r):
    e = np.exp(u - pd.Series(u).groupby(r).transform('max').values)
    return e / np.bincount(r, e)[r]


def fit(X, y, r, iters=25, lam=1.0):
    w = np.zeros(X.shape[1])
    for _ in range(iters):
        p = softmax_by(X @ w, r)
        grad = X.T @ (y - p) - lam * w
        # 헤시안: Σ_race [X' diag(p) X - (X'p)(X'p)']
        Xp = X * p[:, None]
        S = np.zeros((r.max() + 1, X.shape[1])); np.add.at(S, r, Xp)
        Hs = X.T @ Xp - S.T @ S + lam * np.eye(X.shape[1])
        step = np.linalg.solve(Hs, grad); w += step
        if np.abs(step).max() < 1e-6: break
    return w


tr = (H['date'] < CUT).values; te = ~tr
r_tr = pd.Series(ridx[tr]).astype('category').cat.codes.values
w = fit(X[tr], y[tr], r_tr)
print(f'학습 {H.loc[tr, "rk"].nunique():,}경주 (~{CUT.date()} 전), 검증 {H.loc[te, "rk"].nunique():,}경주\n')
print('선두 확률 가중치 (경주 안 표준화 1단위당, +면 선두에 서기 쉬움)')
for f, x in sorted(zip(FEATS, w), key=lambda t: -abs(t[1])):
    print(f'  {f:>8} {x:+.3f}')
print()

T = H[te].copy()
r_te = pd.Series(ridx[te]).astype('category').cat.codes.values
T['plead'] = softmax_by(X[te] @ w, r_te)
T['imp'] = 1 / T['winOdds']; T['mkt'] = T['imp'] / T.groupby('rk')['imp'].transform('sum')
T['w'] = T['win'].astype(float)
T['m_rank'] = T.groupby('rk')['plead'].rank(ascending=False, method='first')
T['s_rank'] = T.groupby('rk')['style'].rank(ascending=True, method='first')
T['o_rank'] = T.groupby('rk')['winOdds'].rank(ascending=True, method='first')

n_r = T['rk'].nunique()
print('1) 초반 선두 맞히기 (검증 기간)')
for lab, col in (('모델 1순위', 'm_rank'), ('기준선: 최근 초반 위치 가장 앞', 's_rank'), ('인기 1위', 'o_rank')):
    hit = T[(T[col] == 1) & (T['led'] == 1)]['rk'].nunique()
    print(f'  {lab:<22} {hit / n_r:6.1%}')
ll = np.log(T.loc[T['led'] == 1, 'plead'].clip(1e-9)).mean()
print(f'  (모델 로그우도 경주당 {ll:.3f}, 무작위 {np.log(1 / T.groupby("rk")["field"].first()).mean():.3f})\n')


def table(df, by, title):
    print(title)
    print(f'{"":>22} {"출주":>6} {"선두":>6} {"승률":>6} {"3착안":>6} {"배당대비":>8} {"±2σ":>6} {"회수율":>6}')
    for lab, x in df.groupby(by, observed=True):
        n = len(x)
        if n < 80: continue
        a = x['w'].sum(); m = x['mkt'].sum(); sd = np.sqrt((x['mkt'] * (1 - x['mkt'])).sum())
        roi = (x['w'] * x['winOdds']).sum() / n
        print(f'{str(lab):>22} {n:>6,} {x["led"].mean():>6.0%} {a / n:>6.1%} {x["top3"].mean():>6.0%} {a / m:>8.2f} {2 * sd / m:>6.0%} {roi:>6.0%}')
    print()


T['pbin'] = pd.cut(T['plead'], [0, .1, .2, .3, .4, .5, .6, 1.01], labels=['~10%', '10~20%', '20~30%', '30~40%', '40~50%', '50~60%', '60%~'])
table(T, 'pbin', '2) 모델이 준 선두 확률별 실제 성적')
T['who'] = np.where(T['m_rank'] == 1, '모델 선두 후보', '그 외')
table(T, 'who', '3) 모델 1순위 선두 후보')
diff_rk = set(T[(T['m_rank'] == 1) & (T['s_rank'] != 1)]['rk'])
D = T[T['rk'].isin(diff_rk) & (T['m_rank'] == 1)].copy(); D['k'] = '모델만 꼽은 선두 후보'
S = T[T['rk'].isin(diff_rk) & (T['s_rank'] == 1)].copy(); S['k'] = '기준선만 꼽은 말'
table(pd.concat([D, S]), 'k', f'4) 모델과 기준선이 다른 말을 꼽은 경주 ({len(diff_rk):,}경주)')
T1 = T[T['m_rank'] == 1].copy()
T1['meet'] = T1['meetc'].map(NAME)
table(T1, 'meet', '5) 모델 선두 후보, 경마장별')
T1['odds_bin'] = pd.cut(T1['winOdds'], [0, 3, 6, 10, 20, 999], labels=['~3배', '3~6배', '6~10배', '10~20배', '20배~'])
table(T1, 'odds_bin', '6) 모델 선두 후보, 단승 배당별')
