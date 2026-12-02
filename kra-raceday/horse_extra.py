"""말 비교용 추가 정보: 최근 거래가·혈통(경주마정보 API310), 진료 내역(경주마 진료현황 API16_1)

  python horse_extra.py --entries /srv/kra-data/entry-sheet.csv --from 20261204 --to 20261206 --out /srv/kra-data

만드는 파일 (export_web.py --extra 가 읽는다)
  horse-info.json   {마번: {"amt": 원, "sire": 부마, "dam": 모마}}           — 경마장별 현역마 전체, 하루 한 번
  horse-clinic.json {마번: {"at": 받은 날, "items": [{"d","ill","place"}]}}  — 경주마 진료현황(API16_1) 전체, 하루 한 번
인증키는 환경변수 KRA_SERVICE_KEY. 실패해도 이미 있는 파일은 그대로 두고 0으로 끝낸다 (웹 갱신을 막지 않음).
"""
import argparse, datetime as dt, json, os, re, sys, time, urllib.parse, urllib.request

BASE = 'https://apis.data.go.kr/B551015'
INFO, CLINIC = 'API310/raceHorseInfo', 'API16_1/raceHorseClinic_1'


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


def fetch_clinic(key, out, horses, max_pages=40):
    """경주마 진료현황 전체(최근 것부터)를 1,000건씩 받아 말별로 묶는다. 출전마는 기록이 없어도 빈 목록으로 남겨
    '0건'(확인함)과 '-'(모름)을 구분한다."""
    p = os.path.join(out, 'horse-clinic.json')
    if os.path.exists(p) and dt.date.fromtimestamp(os.path.getmtime(p)) == dt.date.today():
        old = load(p)
        if old.get('_src') == CLINIC and old.get('_from') and all(h in old for h in horses):
            print('  진료현황: 오늘 이미 받음'); return
    today = dt.date.today().isoformat()
    by, page, got, total = {}, 1, 0, 0
    while page <= max_pages:
        items, total = call(CLINIC, {'pageNo': page, 'numOfRows': 1000}, key)
        for x in items:
            no = str(x.get('hrNo') or '').strip(); d = day(x.get('clinicDate'))
            if not no or not d: continue
            ill = [str(x.get(k) or '').strip() for k in ('illName1', 'illName2')]
            ill = ' · '.join(i for i in ill if i and i != '-') or None
            place = str(x.get('hospiName') or '').strip() or None
            by.setdefault(no, []).append({k: v for k, v in (('d', d), ('ill', ill), ('place', place)) if v})
        got += len(items)
        if not items or got >= total: break
        page += 1
    if not by:
        print('  진료현황: 받은 기록 없음 → 기존 파일 유지'); return
    # API 는 최근 한 달 남짓만 준다 → 전에 받아 둔 기록과 합쳐서 기간을 늘려 간다 (같은 날·병명·병원은 하나로)
    old = load(p) if os.path.exists(p) else {}
    if old.get('_src') != CLINIC: old = {}
    first = min(r['d'] for v in by.values() for r in v)
    since = min([first] + ([old['_from']] if old.get('_from') else []))
    cl = {}
    for no in set(by) | {k for k in old if not k.startswith('_')}:
        seen, items = set(), []
        for r in by.get(no, []) + old.get(no, {}).get('items', []):
            k = (r.get('d'), r.get('ill'), r.get('place'))
            if k in seen: continue
            seen.add(k); items.append(r)
        cl[no] = {'at': today, 'items': sorted(items, key=lambda r: r['d'], reverse=True)}
    for h in horses:
        cl.setdefault(h, {'at': today, 'items': []})
    cl['_src'] = CLINIC   # 어느 API로 만든 파일인지 (예전 API141 파일은 다시 받는다)
    cl['_from'] = since   # 이 날짜 이후 기록을 갖고 있음
    save(p, cl)
    print(f'  진료현황 {got:,}건 / 전체 {total:,}건 (호출 {page}건), 이번 {first} 이후 · 쌓인 기록 {since} 이후, 말 {len(by):,}두 · 출전마 중 기록 있음 {sum(1 for h in horses if h in by)}/{len(horses)}두')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--entries', required=True)
    ap.add_argument('--from', dest='f', required=True)
    ap.add_argument('--to', dest='t', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--meets', default='1,2,3')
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
                     ('진료현황', lambda: fetch_clinic(key, a.out, horses))):
        try:
            fn()
        except Exception as ex:
            print(f'  {name} 실패 (건너뜀): {ex}')


if __name__ == '__main__':
    main()
