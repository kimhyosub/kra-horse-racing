"""진료 기록 병명 빈도 (말 비교 화면 풀이 사전 만들 때 확인용)
  python3 clinic_terms.py /srv/kra-data/horse-clinic.json [개수]"""
import json, sys, collections
d = json.load(open(sys.argv[1], encoding='utf-8'))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 150
c = collections.Counter()
for k, v in d.items():
    if k.startswith('_'): continue
    for it in v.get('items', []):
        for part in str(it.get('ill') or '(없음)').split(' · '):
            c[part.strip()] += 1
print(f'병명 {len(c)}종, 기록 {sum(c.values())}건')
print(' | '.join(f'{k} {v}' for k, v in c.most_common(n)))
