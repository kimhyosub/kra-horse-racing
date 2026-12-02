"""말 비교용 추가 정보: 최근 거래가·혈통(경주마정보 API310), 경주 전 1년 진료 내역(API141)

  python horse_extra.py --entries /srv/kra-data/entry-sheet.csv --from 20261204 --to 20261206 --out /srv/kra-data

만드는 파일 (export_web.py --extra 가 읽는다)
  horse-info.json   {마번: {"amt": 원, "sire": 부마, "dam": 모마}}           — 경마장별 현역마 전체, 하루 한 번
  horse-clinic.json {마번: {"at": 받은 날, "items": [{"d","ill","place"}]}}  — 출전마만, 6일 지나면 다시
인증키는 환경변수 KRA_SERVICE_KEY. 실패해도 이미 있는 파일은 그대로 두고 0으로 끝낸다 (웹 갱신을 막지 않음).
"""
import argparse, datetime as dt, json, os, re, sys, time, urllib.parse, urllib.request

BASE = 'https://apis.data.go.kr/B551015'
INFO, CLINIC = 'API310/raceHorseInfo', 'API141/clincList'


def call(path, params, key):
    k = key if '%' in key else urllib.parse.quote(key, safe='')
    q = urllib.parse.urlencode({**params, '_type': 'json'})
    url = f'{BASE}/{path}?serviceKey={k}&{q}'
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                d = json.loads(r.read().decode('utf-8'))
            h = d.get('response', {}).get('header', {})
            if str(h.get('resultCode', '00')) not in ('00', '0'):
                raise RuntimeError(f"{h.get('resultCode')} {h.get('resultMsg')}")
            body = d.get('response', {}).get('body', {})
            items = body.get('items') or {}
            it = items.get('item', []) if isinstance(items, dict) else []
            if isinstance(it, dict): it = [it]
            return it, int(body.get('totalCount') or 0)
        except Exception as e:
            if i == 2: raise
            print(f'  다시 시도 ({e})'); time.sleep(2 + i * 3)


def won(v):
    """'35,000,000' / 35000000 / '-' → 정수 원 (없으면 None). '56,979천원' 은 천원 단위"""
    if v is None: return None
    s = re.sub(r'[^\d]', '', str(v))
    if not s or int(s) <= 0: return None
    return int(s) * (1000 if '천원' in str(v) else 1)


def price(x):
    """hrLastAmt '56,979천원(개별)' / '자가생산', hrLastAmtEn '56,979,000 won' → (원, 종류)"""
    ko = str(x.get('hrLastAmt') or '').strip()
    kind = re.search(r'\(([^)]+)\)', ko)
    kind = kind.group(1) if kind else (ko if ko and not re.search(r'\d', ko) and ko != '-' else None)
    amt = won(x.get('hrLastAmtEn')) if re.search(r'\d', str(x.get('hrLastAmtEn') or '')) else won(ko)
    return amt, kind


def day(v):
    s = re.sub(r'[^\d]', '', str(v or ''))[:8]
    return f'{s[:4]}-{s[4:6]}-{s[6:8]}' if len(s) == 8 else None


def load(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return {}


def save(p, d):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, p)


def fetch_info(key, out, meets):
    p = os.path.join(out, 'horse-info.json')
    if os.path.exists(p) and dt.date.fromtimestamp(os.path.getmtime(p)) == dt.date.today():
        print('  경주마정보: 오늘 이미 받음'); return
    info, calls = {}, 0
    for m in meets:
        page, got = 1, 0
        while True:
            items, total = call(INFO, {'meet': m, 'pageNo': page, 'numOfRows': 1000}, key); calls += 1
            for x in items:
                no = str(x.get('hrNo') or '').strip()
                if not no: continue
                amt, kind = price(x)
                info[no] = {k: v for k, v in (('amt', amt), ('amtKind', kind), ('sire', (x.get('faHrName') or '').strip() or None),
                                              ('dam', (x.get('moHrName') or '').strip() or None)) if v is not None}
            got += len(items)
            if not items or got >= total or page >= 20: break
            page += 1
        print(f'  경주마정보 경마장 {m}: {got}두')
    if info:
        save(p, info)
    print(f'  경주마정보 {len(info)}두, 거래가 있음 {sum(1 for v in info.values() if "amt" in v)}두 (호출 {calls}건)')


def fetch_clinic(key, out, horses, limit):
    p = os.path.join(out, 'horse-clinic.json')
    cl = load(p)
    today = dt.date.today()
    todo = [h for h in horses if h not in cl or (today - dt.date.fromisoformat(cl[h].get('at', '2000-01-01'))).days >= 6]
    print(f'  진료내역: 출전마 {len(horses)}두 중 새로 받을 말 {len(todo)}두')
    done = 0
    for h in todo[:limit]:
        try:
            items, total = call(CLINIC, {'hrno': h, 'pageNo': 1, 'numOfRows': 100}, key)
        except Exception as e:
            print(f'  진료내역 중단 ({h}): {e}'); break
        rows = []
        for x in items:
            d = day(x.get('treaDt'))
            if not d: continue
            rows.append({k: v for k, v in (('d', d), ('ill', (x.get('illName') or '').strip() or None),
                                           ('place', (x.get('treaPlceNm') or x.get('busnNm') or '').strip() or None)) if v})
        cl[h] = {'at': today.isoformat(), 'items': rows}
        done += 1
        if done % 50 == 0: save(p, cl)
    save(p, cl)
    print(f'  진료내역 {done}두 받음 (호출 {done}건)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--entries', required=True)
    ap.add_argument('--from', dest='f', required=True)
    ap.add_argument('--to', dest='t', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--meets', default='1,2,3')
    ap.add_argument('--limit', type=int, default=1500, help='진료내역 하루 호출 상한 (API 하루 3,000건)')
    a = ap.parse_args()
    key = (os.environ.get('KRA_SERVICE_KEY') or '').strip()
    if not key:
        print('KRA_SERVICE_KEY 없음 → 건너뜀'); return
    import pandas as pd
    e = pd.read_csv(a.entries, encoding='utf-8-sig', dtype=str, usecols=lambda c: c in ('rcDate', 'hrNo'))
    e = e[(e['rcDate'] >= a.f) & (e['rcDate'] <= a.t)]
    horses = sorted({h.strip() for h in e['hrNo'].dropna() if h.strip()})
    if not horses:
        print(f'  {a.f}~{a.t} 출전마 없음 → 건너뜀'); return
    for name, fn in (('경주마정보', lambda: fetch_info(key, a.out, [m for m in a.meets.split(',') if m])),
                     ('진료내역', lambda: fetch_clinic(key, a.out, horses, a.limit))):
        try:
            fn()
        except Exception as ex:
            print(f'  {name} 실패 (건너뜀): {ex}')


if __name__ == '__main__':
    main()
