"""주간 총평 재료: 금·토·일 일간 총평 본문과 검증 리포트(/stats) 글을 텍스트로 뽑는다 (서버에서)

  python3 kra-analysis/weekly_input.py [금요일 YYYYMMDD] > /srv/kra-data/weekly-input.txt
날짜를 안 주면 가장 최근 지난 금요일.
"""
import datetime as dt, re, sys, urllib.request
from html.parser import HTMLParser

BASE = 'http://localhost:8090'


class Text(HTMLParser):
    SKIP = {'script', 'style', 'nav', 'footer', 'header', 'svg', 'noscript'}
    BLOCK = {'p', 'div', 'li', 'tr', 'h1', 'h2', 'h3', 'h4', 'section', 'article', 'table', 'br', 'blockquote', 'details', 'summary'}

    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0

    def handle_starttag(self, t, a):
        if t in self.SKIP: self.skip += 1
        if t in self.BLOCK: self.out.append('\n')
        if t in ('td', 'th'): self.out.append(' | ')
        if t == 'img':
            alt = dict(a).get('alt')
            if alt: self.out.append(f'[그림: {alt}]')

    def handle_endtag(self, t):
        if t in self.SKIP and self.skip: self.skip -= 1
        if t in self.BLOCK: self.out.append('\n')

    def handle_data(self, d):
        if not self.skip: self.out.append(d)

    def text(self):
        s = ''.join(self.out)
        s = re.sub(r'[ \t ]+', ' ', s)
        return re.sub(r'\n\s*\n+', '\n', s).strip()


def page(path):
    try:
        h = urllib.request.urlopen(BASE + path, timeout=20).read().decode('utf-8', 'replace')
    except Exception as e:
        return f'(읽기 실패: {e})'
    m = re.search(r'<main.*?</main>', h, re.S)
    p = Text(); p.feed(m.group(0) if m else h); return p.text()


if len(sys.argv) > 1:
    fri = dt.datetime.strptime(sys.argv[1], '%Y%m%d').date()
else:
    t = dt.date.today(); fri = t - dt.timedelta(days=(t.weekday() - 4) % 7 or 7)
for i in range(3):
    d = (fri + dt.timedelta(days=i)).strftime('%Y%m%d')
    print(f'\n===== 일간 총평 {d} =====')
    print(page(f'/guide/daily-{d}'))
print('\n===== 검증 리포트 /stats =====')
print(page('/stats')[:6000])
