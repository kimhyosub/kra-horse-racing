"""웹 파일에 '오늘 거리 환산'(cmp.conv)이 들어갔나 확인

  python3 kra-analysis/check_conv.py /srv/kra-data/web/day-20261206.json [/srv/kra-data/race-result.csv]

경주마다 '직전이 다른 거리'인 말 수와 환산값이 있는 말 수를 찍고, 빠진 말은 이유를 찾아본다.
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1]
if os.path.isdir(path):
    path = sorted(glob.glob(os.path.join(path, 'day-*.json')))[-1]
doc = json.load(open(path, encoding='utf-8'))
print(path)
miss = []
for m in doc['meets']:
    for r in m['races']:
        diff = [h for h in r['horses'] if h.get('cmp', {}).get('last') and not h['cmp']['last'].get('same')]
        conv = [h for h in diff if h['cmp'].get('conv')]
        print(f"  {m['name']} {r['rcNo']}R {r['dist']}m: 직전 다른 거리 {len(diff)}두, 환산 {len(conv)}두")
        miss += [(m['meet'], r['dist'], h) for h in diff if not h['cmp'].get('conv')]

if miss and len(sys.argv) > 2:
    sys.path.insert(0, os.path.join(HERE, '..', 'kra-raceday'))
    import pandas as pd, kra_features as K, export_web as E
    H = K.prepare_history(sys.argv[2])
    C = E.DistConv(H)
    for meet, dist, h in miss[:8]:
        l = h['cmp']['last']
        P = H[H['hrNo'].astype(str) == str(h['hrNo'])].sort_values('date')
        lm = P['meetc'].iloc[-1] if len(P) else None
        d = pd.Timestamp(l['d'])
        print(f"  빠짐: {h['name']} 직전 {l['dist']}m {l['d']} (직전 경마장 {lm}, 오늘 {meet}) "
              f"기준({meet},{l['dist']})={C.std.get((meet, l['dist']))} 기준({meet},{dist})={C.std.get((meet, dist))} "
              f"환산={C(l['t'], l['dist'], d, meet, dist)}")
