"""확정배당 통합정보(all-odds)에 연승식 배당이 '모든 말'에 있나, 들어온 말에만 있나 확인

  python3 kra-analysis/place_odds_probe.py /srv/kra-data/raw/all-odds/meet1/2026/20261129.json [경주번호]
"""
import json, sys
from collections import Counter

items = json.load(open(sys.argv[1], encoding='utf-8'))
rc = sys.argv[2] if len(sys.argv) > 2 else None
print('승식별 줄 수:', dict(Counter(str(x.get('pool', '')).strip() for x in items)))
pl = [x for x in items if str(x.get('pool', '')).strip() == '연승식']
if rc is None and pl:
    rc = str(int(float(pl[0].get('rcNo'))))
rows = [x for x in pl if str(int(float(x.get('rcNo')))) == rc]
print(f'\n{rc}경주 연승식 {len(rows)}줄 (키: {sorted(rows[0].keys()) if rows else "-"})')
for x in sorted(rows, key=lambda x: float(x.get('chulNo') or 0)):
    print({k: x.get(k) for k in ('chulNo', 'chulNo2', 'odds') if k in x}, {k: v for k, v in x.items() if k not in ('chulNo', 'chulNo2', 'odds', 'pool', 'rcNo', 'rcDate', 'meet')})
