"""전개 분석: 경주에 선행마가 몇 마리냐에 따라 선행·선입·중단·추입마의 승률이 어떻게 달라지나

  python3 kra-analysis/pace_analysis.py /srv/kra-data/race-result.csv [시작일 20230101]

- 말의 '전개 유형'은 그 경주 **전**까지 최근 4경주(최소 2경주)의 초반 위치 평균으로 정한다 (경주 전에 알 수 있는 정보만).
  초반 위치 = (초반 200m 순위 - 1) / (출전 두수 - 1) → 0 이 맨 앞, 1 이 맨 뒤
  선행 ≤ 0.20 < 선입 ≤ 0.45 < 중단 ≤ 0.70 < 추입
- 경주마다 '선행' 유형이 몇 마리인지 세서 0 / 1 / 2 / 3마리 이상으로 나눈다.
  출전마의 70% 이상이 유형을 알 수 있는 경주만 쓴다 (데뷔전이 많은 경주는 뺀다).
- 지표
  승률            실제 우승 / 출주
  두수 대비       실제 우승 / (1/출전두수 합)            1.00 = 평균
  배당 대비       실제 우승 / (배당이 매긴 확률 합)      1.00 = 배당이 정확, 1 보다 크면 배당이 과소평가
  ±2σ             배당 대비가 우연으로 흔들릴 수 있는 폭
  단승 회수율     모두 1,000원씩 샀을 때 돌려받는 비율 (확정 단승 배당 기준)
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
import kra_features as K

SRC = sys.argv[1] if len(sys.argv) > 1 else '/srv/kra-data/race-result.csv'
FROM = sys.argv[2] if len(sys.argv) > 2 else '20230101'
NAME = {1: '서울', 2: '제주', 3: '부경'}
STY = ['선행', '선입', '중단', '추입']

H = K.prepare_history(SRC)
H = H[H['meetc'].isin([1, 2, 3])].copy()
H = H.sort_values(['hrNo', 'date', 'rcNo']).reset_index(drop=True)
# 경주 전까지의 최근 4경주 초반 위치 평균 (이번 경주는 빼고)
g = H.groupby('hrNo')['early_pos']
H['style_v'] = g.transform(lambda s: s.shift(1).rolling(4, min_periods=2).mean())
H['style'] = pd.cut(H['style_v'], [-0.01, 0.20, 0.45, 0.70, 1.01], labels=STY)
H = H[H['date'] >= pd.Timestamp(FROM[:4] + '-' + FROM[4:6] + '-' + FROM[6:])].copy()

# 경주 단위
H['known'] = H['style'].notna()
rk = H.groupby('rk')
H['known_share'] = rk['known'].transform('mean')
H['n_front'] = rk['style'].transform(lambda s: (s == '선행').sum())
H['winners'] = rk['win'].transform('sum')
H = H[(H['known_share'] >= 0.7) & (H['winners'] == 1) & (H['field'] >= 5)].copy()
H['nf'] = pd.cut(H['n_front'], [-1, 0, 1, 2, 99], labels=['선행마 0', '선행마 1', '선행마 2', '선행마 3+'])
# 배당이 매긴 확률 (경주 안에서 1/배당 을 합 1 로)
H['imp'] = 1 / H['winOdds']
H['mkt'] = H['imp'] / H.groupby('rk')['imp'].transform('sum')
H['w'] = H['win'].astype(float)


def table(df, by, title):
    print(title)
    print(f'{"":>14} {"출주":>7} {"우승":>6} {"승률":>6} {"3착안":>6} {"두수대비":>8} {"배당대비":>8} {"±2σ":>6} {"회수율":>6}')
    for lab, x in df.groupby(by, observed=True):
        n = len(x)
        if n < 100:
            continue
        a = x['w'].sum(); e = (1 / x['field']).sum(); m = x['mkt'].sum()
        sd = np.sqrt((x['mkt'] * (1 - x['mkt'])).sum())
        roi = (x['w'] * x['winOdds']).sum() / n
        lab = ' · '.join(map(str, lab)) if isinstance(lab, tuple) else str(lab)
        print(f'{lab:>14} {n:>7,} {a:>6.0f} {a / n:>6.1%} {x["top3"].mean():>6.0%} {a / e:>8.2f} {a / m:>8.2f} {2 * sd / m:>6.0%} {roi:>6.0%}')
    print()


races = H['rk'].nunique()
print(f'{FROM} 이후 서울·제주·부경 경주 {races:,}개, 출주 {len(H):,}건 (유형을 알 수 있는 말이 70% 이상인 경주)\n')
print('경주마다 선행마 수:')
print(H.drop_duplicates('rk')['nf'].value_counts().sort_index().to_string(), '\n')

table(H, 'style', '1) 전개 유형별 — 전체')
for nf in ['선행마 0', '선행마 1', '선행마 2', '선행마 3+']:
    table(H[H['nf'] == nf], 'style', f'2) {nf} 인 경주')
table(H[H['style'] == '선행'], 'nf', '3) 선행마끼리: 같은 경주 선행마가 많을수록')
table(H[H['style'] == '추입'], 'nf', '4) 추입마: 선행마가 많을수록')
for m in (1, 2, 3):
    table(H[(H['meetc'] == m)], ['nf', 'style'], f'5) {NAME[m]}')

# 실제 경주에서 초반 1~2위로 나선 말 (결과론, 참고)
H['led'] = H['early_pos'] <= 0.12
table(H[H['led']], 'nf', '6) 참고: 실제로 초반 맨 앞에 나선 말의 성적 (경주 전에는 모름)')
