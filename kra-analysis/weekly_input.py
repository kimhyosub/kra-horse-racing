"""주간 총평 재료: 금·토·일 일간 총평 본문과 검증 리포트(/stats) 글을 텍스트로 뽑는다 (서버에서)

  python3 kra-analysis/weekly_input.py [금요일 YYYYMMDD] [--full]
날짜를 안 주면 가장 최근 지난 금요일. 기본은 짧게(하루 3,500자, 검증 리포트는 ★·회수율 줄만) — 채팅에 붙여 넣기 좋게.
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


FULL = '--full' in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith('--')]
if args:
    fri = dt.datetime.strptime(args[0], '%Y%m%d').date()
else:
    t = dt.date.today(); fri = t - dt.timedelta(days=(t.weekday() - 4) % 7 or 7)
for i in range(3):
    d = (fri + dt.timedelta(days=i)).strftime('%Y%m%d')
    txt = page(f'/guide/daily-{d}')
    # 글 앞 메뉴·목록을 건너뛰고 본문 제목부터
    k = txt.find('총평')
    txt = txt[max(0, k - 40):] if k >= 0 else txt
    print(f'\n===== {d} =====')
    if FULL or len(txt) <= 3500:
        print(txt)
    else:
        print(txt[:3500] + ' …(생략)')
        k = txt.find('\n가치마 성적표')   # 잘려도 가치마 성적 줄은 꼭
        if k >= 0: print(txt[k:k + 300].strip())
st = page('/stats')
print('\n===== 검증 리포트 =====')
if FULL:
    print(st[:6000])
else:
    keep = [l for l in st.splitlines() if re.search(r'★|회수율|적중|건|1위', l)]
    print('\n'.join(keep[:25]))
