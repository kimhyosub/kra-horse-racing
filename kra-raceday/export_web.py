"""가치마 웹용 경주일 데이터 내보내기

전날 저녁(출전표 발표 후) 실행 → 전날 예상(배당 없는 모델)과 당일 계산에 필요한 요인값을 JSON으로 저장.
경주가 끝난 뒤 다시 실행하면 확정 착순·배당도 함께 들어간다. 웹(kra-web)이 이 파일을 불러온다.

  python export_web.py --date 20261115 --meets 1,4 \
      --entries C:/kra-data/entry-sheet.csv --history C:/kra-data/race-result.csv \
      --referee C:/kra-data/referee.csv --out C:/kra-data/web

  여러 날 한 번에(지난 경주일 채우기): --from 20261106 --to 20261115
  --meets 를 빼면 출전표에 있는 경마장을 전부 내보낸다.
  확정 결과가 있으면 최종 배당·마체중·주로를 'final' 로 넣는다 → 웹 성적 화면이 이 값으로 가치마를 다시 계산한다.
"""
import argparse, json, math, os
import numpy as np, pandas as pd
import kra_features as K
import raceday as RD

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = {1: '서울', 2: '제주', 3: '부경', 4: '영천'}
DAY_W = {1: 'model_weights.json', 2: 'model_weights_meet2.json', 3: 'model_weights_meet3.json', 4: 'model_weights.json'}
DAY_ONLY = ('risky_f', 'stable_f', 'wet_early', 'bwd')   # 당일에 정해지는 값: 웹에서 입력으로 다시 계산
# 전날 예상 근거를 묶는 요인 그룹 (웹 DayModel.GROUPS 와 같은 이름)
GROUPS = {
    '전개(선행력)': ['early4', 'behind3', 'best_behind'],
    '속도 기록': ['g1f4'],
    '최근 폼': ['form3', 'place_rate'],
    '거리 적합': ['dist_place', 'dist_change'],
    '컨디션': ['log_days', 'first', 'log_starts'],
    '기수·조교사': ['jk_rate', 'tr_rate', 'jk_change'],
    '조건 변화': ['cls_change', 'tool_change_f', 'budam_change', 'wgBudam', 'age', 'rating'],
    '심판 기록': ['ref_last_f', 'ref_180'],
}


def load_w(name):
    w = json.load(open(os.path.join(HERE, name), encoding='utf-8'))
    return w['w'] if isinstance(w, dict) and 'w' in w else w


