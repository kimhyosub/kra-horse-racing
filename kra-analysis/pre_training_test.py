"""시험: 전날 예상에 '경주 전 조교(훈련) 기록'을 넣으면 더 잘 맞는가

  python3 kra-analysis/pre_training_test.py /srv/kra-data/race-result.csv /srv/kra-data/referee.csv [작업 폴더] [training.csv]

  조교: 경주 전 14일(28일) 안의 조교 횟수·시간·습보 횟수, 마지막 조교 후 경과일 (경주 당일 조교는 뺀다)
 학습 ~2025-06, 검증 2025-07~ (pre_lead_test.py 와 같은 방식).
"""
import os, sys, subprocess, json
import numpy as np, pandas as pd

RACE, REF = sys.argv[1], sys.argv[2]
WORK = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser('~/pre-train')
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(WORK, exist_ok=True)
NAME = {1: '서울', 2: '제주', 3: '부경'}
LAM = 20.0
CUT = 20250701

# ---------- 1) 특징값 ----------
raw = None
parts = []
for m in (1, 2, 3):
    pkl = os.path.join(WORK, f'feat_m{m}.pkl')
    if not os.path.exists(pkl):
        if raw is None:
            raw = pd.read_csv(RACE, encoding='utf-8-sig', dtype=str)
            if 'src_meet' not in raw.columns: raw['src_meet'] = '1'
        sub = os.path.join(WORK, f'race_m{m}.csv')
        raw[raw['src_meet'] == str(m)].to_csv(sub, index=False, encoding='utf-8-sig')
        print(f'[{NAME[m]}] 특징값 만드는 중 ...', flush=True)
        subprocess.run([sys.executable, os.path.join(HERE, 'api_features.py'), sub, REF, pkl[:-4]], check=True,
                       stdout=subprocess.DEVNULL)
    d = pd.read_pickle(pkl)
    d['meet'] = m
    parts.append(d)
r = pd.concat(parts, ignore_index=True)

BASE = ['early4', 'g1f4', 'behind3', 'best_behind', 'form3', 'place_rate', 'dist_place', 'log_days', 'first',
        'jk_rate', 'tr_rate', 'tool_change_f', 'jk_change', 'cls_change', 'dist_change',
        'ref_last_f', 'ref_180', 'budam_change', 'wgBudam', 'age', 'rating']
