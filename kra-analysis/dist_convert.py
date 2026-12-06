"""다른 거리 기록을 오늘 거리로 환산할 수 있나 — 직전 기록으로 다음 경주 기록을 얼마나 맞히나

  python3 kra-analysis/dist_convert.py /srv/kra-data/race-result.csv [시작일 20230101]

직전 경주(거리 d1, 기록 t1) → 다음 경주(거리 d2)의 기록 t2 를 예측해 본다.
  단순 비례     t1 × d2/d1                       (1m 당 속도가 같다고 가정 — 긴 거리일수록 느려지는 걸 무시)
  기준 기록 비율 t1 × 기준(d2)/기준(d1)           기준 = 그 경마장·거리·등급의 중간 기록 (앞 기간으로 만듦)
  + 주로 보정    t1 의 그날 주로 빠르기(같은 날 같은 거리 기준 대비)를 빼고 환산
평가 (뒤 기간): 다음 경주 안에서 예측 순서와 실제 순서의 순위상관(경주별 평균), 같은 거리 직전 기록과 비교
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
import kra_features as K

SRC = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/race-result.csv'
FROM = sys.argv[2] if len(sys.argv) > 2 else '20230101'
NAME = {1: '서울', 2: '제주', 3: '부경'}

H = K.prepare_history(SRC)
H = H[H['meetc'].isin([1, 2, 3]) & (H['date'] >= pd.Timestamp(FROM[:4] + '-' + FROM[4:6] + '-' + FROM[6:]))].copy()
H = H[(H['rcTime'] > 0) & ~H['dnf']].copy()
H['sec_m'] = H['rcTime'] / H['rcDist']
# 거리 대비 너무 동떨어진 기록(입력 오류) 제거
z = H.groupby(['meetc', 'rcDist'])['sec_m'].transform(lambda s: (s - s.median()) / s.std())
H = H[z.abs() < 4].copy()
H['grade'] = H['rank'].astype(str).str.extract(r'(\d)등급')[0].fillna('기타')

cut = H['date'].sort_values().iloc[len(H) // 2]
A = H[H['date'] < cut]
std = A.groupby(['meetc', 'rcDist'])['rcTime'].median()                       # 경마장·거리 기준 기록
stdg = A.groupby(['meetc', 'rcDist', 'grade'])['rcTime'].median()
cnt = A.groupby(['meetc', 'rcDist']).size()
print(f'{FROM} 이후 {len(H):,}출주 · 기준 기록은 {cut.date()} 전으로 만들고 뒤 기간에서 평가\n')
print('경마장·거리별 기준 기록 (중간값, 초)  ·  1m 당 초')
for m in (1, 2, 3):
    s = std[m]; s = s[cnt[m].reindex(s.index) >= 200]
    print(f'  {NAME[m]}: ' + ' · '.join(f'{d}m {t:.1f}초({t / d * 1000:.1f})' for d, t in s.items()))
print()

# 그날 주로 빠르기: 같은 날·경마장·거리 전체 출주의 기준 대비 비율 중간값 (자기 자신 포함, 같은 날 같은 거리 6두 이상)
H['std'] = [std.get((m, d), np.nan) for m, d in zip(H['meetc'], H['rcDist'])]
H['rel'] = H['rcTime'] / H['std']
day = H.groupby(['meetc', 'date', 'rcDist'])['rel']
H['var'] = day.transform('median').where(day.transform('size') >= 6, 1.0)

# 직전 경주 붙이기
H = H.sort_values(['hrNo', 'date', 'rcNo']).reset_index(drop=True)
g = H.groupby('hrNo')
for c in ('rcTime', 'rcDist', 'meetc', 'std', 'var', 'date'):
    H['p_' + c] = g[c].shift(1)
T = H[(H['date'] >= cut) & (H['p_meetc'] == H['meetc']) & H['p_rcTime'].notna()
      & ((H['date'] - H['p_date']).dt.days <= 120)].copy()
T['pred_naive'] = T['p_rcTime'] * T['rcDist'] / T['p_rcDist']
T['pred_std'] = T['p_rcTime'] * T['std'] / T['p_std']
T['pred_var'] = T['p_rcTime'] / T['p_var'] * T['std'] / T['p_std']
T['same'] = T['rcDist'] == T['p_rcDist']


def race_corr(df, col):
    out = []
    for _, x in df.groupby('rk'):
        x = x[x[col].notna()]
        if len(x) < 5: continue
        out.append(x[col].rank().corr(x['rcTime'].rank()))
    return np.nanmean(out), len(out)


def err(df, col):
    e = (df[col] - df['rcTime']).abs()
    return e.mean()


print('1) 다음 경주 기록 맞히기 — 직전과 거리가 달랐던 말 / 같았던 말')
print(f'{"":>28} {"평균 오차(초)":>12}  {"경주 안 순위상관":>14}')
D, S = T[~T['same']], T[T['same']]
for lab, col in (('단순 비례 (t1×d2/d1)', 'pred_naive'), ('기준 기록 비율', 'pred_std'), ('기준 기록 비율 + 주로 보정', 'pred_var')):
    print(f'  다른 거리 · {lab:<22} {err(D, col):>10.2f}  ')
print(f'  같은 거리 · 직전 기록 그대로     {err(S, "p_rcTime"):>10.2f}')
print(f'  같은 거리 · 직전 + 주로 보정     {err(S, "pred_var"):>10.2f}\n')

# 순위상관: 한 경주 안 '모든 말'에 직전 기록 환산값이 있어야 의미 → 경주마다 환산값 있는 말끼리
print('2) 한 경주 안에서 환산 기록 순서가 실제 순서와 얼마나 맞나 (경주별 순위상관 평균, 1 이면 완벽, 0 이면 무관)')
for lab, col in (('같은 거리 기록만 (다른 거리 말은 빼고)', None), ('단순 비례로 모두 환산', 'pred_naive'),
                 ('기준 기록 비율로 모두 환산', 'pred_std'), ('기준 비율 + 주로 보정', 'pred_var')):
    if col is None:
        x = T[T['same']].copy(); x['c'] = x['pred_var']; r, n = race_corr(x, 'c')
    else:
        r, n = race_corr(T, col)
    print(f'  {lab:<34} {r:.3f}  ({n:,}경주)')
print()

# 거리 조합별 환산 오차 (자주 나오는 것)
print('3) 거리 바꿈별 오차 (기준 비율 + 주로 보정) — 평균 치우침(예측 - 실제, +면 실제가 더 빠름)과 평균 오차')
D = D.copy(); D['k'] = D['p_rcDist'].astype(int).astype(str) + '→' + D['rcDist'].astype(int).astype(str)
D['bias'] = D['pred_var'] - D['rcTime']
top = D.groupby(['meetc', 'k']).agg(n=('bias', 'size'), bias=('bias', 'mean'), mae=('bias', lambda s: s.abs().mean()))
top = top[top['n'] >= 300].sort_values('n', ascending=False)
for (m, k), r in top.head(15).iterrows():
    print(f'  {NAME[m]} {k:>11} {int(r["n"]):>6,}건  치우침 {r["bias"]:+.2f}초  오차 {r["mae"]:.2f}초')
