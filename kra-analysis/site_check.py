"""서버에서 공개 화면에 분석 스크립트·주요 요소가 붙었는지 확인 (자동 운영 요청용)

  python3 kra-analysis/site_check.py
"""
import re, urllib.request

def get(path):
    try:
        return urllib.request.urlopen('http://localhost:8090' + path, timeout=15).read().decode('utf-8', 'replace')
    except Exception as e:
        return f'(읽기 실패: {e})'

for path in ('/', '/about', '/stats'):
    h = get(path)
    ga = re.search(r'gtag/js\?id=(G-[A-Z0-9]+)', h)
    nv = 'wcslog' in h
    print(f'{path:<8} GA4 {"있음 " + ga.group(1) if ga else "없음"} · 네이버 애널리틱스 {"있음" if nv else "없음"} · {len(h):,}바이트')