BIN = {'first', 'tool_change_f', 'jk_change', 'ref_last_f', 'few_won', 'veteran', 'inner'}
r['log_days'] = np.log1p(r['days'].fillna(35))
r['first'] = (r['n_prev'] == 0).astype(float)
r['ref_last_f'] = r['ref_last'].fillna(0)
r['tool_change_f'] = r['tool_change'].fillna(0)
# 직전 경주 마체중 (같은 말의 바로 앞 기록)
r = r.sort_values(['hrNo', 'date', 'rcNo']).reset_index(drop=True)
r['prev_bw'] = pd.to_numeric(r['bw'], errors='coerce').groupby(r['hrNo']).shift(1)
# 경험 요인: 출전 수(로그), 적은 출전(1~3전)에서 이미 이김, 노장(10전 이상)
r['prev_wins'] = r.groupby('hrNo')['win'].cumsum() - r['win'].astype(int)
r['log_starts'] = np.log1p(pd.to_numeric(r['n_prev'], errors='coerce').fillna(0))
r['few_won'] = ((r['n_prev'].between(1, 3)) & (r['prev_wins'] > 0)).astype(float)
r['veteran'] = (r['n_prev'] >= 10).astype(float)
# 초반 속도·게이트 요인 (경주성적 CSV 에서 직접, 이번 경주 전 기록만)
sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
import kra_features as KF
Hh = KF.prepare_history(RACE)
Hh = Hh[Hh['meetc'].isin([1, 2, 3])].copy()
s1ord = np.where(Hh['meetc'] == 3, Hh['buS1fOrd'], Hh['sjS1fOrd'])
Hh['led'] = np.where(s1ord > 0, (s1ord == 1).astype(float), np.nan)
Hh['s1t'] = np.select([Hh['meetc'] == 1, Hh['meetc'] == 3, Hh['meetc'] == 2], [Hh['seS1fAccTime'], Hh['buS1fAccTime'], Hh['jeS1fTime']], np.nan)
Hh.loc[(Hh['s1t'] <= 5) | (Hh['s1t'] >= 30), 's1t'] = np.nan
Hh = Hh.sort_values(['hrNo', 'date', 'rcNo'])
gh = Hh.groupby('hrNo')
Hh['s1t4'] = gh['s1t'].transform(lambda x: x.shift(1).rolling(4, min_periods=1).mean())
Hh['led4'] = gh['led'].transform(lambda x: x.shift(1).rolling(4, min_periods=1).mean())
Hh['gate'] = Hh['chulNo'] / Hh['field']
Hh['inner'] = (Hh['chulNo'] <= 3).astype(float)
key = lambda d, m: d[m].astype(int).astype(str) + '_' + d['rcDate'].astype(str).str[:8] + '_' + pd.to_numeric(d['rcNo']).astype(int).astype(str) + '_' + d['hrNo'].astype(str)
Hh['k'] = key(Hh, 'meetc')
r['k'] = key(r, 'meet')
r = r.merge(Hh[['k', 's1t4', 'led4', 'gate', 'inner']].drop_duplicates('k'), on='k', how='left')
print(f"초반 속도 요인 붙은 비율: {r['gate'].notna().mean():.1%}")
# 조교: training.csv (training_fetch.py). 이번 경주 '전날까지'의 기록만 (경주 당일 조교는 뺀다)
TRAIN = sys.argv[4] if len(sys.argv) > 4 else '/srv/kra-data/training.csv'
T = pd.read_csv(TRAIN, dtype=str)
T = T[T['hrNo'].notna()].copy()
T['day'] = pd.to_datetime(T['trDate'], format='%Y%m%d').map(pd.Timestamp.toordinal)
for c in ('trTerm', 'run1Cnt', 'run2Cnt'):
    T[c] = pd.to_numeric(T[c], errors='coerce').fillna(0)
T['fast'] = T['run2Cnt']
TMIN = int(T['day'].min()) + 28            # 이보다 앞선 경주는 조교 자료가 모자라 '값 없음' 처리
r['rday'] = pd.to_datetime(r['rcDate'].astype(str).str[:8], format='%Y%m%d').map(pd.Timestamp.toordinal)
for c in ('tr_n14', 'tr_min14', 'tr_fast14', 'tr_since', 'tr_n28'):
    r[c] = np.nan
grp = {h: x.sort_values('day') for h, x in T.groupby('hrNo')}
cols = {c: np.full(len(r), np.nan) for c in ('tr_n14', 'tr_min14', 'tr_fast14', 'tr_since', 'tr_n28')}
hr = r['hrNo'].astype(str).to_numpy(); rd = r['rday'].to_numpy()
for h in np.unique(hr):
    idx = np.where(hr == h)[0]
    x = grp.get(h)
    if x is None:
        days = np.array([], dtype=int); term = fast = np.array([])
    else:
        days = x['day'].to_numpy(); term = x['trTerm'].to_numpy(); fast = x['fast'].to_numpy()
    ct = np.concatenate([[0], np.cumsum(term)]); cf = np.concatenate([[0], np.cumsum(fast)])
    for i in idx:
        d = rd[i]
        if d < TMIN: continue
        hi = np.searchsorted(days, d, 'left')            # 당일 전까지
        lo14 = np.searchsorted(days, d - 14, 'left'); lo28 = np.searchsorted(days, d - 28, 'left')
        cols['tr_n14'][i] = np.log1p(hi - lo14)
        cols['tr_min14'][i] = np.log1p((ct[hi] - ct[lo14]) / 60.0)
        cols['tr_fast14'][i] = np.log1p(cf[hi] - cf[lo14])
        cols['tr_n28'][i] = np.log1p(hi - lo28)
        cols['tr_since'][i] = np.log1p(min(d - days[hi - 1], 60)) if hi > 0 else np.log1p(60)