def clean(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else round(v, 6)


def text(v):
    """출전표의 빈 칸(NaN)은 JSON에 null로"""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    v = str(v).strip()
    return v or None


def standardize(F, feats, binary):
    X = np.zeros((len(F), len(feats)))
    for j, f in enumerate(feats):
        v = pd.to_numeric(F[f], errors='coerce').astype(float).values
        m = np.nanmean(v) if np.any(~np.isnan(v)) else 0.0
        v = np.where(np.isnan(v), m, v)
        sd = v.std()
        X[:, j] = v - v.mean() if (f in binary or sd < 1e-9) else (v - v.mean()) / sd
    return X


def track_state(s):
    """경주성적의 '양호 (6%)' → 함수율 기준 5단계"""
    s = text(s)
    if not s:
        return None
    m = pd.Series([s]).str.extract(r'\((\d+)%\)')[0].iloc[0]
    if pd.isna(m):
        w = s.split()[0]
        return w if w in ('건조', '양호', '다습', '포화', '불량') else None
    v = int(m)
    return '건조' if v <= 5 else '양호' if v <= 9 else '다습' if v <= 14 else '포화' if v <= 19 else '불량'


def num_or_none(v, nd=None):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(v):
        return None
    return int(round(v)) if nd == 0 else (round(v, nd) if nd else v)


def raw_rate(H, key, value, day, meet):
    """1년 승률(보정 없는 실제 값)과 출전 수"""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None, 0
    h = H[(H['meetc'] == meet) & (H[key] == value) & ((day - H['date']).dt.days <= 365)]
    n = len(h)
    return (round(100 * h['win'].sum() / n, 1) if n else None), n


def facts_for(h, P, H, day, meet):
    """화면에 보여 줄 '근거' 숫자 (사람이 읽는 값)"""
    f = {'starts': 0 if P is None else int(len(P)), 'age': num_or_none(h.get('age'), 0), 'rating': num_or_none(h.get('rating'), 0),
         'budam': num_or_none(h.get('wgBudam'), 1), 'dist': num_or_none(h.get('rcDist'), 0)}
    if P is not None and len(P):
        last = P.iloc[-5:][::-1]   # 최근 것이 앞
        f['recent'] = ['중' if d else str(int(o)) for o, d in zip(last['ord'], last['dnf'])]
        f['wins'] = int(P['win'].sum()); f['top3'] = int(P['top3'].sum())
        f['days'] = int((day - P.iloc[-1]['date']).days)
        f['lastDist'] = num_or_none(P.iloc[-1]['rcDist'], 0)
        same = P[(P['rcDist'] - h['rcDist']).abs() <= 100]
        f['distStarts'] = int(len(same)); f['distTop3'] = int(same['top3'].sum())
        e4 = P['early_pos'].iloc[-4:].mean()
        f['early'] = None if math.isnan(e4) else round(float(e4), 2)            # 0 = 맨 앞, 1 = 맨 뒤
        g = P['g1f_rel'].iloc[-4:].mean()
        f['g1f'] = None if math.isnan(g) else round(float(g), 2)                 # 초, 음수 = 그 경주 중간값보다 빠름
        f['clsChange'] = num_or_none(h.get('cls_change'), 0)
        f['budamChange'] = num_or_none(h.get('budam_change'), 1)
        f['jkChange'] = bool(h.get('jk_change') == 1.0)
        f['toolChange'] = bool(h.get('tool_change_f') == 1.0)
        f['refLast'] = bool(h.get('ref_last_f') == 1.0)
    f['ref180'] = num_or_none(h.get('ref_180'), 0)
    f['jkWin'], f['jkStarts'] = raw_rate(H, 'jkNo', h.get('jkNo'), day, meet)
    f['trWin'], f['trStarts'] = raw_rate(H, 'trNo', h.get('trNo'), day, meet)
    return f


# 초반 선두 확률 (kra-analysis/lead_analysis.py, 학습 2023-01~2025-06, 검증 2025-07~ 선두 적중 40.9%)
# 경주 안 표준화 1단위당 가중치. 배당은 쓰지 않는다. 배당이 이미 반영하는 정보라 ★ 판단에는 쓰지 않고 안내용으로만 보인다.
LEAD_W = {'s1t4': -0.671, 'gate': -0.362, 'last': -0.324, 'led4': 0.242, 'inner': 0.227, 'style': -0.210,
          'runs': -0.168, 'dchg': 0.119, 'best': -0.119, 'rating': 0.052, 'wgBudam': -0.024}


def lead_probs(d, byhorse):
    """경주 d(출전마 행들)의 말마다 초반 200m 선두에 설 확률"""
    n = len(d)
    rows = []
    for _, h in d.iterrows():
        P = byhorse.get(h['hrNo'])
        f = {k: np.nan for k in LEAD_W}
        f['gate'] = float(h['chulNo']) / n
        f['inner'] = 1.0 if float(h['chulNo']) <= 3 else 0.0
        f['rating'] = num_or_none(h.get('rating'), 1)
        f['wgBudam'] = num_or_none(h.get('wgBudam'), 1)
        f['runs'] = 0.0 if P is None else math.log1p(len(P))
        if P is not None and len(P):
            r4 = P.iloc[-4:]
            mc = r4['meetc']
            s1t = np.select([mc == 1, mc.isin([3, 4]), mc == 2], [r4['seS1fAccTime'], r4['buS1fAccTime'], r4['jeS1fTime']], np.nan)
            s1t = np.where((s1t > 5) & (s1t < 30), s1t, np.nan)
            s1o = np.where(mc.isin([3, 4]), r4['buS1fOrd'], r4['sjS1fOrd'])
            led = np.where(s1o > 0, (s1o == 1).astype(float), np.nan)
            ep = r4['early_pos']
            f['s1t4'] = np.nanmean(s1t) if np.isfinite(s1t).any() else np.nan
            f['led4'] = np.nanmean(led) if np.isfinite(led).any() else np.nan
            f['last'] = ep.iloc[-1]
            f['best'] = ep.min()
            f['style'] = ep.mean() if ep.notna().sum() >= 2 else np.nan
            ld = P.iloc[-1]['rcDist']
            if ld and h.get('rcDist'): f['dchg'] = math.log(float(h['rcDist']) / float(ld))
        rows.append(f)
    X = pd.DataFrame(rows).astype(float)
    u = np.zeros(n)
    for k, w in LEAD_W.items():
        v = X[k]
        c = v - v.mean()
        if k != 'inner':
            sd = v.std()
            c = c / sd if sd and sd > 1e-9 else c * 0
        u += w * c.fillna(0).clip(-4, 4).to_numpy()
    e = np.exp(u - u.max())
    return e / e.sum()


def _int(v):
    v = num_or_none(v, 0)
    return v


def _mmdd(d):
    return f'{d.month}/{d.day}'


class DistConv:
    """다른 거리 기록 → 오늘 거리 환산 (kra-analysis/dist_convert.py 로 검증: 평균 오차 1.8초, 같은 거리 직전 기록 1.4초)
    환산 = 기록 ÷ 그날 주로 빠르기 × 기준(오늘 거리) ÷ 기준(그 거리) + 거리 바꿈 보정 + 거리 조합별 치우침
    그 말이 1년 안에 오늘 거리를 뛴 적이 있으면 그 기록(최근 3번 평균)을 35% 섞는다.
      기준        경마장·거리별 기록 중간값 (최근 3년)
      주로 빠르기 같은 날·경마장 모든 출주(20두 이상)의 거리별 기준 대비 비율 중간값, 없으면 1
      거리 바꿈 보정  경마장마다 b·log(오늘 거리/그 거리) — 거리를 늘린 말은 환산보다 실제로 더 느렸다
    다른 경마장 기록도 환산한다 (서울·부경·영천끼리, 제주는 제주끼리):
      그 경마장 안에서 오늘 거리로 환산한 뒤 × 경마장 사이 비율.
      비율은 '같은 말이 같은 거리를 두 경마장에서 연달아 뛴 기록'의 중간값 (경마장 기준 기록끼리 비교하면
      출전마 수준 차이까지 섞여 과장된다: 영천/부경 기준 기록은 0.963 이지만 같은 말은 0.979).
    영천처럼 기록이 적은 거리는 부경 기준 × 그 비율로 채운다."""

    def __init__(self, H):
        x = H[(H['rcTime'] > 0) & ~H['dnf'] & H['meetc'].isin([1, 2, 3, 4])]
        x = x[x['date'] >= x['date'].max() - pd.Timedelta(days=3 * 365)].copy()
        sm = x['rcTime'] / x['rcDist']
        z = sm.groupby([x['meetc'], x['rcDist']]).transform(lambda s: (s - s.median()) / (s.std() or 1))
        x = x[z.abs() < 4].copy()
        cnt = x.groupby(['meetc', 'rcDist']).size()
        self.std = x.groupby(['meetc', 'rcDist'])['rcTime'].median()[cnt >= 50].to_dict()
        # 영천(4) 비어 있는 거리: 부경(3) 기준 × 공통 거리 비율
        common = [d for (m, d) in self.std if m == 4 and (3, d) in self.std]
        self.k43 = float(np.median([self.std[(4, d)] / self.std[(3, d)] for d in common])) if common else 1.0
        x['std'] = [self.std.get((m, d), np.nan) for m, d in zip(x['meetc'], x['rcDist'])]
        # 그날 주로 빠르기: 같은 날·경마장 모든 경주(거리별 기준 대비)의 중간값. 한 경주만 보면 그 경주 수준·페이스가 섞인다
        rel = (x['rcTime'] / x['std']).groupby([x['meetc'], x['date']])
        x['var'] = rel.transform('median').where(rel.transform('count') >= 20, 1.0)
        dv = x.groupby(['meetc', 'date'])['var'].first()
        self.dvar = dv.to_dict()
        # 거리 바꿈 보정: 같은 경마장, 120일 안 연속 출주에서 (실제 - 환산) ~ b·log(d2/d1)
        x = x.sort_values(['hrNo', 'date', 'rcNo'])
        g = x.groupby('hrNo')
        pt, pd_, pm, pv, pdt = (g[c].shift(1) for c in ('rcTime', 'rcDist', 'meetc', 'var', 'date'))
        # 경마장 사이 비율: 같은 말·같은 거리·120일 안, 이전 경마장 a → 이번 경마장 b 의 기록 비율 (주로 빠르기 뺀 값)
        same = (pd_ == x['rcDist']) & pt.notna() & (pm != x['meetc']) & ((x['date'] - pdt).dt.days <= 120)
        rr = (x['rcTime'] / x['var']) / (pt / pv)
        self.pair = {}
        for (a, b), r in rr[same & rr.between(0.85, 1.15)].groupby([pm[same], x.loc[same, 'meetc']]):
            if len(r) >= 30:
                self.pair[(int(a), int(b))] = 1 + (float(r.median()) - 1) * len(r) / (len(r) + 50)   # 적으면 1 쪽으로
        for (a, b), r in list(self.pair.items()):
            self.pair.setdefault((b, a), 1 / r)
        if (3, 4) in self.pair: self.k43 = self.pair[(3, 4)]
        ok = (pm == x['meetc']) & pt.notna() & (pd_ != x['rcDist']) & ((x['date'] - pdt).dt.days <= 120)
        pstd = pd.Series([self.std.get((m, d), np.nan) for m, d in zip(pm, pd_)], index=x.index)
        res = x['rcTime'] - pt / pv * x['std'] / pstd
        lr = np.log(x['rcDist'] / pd_)
        self.b = {}
        for m in (1, 2, 3):
            k = ok & (x['meetc'] == m) & res.notna() & (res.abs() < 10)
            if k.sum() >= 300:
                self.b[m] = float((res[k] * lr[k]).sum() / (lr[k] ** 2).sum())
        # 거리 조합별 남는 치우침 (예: 서울 1600→1700 은 1.4초 더 빠르게 뜀): 중간값, 적으면 0 쪽으로
        self.pb = {}
        rest = res - pd.Series([self.b.get(m, 0.0) for m in x['meetc']], index=x.index) * lr
        k = ok & rest.notna() & (rest.abs() < 10)
        for (m, a, b), r in rest[k].groupby([x.loc[k, 'meetc'], pd_[k], x.loc[k, 'rcDist']]):
            if len(r) >= 40:
                self.pb[(int(m), int(a), int(b))] = float(r.median()) * len(r) / (len(r) + 100)
        print('  거리 환산: 기준 기록 ' + str(len(self.std)) + '개, 거리 바꿈 보정 ' + ', '.join(f'{m}:{v:+.1f}' for m, v in self.b.items())
              + f', 영천/부경 {self.k43:.3f}, 경마장 사이 ' + ', '.join(f'{a}→{b}:{r:.3f}' for (a, b), r in sorted(self.pair.items())))

    def _interp(self, meet, d):
        ds = sorted(x for (m, x) in self.std if m == meet)
        lo = [x for x in ds if x < d]; hi = [x for x in ds if x > d]
        if not lo or not hi: return None
        a, b = lo[-1], hi[0]
        return self.std[(meet, a)] + (self.std[(meet, b)] - self.std[(meet, a)]) * (d - a) / (b - a)

    def ref(self, meet, d):
        v = self.std.get((meet, d))
        if v is None and meet == 4 and (3, d) in self.std:
            v = self.std[(3, d)] * self.k43
        if v is None:   # 기준 없는 거리(예: 부경 2200m): 그 경마장 앞뒤 거리로 보간, 안 되면 가까운 거리 × 서울 거리 비율
            v = self._interp(meet, d)
        if v is None and meet != 1 and meet != 2:
            s1 = self.std.get((1, d)) or self._interp(1, d)
            near = [x for (m, x) in self.std if m in (meet, 3 if meet == 4 else meet)]
            if s1 and near:
                n = min(near, key=lambda x: abs(x - d))
                base = self.std.get((meet, n)) or self.std.get((3, n), 0) * (self.k43 if meet == 4 else 1)
                s1n = self.std.get((1, n)) or self._interp(1, n)
                if base and s1n: v = base * s1 / s1n
        return v

    @staticmethod
    def ok_pair(m1, m2):
        return m1 == m2 or (m1 != 2 and m2 != 2)   # 제주(조랑말)는 제주끼리만

    def __call__(self, t, d1, date, meet, d2, src=None):
        src = meet if src is None else src
        if not self.ok_pair(src, meet): return None
        k = 1.0
        if src != meet:
            k = self.pair.get((src, meet))
            if k is None and (src, 3) in self.pair and (3, meet) in self.pair:
                k = self.pair[(src, 3)] * self.pair[(3, meet)]   # 영천↔서울처럼 오간 말이 적으면 부경을 거쳐서
            if k is None: return None          # 그래도 없으면 환산하지 않는다
        # 그 경마장 안에서 오늘 거리로 (그 경마장에 오늘 거리 기준이 없으면 오늘 경마장의 거리 비율)
        if src == 4 and ((4, d1) not in self.std or (4, d2) not in self.std) and (3, d1) in self.std and (3, d2) in self.std:
            a, b = self.std[(3, d1)], self.std[(3, d2)]   # 영천은 두 거리 다 기준이 있을 때만 영천 기준, 아니면 부경 거리 비율
        else:
            a, b = self.ref(src, d1), self.ref(src, d2)
        if not a or not b:
            a, b = self.ref(meet, d1), self.ref(meet, d2)
        if not a or not b or not t or t <= 0 or not math.isfinite(a) or not math.isfinite(b) or not math.isfinite(t): return None
        v = self.dvar.get((src, date), 1.0)
        if not (isinstance(v, float) and math.isfinite(v) and 0.8 < v < 1.2): v = 1.0   # 기준 없는 거리면 주로 보정 없이
        bb = self.b.get(src, self.b.get(3, 0.0) if src == 4 else 0.0)
        pb = self.pb.get((src, d1, d2), self.pb.get((3, d1, d2), 0.0) if src == 4 else 0.0)
        out = (t / v * b / a + bb * math.log(d2 / d1) + pb) * k
        return out if math.isfinite(out) else None


CONV = None


def cmp_for(h, nm, P, day, meet, extra):
    """말 비교 화면용 기록·수치 (점수 없이 있는 그대로). 없는 값은 넣지 않는다."""
    c = {}
    if nm is not None:
        for k, col in (('sex', 'sex'), ('prd', 'prd'), ('owner', 'owName')):
            t = text(nm.get(col))
            if t: c[k] = t
        rec = {}
        for per in ('T', 'Y'):
            n = _int(nm.get(f'rcCnt{per}'))
            if n is not None:
                rec[per] = [n, _int(nm.get(f'ord1Cnt{per}')) or 0, _int(nm.get(f'ord2Cnt{per}')) or 0, _int(nm.get(f'ord3Cnt{per}')) or 0]
        if rec: c['rec'] = rec
        prize = {k: _int(nm.get(col)) for k, col in (('T', 'chaksunT'), ('Y', 'chaksunY'), ('M6', 'chaksun_6m'))}
        prize = {k: v for k, v in prize.items() if v is not None}
        if prize: c['prize'] = prize
    if P is not None and len(P):
        bd = text(P.iloc[-1].get('birthday')) if 'birthday' in P.columns else None
        if bd and len(bd) >= 8 and bd[:8].isdigit(): c['birth'] = f'{bd[:4]}-{bd[4:6]}-{bd[6:8]}'
        w = P[P['bw'] > 0].iloc[-5:]
        if len(w):
            c['wt'] = [[_mmdd(d), int(b)] for d, b in zip(w['date'], w['bw'])]
        ok = P[(P['rcTime'] > 0) & ~P['dnf']]
        dist = num_or_none(h.get('rcDist'), 0)
        same = ok[(ok['rcDist'] == dist) & (ok['meetc'] == int(meet))] if dist else ok.iloc[0:0]
        if len(same):
            b = same.loc[same['rcTime'].idxmin()]
            c['best'] = {'t': round(float(b['rcTime']), 1), 'd': b['date'].strftime('%Y-%m-%d'), 'n': int(len(same))}
            r3 = same.iloc[-3:]   # 같은 거리 최근 3번 평균: 예전 최고 기록과 요즘 상태를 나눠 보기
            c['recent'] = {'t': round(float(r3['rcTime'].mean()), 1), 'n': int(len(r3)), 'd': r3.iloc[-1]['date'].strftime('%Y-%m-%d')}
        if len(ok):
            l = ok.iloc[-1]
            c['last'] = {'t': round(float(l['rcTime']), 1), 'dist': int(l['rcDist']), 'd': l['date'].strftime('%Y-%m-%d'),
                         'same': bool(dist and int(l['rcDist']) == dist and int(l['meetc']) == int(meet))}
            # 다른 거리·다른 경마장이었으면 오늘 거리·경마장으로 환산
            if CONV is not None and dist and not c['last']['same']:
                lm = int(l['meetc'])
                cv = CONV(float(l['rcTime']), int(l['rcDist']), l['date'], int(meet), int(dist), src=lm)
                if cv:
                    c['conv'] = {'t': round(cv, 1), 'from': int(l['rcDist'])}
                    if lm != int(meet): c['conv']['fromMeet'] = NAME.get(lm, '')
                    # 이 말이 오늘 거리를 1년 안에 뛴 적이 있으면 환산 65% + 그 기록 35% (검증: 오차 1.36 → 1.29초)
                    if len(same):
                        r3y = same[same['date'] >= pd.Timestamp(day) - pd.Timedelta(days=365)].iloc[-3:]
                        if len(r3y):
                            c['conv']['t'] = round(cv * 0.65 + float(r3y['rcTime'].mean()) * 0.35, 1)
                            c['conv']['mix'] = int(len(r3y))
        r4 = P.iloc[-4:]
        g = r4['g1f'].dropna()
        if len(g): c['g1f'] = round(float(g.mean()), 2)          # 마지막 200m 평균 (초)
        s1 = pd.to_numeric(np.where(r4['meetc'].isin([3, 4]), r4['buS1fOrd'], r4['sjS1fOrd']), errors='coerce')
        s1 = s1[s1 > 0]
        if len(s1): c['s1'] = round(float(np.mean(s1)), 1)        # 초반 평균 순위
        gap = (r4['behind'] * r4['rcDist'] / 1000).dropna()
        if len(gap): c['gap'] = round(float(gap.clip(lower=0).mean()), 1)   # 1착과 평균 차이 (초)
    hx = (extra or {}).get('info', {}).get(str(h['hrNo']))
    if hx:
        for k in ('amt', 'amtKind', 'sire', 'dam'):
            if hx.get(k) not in (None, ''): c[k] = hx[k]
    cl = (extra or {}).get('clinic', {}).get(str(h['hrNo']))
    if cl is not None:
        lim = (day - pd.Timedelta(days=365)).strftime('%Y-%m-%d')
        items = [x for x in cl.get('items', []) if str(x.get('d', '')) >= lim and str(x.get('d', '')) < day.strftime('%Y-%m-%d')]
        # 병명 없이 장제소(편자 다는 곳)에 남은 기록은 진료가 아니라 발굽 관리 → 표시만 하고 건수에서 뺀다
        items = [dict(x, ill='장제(편자 관리)', f=1) if not x.get('ill') and '장제' in str(x.get('place') or '') else x for x in items]
        c['clinic'] = sorted(items, key=lambda x: x.get('d', ''), reverse=True)[:20]
        c['clinicN'] = sum(1 for x in items if not x.get('f'))
        since = (extra or {}).get('clinic', {}).get('_from')
        if since: c['clinicFrom'] = max(since, lim)   # 진료 기록이 있는 기간의 시작일
    return c


def load_extra(data_dir):
    """수집기 밖에서 받는 말 정보 (horse_extra.py 가 만든 파일). 없으면 빈 값"""
    out = {}
    for k, fn in (('info', 'horse-info.json'), ('clinic', 'horse-clinic.json')):
        p = os.path.join(data_dir, fn) if data_dir else None
        if p and os.path.exists(p):
            try:
                out[k] = json.load(open(p, encoding='utf-8'))
            except Exception as e:
                print(f'  {fn} 읽기 실패: {e}')
    return out


def results_for(R, date, meet):
    r = R[(R['rcDate'] == date) & (R['src_meet'].astype(str) == str(meet))]
    out, jk, final = {}, {}, {}
    for x in r.itertuples():
        rc, no = int(x.rcNo), int(x.chulNo)
        jk[(rc, no)] = x.jkName   # 당일 기수 변경이 반영된 이름
        o = pd.to_numeric(x.ord, errors='coerce')
        if pd.isna(o) or o <= 0 or str(getattr(x, 'ordBigo', '')) in ('출전취소', '경주제외'):
            continue
        out[(rc, no)] = (int(o), clean(x.winOdds))
        f = final.setdefault(rc, {'track': track_state(x.track), 'odds': {}, 'bwd': {}})
        po = clean(getattr(x, 'plcOdds', None))
        if po is not None and po >= 1:   # 연승 확정 배당 (3착 안에 든 말만 있음) → race['div']['연승']
            f.setdefault('plc', {})[str(no)] = po
        od = clean(x.winOdds)
        if od is not None and od >= 1:
            f['odds'][str(no)] = od
        m = pd.Series([str(x.wgHr)]).str.extract(r'\(([+-]?\d+)\)')[0].iloc[0]
        if not pd.isna(m):
            f['bwd'][str(no)] = float(m)
    # 아직 안 달린 경주(1착이 없음)에 붙어 온 코드(출전취소 94 등)는 결과가 아니다 → 그 경주 결과·확정 배당은 버린다
    run = {rc for (rc, no), (o, _) in out.items() if o == 1}
    out = {k: v for k, v in out.items() if k[0] in run}
    final = {rc: f for rc, f in final.items() if rc in run}
    return out, jk, final


def _col(H, pats):
    import re
    for pat in pats:
        for c in H.columns:
            if re.fullmatch(pat, c, flags=re.I):
                return c
    return None


def runs_for(H, date, meet):
    """경주 복기용: 말마다 초반(S1F) 순위, 4코너 순위, 마지막 200m 기록, 1착과 기록 차 (결과가 나온 경주만)"""
    day = pd.to_datetime(date)
    r = H[(H['date'] == day) & (H['meetc'] == int(meet)) & (H['ord'] > 0)]
    if r.empty:
        return {}
    bu = int(meet) in (3, 4)
    s1c = _col(H, [r'buS1fOrd'] if bu else [r'sjS1fOrd'])
    c4c = _col(H, [r'bu_?G3f_?Ord'] if bu else [r'sj_?4c_?Ord'])
    out = {}
    for rc, g in r.groupby('rcNo'):
        wt = g.loc[g['ord'] == 1, 'rcTime']
        wt = float(wt.iloc[0]) if len(wt) and wt.iloc[0] > 0 else None
        for x in g.itertuples():
            def ordv(c):
                if c is None: return None
                v = pd.to_numeric(getattr(x, c, None), errors='coerce')
                return None if pd.isna(v) or v <= 0 else int(v)
            g1 = None if pd.isna(x.g1f) else round(float(x.g1f), 1)
            gap = None
            if wt is not None and x.rcTime > 0 and not x.dnf:
                gap = round(max(0.0, float(x.rcTime) - wt), 1)
            run = {'s1': ordv(s1c), 'c4': ordv(c4c), 'g1': g1, 'gap': gap}
            if any(v is not None for v in run.values()):
                out[(int(rc), int(x.chulNo))] = run
    return out


POOL_KEYS = {'단승식': '단승', '복승식': '복승', '쌍승식': '쌍승', '삼복승식': '삼복승', '삼쌍승식': '삼쌍승', '복연승식': '복연'}


def dividends_for(raw_dir, date, meet, res):
    """확정배당 통합정보(all-odds 원본 JSON)에서 실제 1·2·3착 조합의 확정 배당만 뽑는다 → {경주: {'복승': 12.3, ...}}
    성적 화면의 '당일 분석 1·2·3위 그대로 샀을 때' 승식별 회수율용. 원본이 아직 없으면 빈 dict"""
    path = os.path.join(raw_dir, 'all-odds', f'meet{meet}', date[:4], f'{date}.json')
    if not os.path.exists(path):
        if res:
            print(f'  확정배당 원본 없음: {path} (all-odds 수집 뒤 다시 export 하면 승식 회수율에 들어감)')
        return {}
    try:
        items = json.load(open(path, encoding='utf-8'))
    except ValueError:
        return {}
    order = {}
    for (rc, no), (o, _) in res.items():
        order.setdefault(rc, []).append((o, no))
    win = {}
    for rc, lst in order.items():
        lst.sort()
        ords = [o for o, _ in lst[:3]]
        if len(lst) < 3 or ords != [1, 2, 3]:
            continue   # 동착·실격 등은 건너뜀
        a, b, c = (no for _, no in lst[:3])
        win[rc] = {'단승': (a,), '복승': tuple(sorted((a, b))), '쌍승': (a, b),
                   '삼복승': tuple(sorted((a, b, c))), '삼쌍승': (a, b, c),
                   '복연': {tuple(sorted(p)) for p in ((a, b), (a, c), (b, c))}}
    out = {}
    for x in items if isinstance(items, list) else []:
        k = POOL_KEYS.get(str(x.get('pool', '')).strip())
        if not k:
            continue
        try:
            rc = int(float(x.get('rcNo'))); od = float(x.get('odds'))
            key = tuple(int(float(x.get(c) or 0)) for c in ('chulNo', 'chulNo2', 'chulNo3'))
        except (TypeError, ValueError):
            continue
        key = tuple(v for v in key if v > 0)
        if k in ('복승', '삼복승', '복연'):
            key = tuple(sorted(key))
        if rc not in win or od <= 0:
            continue
        if k == '복연':   # 적중 조합이 셋: {"1-6": 3.2, "1-9": 4.1, "6-9": 5.0}
            if key in win[rc][k]:
                out.setdefault(rc, {}).setdefault('복연', {})[f'{key[0]}-{key[1]}'] = od
        elif win[rc][k] == key:
            out.setdefault(rc, {})[k] = od
    # 경주 전에 받은 원본(아직 확정 전 배당)이면 버린다: 확정배당의 단승은 경주성적의 1착 확정 단승과 같아야 한다
    # (확정이면 소수 첫째 자리까지 같음 → 2% 또는 0.1 넘게 다르면 그 경주는 제외)
    bad = []
    for rc in list(out):
        w = [v[1] for (r_, no), v in res.items() if r_ == rc and v[0] == 1 and v[1]]
        dv = out[rc].get('단승')
        if not w or dv is None or abs(dv - w[0]) > max(0.1, 0.02 * w[0]):
            bad.append(rc); del out[rc]
    if bad:
        print(f'  확정배당이 아직 확정 전으로 보여 뺀 경주: {sorted(bad)} (밤 수집 뒤 다시 export 하면 들어감)')
    return out


def export(a):
    pre = json.load(open(os.path.join(HERE, 'model_weights_pre.json'), encoding='utf-8'))
    H = K.prepare_history(a.history)
    global CONV
    try:
        CONV = DistConv(H)
    except Exception as e:
        print(f'  거리 환산 준비 실패 → 환산 없이: {e}')
    ref = K.load_referee(a.referee)
    raw_all = pd.read_csv(a.entries, encoding='utf-8-sig', dtype=str)
    R = pd.read_csv(a.history, encoding='utf-8-sig', dtype=str,
                    usecols=lambda c: c in ('src_meet', 'rcDate', 'rcNo', 'chulNo', 'ord', 'winOdds', 'plcOdds', 'jkName', 'wgHr', 'track'))
    if a.date:
        dates = [a.date]
    else:
        ds = raw_all['rcDate'].astype(str)
        dates = sorted(d for d in ds.unique() if (not a.date_from or d >= a.date_from) and (not a.date_to or d <= a.date_to))
        if not dates:
            print(f'출전표에 {a.date_from}~{a.date_to} 경주일이 없습니다: {a.entries}')
            return
    extra = load_extra(a.extra)
    for d in dates:
        export_day(a, d, pre, H, ref, raw_all, R, extra)


def export_day(a, date, pre, H, ref, raw_all, R, extra=None):
    raw = raw_all[raw_all['rcDate'].astype(str) == date]
    meets = [int(x) for x in a.meets.split(',')] if a.meets else sorted({int(x) for x in raw['src_meet'].astype(str)})
    doc = {'date': date, 'feats': K.FEATS, 'bin': sorted(K.BIN), 'dayOnly': list(DAY_ONLY), 'meets': [],
           'pre': {'feats': pre['feats'], 'bin': pre['bin'], 'w': pre['w'], 'note': pre.get('note', '')}}   # 가중치 화면용
    for m in meets:
        RD.MEET = m
        sub = raw[raw['src_meet'].astype(str) == str(m)]
        if sub.empty:
            print(f'{NAME[m]}: {date} 출전표 없음, 건너뜀')
            continue
        E = RD.load_entries(a.entries, date, a.history)
        E['bw'] = np.nan; E['bwd'] = np.nan; E['wet'] = False; E['odds'] = 1.0
        day = pd.to_datetime(date)
        F = K.features_for(E, H, ref, day, meet=m)
        Hb = H[H['date'] < day]
        byhorse = {k: g for k, g in Hb.groupby('hrNo')}
        names = sub.set_index([K.num(sub['rcNo']), K.num(sub['chulNo'])])
        st = sub.groupby(K.num(sub['rcNo']))['stTime'].first()
        res, jk_today, final = results_for(R, date, m)
        divs = dividends_for(a.raw, date, m, res)
        runs = runs_for(H, date, m)
        races = []
        for rn, d in F.groupby('rcNo'):
            d = d.sort_values('chulNo').reset_index(drop=True)
            X = standardize(d, pre['feats'], set(pre['bin']))
            W = np.asarray(pre['w'])
            u = X @ W; p = np.exp(u - u.max()); p /= p.sum()
            C = X * W   # 말마다 요인별 기여 (같은 경주 평균 대비)
            col = {f: j for j, f in enumerate(pre['feats'])}
            rank = {i: k + 1 for k, i in enumerate(np.argsort(-p))}
            try:
                lead = lead_probs(d, byhorse)
            except Exception as ex:   # 안내용이라 실패해도 경주는 낸다
                print(f'  선두 확률 실패 {rn}R: {ex}'); lead = None
            horses = []
            for i, h in d.iterrows():
                key = (int(rn), int(h['chulNo']))
                nm = names.loc[key] if key in names.index else None
                fin = res.get(key)
                horses.append({
                    'no': int(h['chulNo']), 'hrNo': str(h['hrNo']), 'name': text(h['hrName']),
                    'jkName': text(jk_today.get(key)) or (None if nm is None else text(nm.get('jkName'))),
                    'trName': None if nm is None else text(nm.get('trName')),
                    'days': clean(h['days']), 'first': int(h['first']),
                    'f': [None if f in DAY_ONLY else clean(h[f]) for f in K.FEATS],
                    'preP': round(float(p[i]), 5), 'preRank': int(rank[i]),
                    'ord': None if fin is None else fin[0], 'finalOdds': None if fin is None else fin[1],
                    'run': runs.get(key),   # 경주 복기: 초반·4코너 순위, 마지막 200m, 1착과 차이
                    # 전날 예상에서 요인마다 이 말을 얼마나 올렸나(+)/내렸나(-) — 같은 경주 평균 대비, 로짓 단위
                    'preWhy': {f: round(float(C[i, j]), 4) for f, j in col.items() if abs(C[i, j]) >= 0.005},
                    'facts': dict(facts_for(h, byhorse.get(h['hrNo']), Hb, day, m),
                                  **({} if lead is None else {'lead': round(float(lead[i]), 3)})),
                    'cmp': cmp_for(h, nm, byhorse.get(h['hrNo']), day, m, extra)})   # 말 비교 화면
            t = str(st.get(rn, '')).replace('출발', '').strip().lstrip(':').strip()
            race = {'rcNo': int(rn), 'stTime': t, 'dist': int(d['rcDist'].iloc[0]), 'horses': horses}
            rs = sub[K.num(sub['rcNo']) == rn]
            if len(rs):   # 경주 조건 (말 비교 화면 안내)
                cond = {k: text(rs.iloc[0].get(col)) for k, col in (('budam', 'budam'), ('rank', 'rank'), ('age', 'ageCond'), ('sex', 'sexCond'))}
                cond = {k: v for k, v in cond.items() if v}
                if cond: race['cond'] = cond
            plc = final.get(int(rn), {}).pop('plc', None)
            if int(rn) in final and len(final[int(rn)]['odds']) >= 2:
                race['final'] = final[int(rn)]
            if int(rn) in divs:
                race['div'] = divs[int(rn)]   # 실제 착순 조합의 확정 배당 (승식별)
            if plc:
                race.setdefault('div', {})['연승'] = plc   # {"8": 1.4, "3": 2.1, "11": 3.0}
            races.append(race)
        doc['meets'].append({'meet': m, 'name': NAME[m], 'dayWeights': load_w(DAY_W[m]), 'races': races})
        print(f'{NAME[m]}: {len(races)}경주 {sum(len(r["horses"]) for r in races)}두, 확정 착순 {len(res)}두, 승식 배당 {len(divs)}경주, 구간 기록 {len(runs)}두')
    if not doc['meets']:
        print(f'{date}: 출전표 없음, 파일을 만들지 않음')
        return
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, f'day-{date}.json')
    tmp = path + '.tmp'   # 웹이 쓰는 도중의 파일을 읽지 않도록 다 쓴 뒤 바꿔치기
    with open(tmp, 'w', encoding='utf-8') as fp:
        json.dump(doc, fp, ensure_ascii=False, allow_nan=False)   # NaN이 섞이면 여기서 바로 오류
    os.replace(tmp, path)
    print('저장', path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', help='하루만: 20261115')
    ap.add_argument('--from', dest='date_from', help='여러 날: 시작일 20261106')
    ap.add_argument('--to', dest='date_to', help='여러 날: 종료일 20261115')
    ap.add_argument('--meets', default=None, help='예: 1,4 (빼면 출전표에 있는 경마장 전부)')
    ap.add_argument('--entries', default='C:/kra-data/entry-sheet.csv')
    ap.add_argument('--history', default='C:/kra-data/race-result.csv')
    ap.add_argument('--referee', default='C:/kra-data/referee.csv')
    ap.add_argument('--raw', default='C:/kra-data/raw', help='수집기 원본 폴더 (all-odds 확정배당)')
    ap.add_argument('--out', default='C:/kra-data/web')
    ap.add_argument('--extra', default=None, help='horse-info.json, horse-clinic.json 이 있는 폴더 (말 비교: 거래가·진료)')
    export(ap.parse_args())
