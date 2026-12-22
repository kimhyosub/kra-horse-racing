"""조교(훈련) 기록 받기 → /srv/kra-data/training.csv   (공공데이터 한국마사회_소속조훈련정보, API49/dalyTrngDtlInfo)

  python3 kra-analysis/training_fetch.py [--out /srv/kra-data] [--from 20230101] [--to 오늘] [--max-calls 2400]

날짜·경마장(1 서울, 2 제주, 3 영남)마다 한 번씩 부른다 (하루 600~700건 → 1,000건 단위 한 쪽).
받은 (날짜, 경마장)은 training-done.txt 에 적어 두고 다음에는 건너뛰므로, 한도(하루 3,000회)에 걸려도 다시 돌리면 이어진다.
KRA_SERVICE_KEY 는 환경변수에서, 없으면 /etc/gachima.env 에서 읽는다. 키는 출력하지 않는다.
"""
import argparse, csv, datetime as dt, json, os, sys, time, urllib.parse, urllib.request

URL = 'https://apis.data.go.kr/B551015/API49/dalyTrngDtlInfo'
COLS = ['meet', 'trDate', 'part', 'partNo', 'hrNo', 'hrNm', 'prGubun', 'prNm', 'run1Cnt', 'run2Cnt', 'stTime', 'spTime', 'trTerm', 'chulGubun']


def get_key():
    k = (os.environ.get('KRA_SERVICE_KEY') or '').strip()
    if not k:
        try:
            for line in open('/etc/gachima.env', encoding='utf-8'):
                if line.startswith('KRA_SERVICE_KEY='):
                    k = line.split('=', 1)[1].strip().strip('"\'')
        except OSError:
            pass
    return k.replace('\r', '')


def call(key, params):
    k = key if '%' in key else urllib.parse.quote(key, safe='')
    url = f'{URL}?serviceKey={k}&{urllib.parse.urlencode({**params, "_type": "json"})}'
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                d = json.loads(r.read().decode('utf-8'))
            if 'OpenAPI_ServiceResponse' in d:
                raise RuntimeError(d['OpenAPI_ServiceResponse'].get('cmmMsgHeader', {}).get('errMsg', '오류'))
            h = d['response']['header']
            if str(h.get('resultCode')) not in ('00', '0'):
                raise RuntimeError(f"{h.get('resultCode')} {h.get('resultMsg')}")
            body = d['response']['body']
            items = body.get('items') or {}
            it = items.get('item', []) if isinstance(items, dict) else []
            if isinstance(it, dict): it = [it]
            return it, int(body.get('totalCount') or 0)
        except Exception as e:
            if i == 2: raise
            time.sleep(2 + i * 3)


def fetch_day(key, date, meet):
    rows, page = [], 1
    while True:
        it, total = call(key, {'pageNo': page, 'numOfRows': 1000, 'meet': meet, 'tr_date': date})
        rows += it
        if not it or page * 1000 >= total:
            return rows, total
        page += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/srv/kra-data')
    ap.add_argument('--from', dest='frm', default='20230101')
    ap.add_argument('--to')
    ap.add_argument('--max-calls', type=int, default=2400)
    a = ap.parse_args()
    key = get_key()
    if not key:
        print('KRA_SERVICE_KEY 없음'); sys.exit(1)
    csv_path = os.path.join(a.out, 'training.csv')
    done_path = os.path.join(a.out, 'training-done.txt')
    done = set()
    if os.path.exists(done_path):
        done = {l.split()[0] + ' ' + l.split()[1] for l in open(done_path, encoding='utf-8') if l.strip()}
    new_file = not os.path.exists(csv_path)
    d0 = dt.datetime.strptime(a.frm, '%Y%m%d').date()
    d1 = dt.datetime.strptime(a.to, '%Y%m%d').date() if a.to else dt.date.today()
    calls = rows_n = days = 0
    fcsv = open(csv_path, 'a', encoding='utf-8', newline='')
    w = csv.DictWriter(fcsv, fieldnames=COLS, extrasaction='ignore')
    if new_file: w.writeheader()
    fdone = open(done_path, 'a', encoding='utf-8')
    d = d0
    try:
        while d <= d1 and calls < a.max_calls:
            ds = d.strftime('%Y%m%d')
            for meet in (1, 2, 3):
                if f'{ds} {meet}' in done: continue
                if calls >= a.max_calls: break
                try:
                    rows, total = fetch_day(key, ds, meet)
                except Exception as e:
                    print(f'  {ds} 경마장{meet} 실패: {e}')
                    if '서비스키' in str(e) or 'LIMIT' in str(e).upper():
                        raise SystemExit(1)
                    continue
                calls += 1
                for r in rows:
                    r['meet'] = meet; r['trDate'] = ds
                    w.writerow(r)
                rows_n += len(rows)
                fdone.write(f'{ds} {meet} {len(rows)}\n')
                time.sleep(0.2)
            fcsv.flush(); fdone.flush()
            days += 1
            d += dt.timedelta(days=1)
    finally:
        fcsv.close(); fdone.close()
    print(f'{a.frm}~{d1:%Y%m%d}: 호출 {calls}회, {rows_n:,}줄 받음 ({days}일 처리, 마지막 {d - dt.timedelta(days=1):%Y%m%d})')


if __name__ == '__main__':
    main()