for c, v in cols.items(): r[c] = v
print(f"조교 요인 붙은 비율: {r['tr_n14'].notna().mean():.1%}, 14일 안에 조교 0회인 말: {(r['tr_n14'] == 0).mean():.1%}")
OO = pd.read_csv(RACE, encoding='utf-8-sig', dtype=str, usecols=['src_meet', 'rcDate', 'rcNo', 'hrNo', 'ord'])
OO['k'] = OO['src_meet'].astype(int).astype(str) + '_' + OO['rcDate'].str[:8] + '_' + OO['rcNo'].astype(int).astype(str) + '_' + OO['hrNo']
OO['ord3'] = pd.to_numeric(OO['ord'], errors='coerce').between(1, 3).astype(float)
r = r.merge(OO[['k', 'ord3']].drop_duplicates('k'), on='k', how='left')
r['rid'] = r['meet'].astype(str) + '_' + r['rcDate'].astype(str) + '_' + r['rcNo'].astype(str)
r['dnum'] = pd.to_numeric(r['rcDate'], errors='coerce')
for f in BASE + ['prev_bw', 'log_starts', 'few_won', 'veteran', 's1t4', 'led4', 'gate', 'inner', 'tr_n14', 'tr_min14', 'tr_fast14', 'tr_since', 'tr_n28']:
    r[f] = pd.to_numeric(r[f], errors='coerce').astype(float)
ok = r.groupby('rid')['win'].transform('sum').eq(1) & r.groupby('rid')['win'].transform('size').ge(5)
r = r[ok].sort_values(['rid', 'chulNo']).reset_index(drop=True)
g = pd.factorize(r['rid'])[0]
G = g.max() + 1


def design(feats):
    """경주 안에서 가운데 맞춤·표준화 (빈 값은 경주 평균)"""
    X = np.zeros((len(r), len(feats)))
    for j, f in enumerate(feats):
        v = r[f]
        m = v.groupby(g).transform('mean')
        v = v.fillna(m).fillna(0.0)
        c = v - v.groupby(g).transform('mean')
        if f in BIN:
            X[:, j] = c
        else:
            sd = v.groupby(g).transform('std', ddof=0)
            X[:, j] = np.where(sd > 1e-9, c / sd.replace(0, 1), 0.0)
    return X


y = r['win'].to_numpy(float)
tr_mask = (r['dnum'] < CUT).to_numpy()


EXTRA, NOW = {}, ['']


