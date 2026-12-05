"""연승식 확정 배당(모든 출전마) 받기 → place-odds.csv

  KRA_SERVICE_KEY=... python3 place_odds.py --out /srv/kra-data            # 최근 2개월 다시 받기 (매일)
  KRA_SERVICE_KEY=... python3 place_odds.py --out /srv/kra-data --from 202301   # 처음 한 번: 2023년부터 전부

확정배당율 통합정보(API160_1)는 pool 을 주지 않으면 연승식을 빼고 준다. pool=PLC 로 따로 받으면
3착 안에 못 든 말까지 모든 말의 연승 배당이 나온다 (가치마 '3착 안' 확률을 연승 시장과 비교하는 데 씀).
월 단위·경마장별로 받아 같은 (날짜, 경마장, 경주, 마번)은 새 값으로 덮는다. 실패해도 기존 파일은 그대로 두고 0으로 끝낸다.
"""
import argparse, csv, datetime as dt, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from horse_extra import call

PATH = 'API160_1/integratedInfo_1'
COLS = ['rcDate', 'meet', 'rcNo', 'chulNo', 'plcOdds']


def months(a, b):
    y, m = int(a[:4]), int(a[4:6])
    while f'{y:04d}{m:02d}' <= b:
        yield f'{y:04d}{m:02d}'
        m += 1
        if m == 13: y, m = y + 1, 1


def fetch(key, month, meet):
    rows, page = [], 1
    while True:
        it, total = call(PATH, {'pool': 'PLC', 'rc_month': month, 'meet': meet, 'pageNo': page, 'numOfRows': 1000}, key)
        for x in it:
            try:
                rows.append({'rcDate': str(int(x['rcDate'])), 'meet': meet, 'rcNo': int(x['rcNo']),
                             'chulNo': int(x['chulNo']), 'plcOdds': float(x['odds'])})
            except (KeyError, TypeError, ValueError):
                continue
        if not it or page * 1000 >= total:
            return rows
        page += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--from', dest='frm')
    ap.add_argument('--to')
    a = ap.parse_args()
    key = (os.environ.get('KRA_SERVICE_KEY') or '').strip()
    if not key:
        print('KRA_SERVICE_KEY 없음 → 건너뜀'); return
    today = dt.date.today()
    to = a.to or today.strftime('%Y%m')
    frm = a.frm or (today.replace(day=1) - dt.timedelta(days=1)).strftime('%Y%m')   # 지난달부터
    path = os.path.join(a.out, 'place-odds.csv')
    data = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                data[(r['rcDate'], int(r['meet']), int(r['rcNo']), int(r['chulNo']))] = r
    got = 0
    for mo in months(frm, to):
        for meet in (1, 2, 3):
            try:
                rows = fetch(key, mo, meet)
            except Exception as e:
                print(f'  {mo} 경마장{meet} 실패: {e}'); continue
            for r in rows:
                data[(r['rcDate'], meet, r['rcNo'], r['chulNo'])] = r
            got += len(rows)
            time.sleep(0.3)
    if got == 0:
        print('연승 배당 0건 → 파일 그대로'); return
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for k in sorted(data):
            w.writerow({c: data[k][c] for c in COLS})
    os.replace(tmp, path)
    print(f'연승 배당 {frm}~{to}: {got:,}줄 받음, 파일 {len(data):,}줄')


if __name__ == '__main__':
    main()
