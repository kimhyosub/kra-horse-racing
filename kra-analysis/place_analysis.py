"""연승 분석: 1위가 압도적인 경주에서 2위 말 연승을 사면 이득이었나, 그리고 '3착 안 확률'(Harville)은 맞나

  python3 kra-analysis/place_analysis.py /srv/kra-data/race-result.csv [시작일 20230101]

- 단승 확정 배당에서 사람들이 매긴 우승 확률을 만든다 (경주 안 1/배당 을 합 1 로). 가치마 당일 분석도 배당에서 출발하므로 가까운 대리값.
- 그 우승 확률로 Harville 방식 '연승 적중 확률'을 계산한다
    연승 = 8두 이상이면 3착 안, 7두 이하면 2착 안 (마사회 규칙)
- 1) 보정: Harville 이 말한 확률 vs 실제 연승 적중 비율 (전체, 인기 1위가 압도적인 경주만)
- 2) 전략: 인기 1위 우승 확률 구간별로 '인기 2위(3위) 말 연승'을 모두 1,000원씩 샀다면 — 적중률, 평균 확정 연승 배당, 회수율, ±2σ
- 3) 기대값 필터: Harville 확률 × 확정 연승 배당 이 1.0 / 1.3 / 1.6 이상인 말만 샀다면
     (확정 배당은 경주가 끝나야 알므로 '마감 배당 = 확정 배당'일 때의 상한선. 실제로는 이보다 나쁠 수 있음)
확정 연승 배당은 들어온 말에만 의미가 있다 (plcOdds). 못 들어오면 0.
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
H['plcOdds'] = K.num(H['plcOdds']) if 'plcOdds' in H.columns else np.nan   # 확정 연승 배당
rk = H.groupby('rk')
H = H[(rk['win'].transform('sum') == 1) & (H['field'] >= 5)].copy()
H['k'] = np.where(H['field'] >= 8, 3, 2)              # 연승이 몇 착까지인가
H['placed'] = ((H['ord'] <= H['k']) & ~H['dnf']).astype(float)
H['imp'] = 1 / H['winOdds']
H['p'] = H['imp'] / H.groupby('rk')['imp'].transform('sum')
H['frank'] = H.groupby('rk')['winOdds'].rank(method='first')
H['fav_p'] = H.groupby('rk')['p'].transform('max')
H = H.sort_values(['rk', 'chulNo']).reset_index(drop=True)


def harville(p, k):
    """우승 확률 p → k착 안에 들 확률 (Harville)"""
    p = np.asarray(p, float); n = len(p)
    out = p.copy()
    if k >= 2:
        q = 1 - p
        A = np.outer(p / np.where(q > 1e-9, q, 1e-9), p)   # A[j,i] = p_j * p_i / (1 - p_j)
        np.fill_diagonal(A, 0)
        out = out + A.sum(0)
    if k >= 3:
        B = np.outer(p, p) / np.where(1 - p > 1e-9, 1 - p, 1e-9)[:, None]   # B[j,l] = p_j p_l / (1-p_j)
        np.fill_diagonal(B, 0)
        den = 1 - p[:, None] - p[None, :]
        C = B / np.where(den > 1e-9, den, 1e-9)                              # / (1 - p_j - p_l)
        np.fill_diagonal(C, 0)
        S = C.sum(); r = C.sum(1); c = C.sum(0)
        out = out + p * (S - r - c)                                         # j, l 둘 다 i 가 아닌 경우
    return np.clip(out, 0, 1)


hv = np.zeros(len(H))
for _, idx in H.groupby('rk').indices.items():
    hv[idx] = harville(H['p'].values[idx], int(H['k'].values[idx[0]]))
H['hp'] = hv
H['pay'] = np.where(H['placed'] == 1, H['plcOdds'].fillna(0), 0.0)
ok_pay = H.loc[H['placed'] == 1, 'plcOdds'].notna().mean()

print(f'{FROM} 이후 서울·제주·부경 {H["rk"].nunique():,}경주, 출주 {len(H):,}건 · 들어온 말 중 연승 확정 배당 있는 비율 {ok_pay:.1%}\n')


def calib(df, title):
    print(title)
    print(f'{"Harville 확률":>14} {"출주":>7} {"말한 확률":>9} {"실제 적중":>9} {"실제/말한":>9}')
    df = df.copy()
    df['b'] = pd.cut(df['hp'], [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001])
    for b, x in df.groupby('b', observed=True):
        if len(x) < 50: continue
        print(f'{str(b):>14} {len(x):>7,} {x["hp"].mean():>9.1%} {x["placed"].mean():>9.1%} {x["placed"].mean() / x["hp"].mean():>9.2f}')
    print()


calib(H, '1) 보정 — 모든 말')
calib(H[(H['fav_p'] >= 0.5) & (H['frank'] > 1)], '1-2) 보정 — 인기 1위 우승 확률 50% 이상인 경주의 나머지 말')


def strat(df, title):
    print(title)
    print(f'{"":>16} {"건수":>6} {"적중":>6} {"평균 배당":>8} {"말한 확률":>9} {"회수율":>7} {"±2σ":>6}')
    for lab, x in df:
        n = len(x)
        if n < 50: continue
        r = x['pay']
        roi = r.mean(); sd = r.std() / np.sqrt(n)
        avg = x.loc[x['placed'] == 1, 'plcOdds'].mean()
        print(f'{str(lab):>16} {n:>6,} {x["placed"].mean():>6.1%} {avg:>8.2f} {x["hp"].mean():>9.1%} {roi:>7.0%} {2 * sd:>6.0%}')
    print()


H['favb'] = pd.cut(H['fav_p'], [0, .35, .5, .65, .8, 1.01], labels=['~35%', '35~50%', '50~65%', '65~80%', '80%~'])
strat(H[H['frank'] == 2].groupby('favb', observed=True), '2) 인기 2위 말 연승 — 인기 1위 우승 확률 구간별')
strat(H[H['frank'] == 3].groupby('favb', observed=True), '2-2) 인기 3위 말 연승 — 인기 1위 우승 확률 구간별')
strat(H[H['frank'] == 1].groupby('favb', observed=True), '2-3) 참고: 인기 1위 말 연승')
D = H[(H['fav_p'] >= 0.65) & (H['frank'] == 2)].copy()
D['meet'] = D['meetc'].map(NAME)
strat(D.groupby('meet'), '2-4) 인기 1위 65% 이상 경주의 인기 2위 연승 — 경마장별')
D['ob'] = pd.cut(D['winOdds'], [0, 5, 10, 20, 999], labels=['단승 ~5배', '5~10배', '10~20배', '20배~'])
strat(D.groupby('ob', observed=True), '2-5) 같은 경주, 인기 2위 말 단승 배당별')

H['ev'] = H['hp'] * H['plcOdds'].fillna(0)
rows = []
for th in (1.0, 1.3, 1.6, 2.0):
    rows.append((f'기대값 ≥ {th}', H[(H['ev'] >= th) & (H['frank'] > 1)]))
strat(rows, '3) 기대값 필터 (Harville × 확정 연승 배당, 인기 1위 제외) — 확정 배당을 미리 알았다는 가정의 상한선')
print('읽는 법: 회수율이 ±2σ 를 빼고도 100% 를 넘어야 우연이 아닌 이득. 연승 배당은 함께 들어온 말에 따라 달라져 마감 배당과 확정 배당 차이가 큼.')