def fit_eval(feats):
    X = design(feats)
    gi = g

    def parts(w, mask):
        u = X[mask] @ w
        gg = gi[mask]
        mx = np.full(G, -np.inf); np.maximum.at(mx, gg, u)
        e = np.exp(u - mx[gg])
        s = np.zeros(G); np.add.at(s, gg, e)
        p = e / s[gg]
        return u, gg, p, mx, s

    def nll(w):
        u, gg, p, mx, s = parts(w, tr_mask)
        yy = y[tr_mask]
        ll = (yy * (u - mx[gg] - np.log(s[gg]))).sum()
        grad = ((yy - p)[:, None] * X[tr_mask]).sum(0)
        return -ll + LAM * (w ** 2).sum(), -grad + 2 * LAM * w

    # Newton 법 (scipy 없이): L2 벌점 포함
    w = np.zeros(len(feats))
    Xt = X[tr_mask]; gt = gi[tr_mask]
    for _ in range(50):
        u, gg, p, mx, s = parts(w, tr_mask)
        f, grad = nll(w)
        mxx = np.zeros((G, len(feats))); np.add.at(mxx, gt, p[:, None] * Xt)
        # 정확한 헤시안: Σ_경주 (Σ p x xᵀ − m mᵀ)
        Hs = (p[:, None] * Xt).T @ Xt - mxx.T @ mxx + 2 * LAM * np.eye(len(feats))
        step = np.linalg.solve(Hs, grad)
        w = w - step
        if np.abs(step).max() < 1e-8: break
    te = ~tr_mask
    u, gg, p, mx, s = parts(w, te)
    yy = y[te]
    df = pd.DataFrame({'g': gg, 'u': u, 'p': p, 'win': yy, 'meet': r.loc[te, 'meet'].to_numpy()})
    df['rank'] = df.groupby('g')['u'].rank(ascending=False, method='first')
    wins = df[df['win'] == 1]
    out = {}
    for m, x in [('전체', wins)] + [(NAME[k], wins[wins['meet'] == k]) for k in (1, 2, 3)]:
        out[m] = (len(x), np.log(x['p']).mean(), (x['rank'] == 1).mean(), (x['rank'] <= 5).mean())
    t = pd.DataFrame({'g': gg, 'u': u, 'top3': r.loc[te, 'ord3'].to_numpy(), 'd': r.loc[te, 'dnum'].to_numpy(), 'win': yy})
    t['rank'] = t.groupby('g')['u'].rank(ascending=False, method='first')
    first = t[t['rank'] == 1]
    mid = first['d'].median()
    EXTRA[NOW[0]] = (first['top3'].mean(), t[t['rank'] <= 3].groupby('g')['top3'].sum().mean(),
                     (first[first['d'] <= mid]['win'].mean(), first[first['d'] > mid]['win'].mean()))
    return w, out



print(f'경주 {G:,}개 (학습 ~2025-06 {r.loc[tr_mask, "rid"].nunique():,} / 검증 2025-07~ {r.loc[~tr_mask, "rid"].nunique():,})\n')
V2 = BASE + ['log_starts']
ALL = V2 + ['s1t4', 'gate', 'inner', 'led4']
TR = ['tr_n14', 'tr_min14', 'tr_fast14', 'tr_since', 'tr_n28']
VARS = [('v2 (지금)', V2),
        ('v2+횟수·최근', V2 + ['tr_n14', 'tr_since']),
        ('v2+조교 전부', V2 + TR),
        ('v3', ALL),
        ('v3+조교 전부', ALL + TR)]
res = {}
for name, fs in VARS:
    NOW[0] = name
    res[name] = fit_eval(fs)
base = res['v2 (지금)'][1]
n = base['전체'][0]
print(f'{"":>14} | {"로그우도":>9} {"차이·합계":>9} | {"1위 우승":>8} | {"1위3착":>7} | {"상위3 적중두":>10} | {"5두 안 우승마":>10}')
for name, (wv, out) in res.items():
    _, ll, h, f = out['전체']
    e = EXTRA[name]
    print(f'{name:>14} | {ll:>9.4f} {(ll - base["전체"][1]) * n:>+9.1f} | {h:>8.1%} | {e[0]:>7.1%} | {e[1]:>10.3f} | {f:>10.1%}')
K = 'v2+조교 전부'
print('\n경마장별 1위 우승 / 로그우도 (v2 → v2+조교 전부)')
for k in ('서울', '제주', '부경'):
    a, b = base[k], res[K][1][k]
    print(f'  {k}: {a[2]:.1%} → {b[2]:.1%}   {a[1]:.4f} → {b[1]:.4f}  ({a[0]:,}경주)')
print('\n검증 기간을 반으로 (1위 우승, v2 → v2+조교 전부)')
for i, lab in enumerate(('앞 절반', '뒤 절반')):
    print(f'  {lab}: {EXTRA["v2 (지금)"][2][i]:.1%} → {EXTRA[K][2][i]:.1%}')
w = res[K][0]
print('\n가중치:', ', '.join(f'{f} {x:+.3f}' for f, x in zip(V2 + TR, w) if f in TR + ['form3', 'place_rate', 'jk_rate', 'rating']))
