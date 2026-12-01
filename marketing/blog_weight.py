"""네이버 블로그 2편(마체중) 이미지: 표지 + 핵심 요약 카드 (1080×1080)"""
import os, re
from playwright.sync_api import sync_playwright
import importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
CSS = re.search(r'CSS = """(.*?)"""', open(os.path.join(HERE, 'cards.py'), encoding='utf-8').read(), re.S).group(1)
CSS = CSS.replace('html,body{width:1080px;height:1350px}', 'html,body{width:1080px;height:1080px}').replace('.card{width:1080px;height:1350px', '.card{width:1080px;height:1080px')
LOGO = open(os.path.join(HERE, '..', 'kra-web', 'src', 'main', 'resources', 'static', 'logo.svg'), encoding='utf-8').read()
OUT = os.path.join(HERE, 'out', 'blog-body-weight')
brand = f'<div class="brand">{LOGO}가치마</div>'
X = """
.row{display:flex;gap:22px;margin-top:34px}
.box{flex:1;background:#fff;border-radius:26px;padding:30px 30px 28px}
.box .n{font-size:76px;font-weight:900;letter-spacing:-2px;line-height:1.05}
.box .l{font-size:27px;color:var(--muted);margin-top:12px;line-height:1.4;font-weight:600}
.hl{color:var(--value)}
.ok{color:var(--win)}
"""
pages = {
 '01-cover.png': f'''<div class="card dark">{brand}
<div class="kicker">데이터로 보는 경마 · 마체중</div>
<h1>무거운 말이<br>더 잘 이길까?</h1>
<div class="sub">2023~2026년 출주 99,040건을<br>25kg 구간으로 나눠 봤습니다</div>
<div class="foot">서울(과천) · 부산경남 · 제주 · 한국마사회 공개 자료</div></div>''',
 '04-summary.png': f'''<div class="card">{brand}
<div class="kicker">세 줄 요약</div>
<h2>무게는 진짜 효과가 있다.<br><span class="hl">그런데 배당이 이미 안다.</span></h2>
<div class="row">
<div class="box"><div class="n">0.4~0.7<small style="font-size:34px">배</small></div><div class="l">가장 가벼운 구간의<br>우승 기대 대비</div></div>
<div class="box"><div class="n">×1.1</div><div class="l">같은 조건에서<br>10kg 무거우면</div></div>
<div class="box"><div class="n ok">×1.0</div><div class="l">배당까지 넣으면<br>효과 사라짐</div></div>
</div>
<div class="foot">2023.01~2026.11 서울·부경·제주 · 같은 경주 비교와 조건부 로짓 모형 · 과거 결과가 앞으로를 보장하지 않습니다</div></div>''',
}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1080, 'height': 1080})
    for fn, body in pages.items():
        pg.set_content(f'<html><head><style>{CSS}{X}</style></head><body>{body}</body></html>')
        pg.wait_for_timeout(600)
        pg.screenshot(path=os.path.join(OUT, fn))
    b.close()
