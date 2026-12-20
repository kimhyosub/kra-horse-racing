"""카드뉴스: 마감 직전 배당 흐름 중간 기록 — 1080×1350 6장

  python3 marketing/flow_cards.py  → marketing/out/odds-flow/01.png ...
CSS 는 cards.py 것을 그대로 쓴다.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, 'cards.py'), encoding='utf-8').read()
CSS = re.search(r'CSS = """(.*?)"""', SRC, re.S).group(1)
FOOT = re.search(r"FOOT = '(.*?)'", SRC).group(1)
LOGO = open(os.path.join(HERE, '..', 'kra-web', 'src', 'main', 'resources', 'static', 'logo.svg'), encoding='utf-8').read()
OUT = os.path.join(HERE, 'out', 'odds-flow')
os.makedirs(OUT, exist_ok=True)
N = 6
X = """
.hb{display:flex;flex-direction:column;gap:16px;margin-top:36px}
.hb>div{display:grid;grid-template-columns:200px 1fr 150px;align-items:center;gap:20px;background:var(--paper);border-radius:22px;padding:20px 28px}
.hb b{font-size:34px;font-weight:850}
.hb small{display:block;font-size:22px;color:var(--muted);font-weight:600;margin-top:2px}
.hb i{display:block;height:30px;border-radius:15px;background:var(--model)}
.hb i.hi{background:var(--value)}
.hb span.v{text-align:right;font-size:38px;font-weight:850;letter-spacing:-1px}

.vs{display:grid;grid-template-columns:1.1fr 1fr 1fr;margin-top:44px;background:var(--paper);border-radius:28px;overflow:hidden}
.vs div{padding:24px 26px;border-bottom:2px solid var(--bg);font-size:30px;font-weight:700}
.vs .h{font-size:34px;font-weight:850;background:#f6f7fa}
.vs .k{color:var(--muted);font-size:26px;font-weight:700;display:flex;align-items:center}
.vs .g{background:var(--value-soft)}
.vs .r{text-align:right}
.two{display:flex;gap:24px;margin-top:40px}
.two>div{flex:1;background:var(--paper);border-radius:28px;padding:34px 32px}
.two b{display:block;font-size:44px;font-weight:850;letter-spacing:-1px}
.two em{display:block;font-style:normal;font-size:26px;color:var(--model);font-weight:800;margin-top:6px}
.two span{display:block;font-size:27px;color:var(--muted);margin-top:16px;line-height:1.5}
.tip{margin-top:30px;background:var(--board);color:#eef1f8;border-radius:24px;padding:28px 32px;font-size:30px;line-height:1.5;font-weight:600}
.tip b{color:var(--value)}
.wt{display:flex;flex-direction:column;gap:14px;margin-top:34px}
.wt div{display:grid;grid-template-columns:250px 1fr 170px;align-items:center;gap:20px;background:var(--paper);border-radius:22px;padding:16px 28px;font-size:30px;font-weight:700}
.wt i{display:block;height:26px;border-radius:13px;background:var(--model)}
.wt i.f{background:var(--value)}
.wt small{color:var(--muted);font-size:24px;display:block;font-weight:600}
.lv{display:flex;flex-direction:column;gap:16px;margin-top:34px}
.lv>div{background:var(--paper);border-radius:22px;padding:22px 28px;display:grid;grid-template-columns:190px 1fr;gap:24px;align-items:center}
.lv em{font-style:normal;font-size:26px;font-weight:850;border-radius:999px;padding:8px 0;text-align:center;border:2px solid var(--line);color:var(--muted)}
.lv>.w em{background:var(--value-soft);border-color:var(--value);color:#5a3f00}
.lv>.a em{background:var(--ink);border-color:var(--ink);color:#fff}
.lv b{font-size:31px;font-weight:800;display:block}
.lv span{font-size:25px;color:var(--muted);display:block;margin-top:4px}
"""


def brand(): return f'<div class="brand">{LOGO}<span>가치마</span></div>'
def page(i): return f'<div class="page">{i} / {N}</div>'


def table(cols, rows, widths='1.5fr 1fr 1fr', gold=()):
    h = ''.join(f'<div class="h{" r" if i else ""}">{c}</div>' for i, c in enumerate(cols))
    r = ''
    for n, row in enumerate(rows):
        g = ' g' if n in gold else ''
        r += f'<div class="k{g}">{row[0]}</div>' + ''.join(f'<div class="r{g}">{v}</div>' for v in row[1:])
    return f'<div class="vs" style="grid-template-columns:{widths}">{h}{r}</div>'


SRCN = '가치마 직접 수집 배당 사진 · 2026.11.20~12.20 서울·부경·제주 190경주, 1,971두'
S = []
S.append(f'''<div class="card dark">{brand()}{page(1)}
<div class="kicker">가치마 데이터 기록 · 배당 흐름</div>
<h1>마감 직전<br>배당이 내린 말,<br>더 입상할까?</h1>
<div class="sub">출발 15·10·5분 전 배당을 모아 190경주로 확인한 중간 기록</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(2)}
<div class="kicker">① 마지막 사진 뒤에도</div>
<h2>막판 돈은<br>2~3위로 몰립니다</h2>
{table(['마지막 인기', '확정/마지막 배당'], [['1위', '1.00'], ['2~3위', '0.92'], ['4~6위', '1.02'], ['7위 이하', '1.31']], '1.4fr 1fr', gold=(1,))}
<div class="tip">중앙값 기준. 1보다 작으면 배당이 더 내렸다는 뜻입니다. 인기 순위의 영향이 <b>흐름보다 훨씬 큽니다.</b></div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(3)}
<div class="kicker">② 많이 내린 말</div>
<h2>크게 내려도<br>3착 안은 그대로</h2>
{table(['마지막까지', '실제 3착 안', '배당이 말한 확률'], [['25%↓ 714두', '28.4%', '29.1%'], ['40%↓ 487두', '28.1%', '28.8%'], ['50%↓ 366두', '27.3%', '28.4%']], '1.3fr 1fr 1.2fr')}
<div class="tip">폭을 키워도 차이가 없었고, 인기마·비인기마로 나눠도 <b>우연 범위 안</b>이었습니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(4)}
<div class="kicker">③ 급히 오른 말</div>
<h2>외면받아도<br>예상 범위 안</h2>
{table(['구분', '실제', '예상'], [['33%↑ 오름 · 452두 1착', '43회', '34.1회 ±10.7'], ['막판 10→5분 급등 · 221두 1착', '15회', '14.0회'], ['처음 1위가 오름 · 87두 3착 안', '52.9%', '47.8% ±10.3']], '1.8fr 0.8fr 1.2fr')}
<div class="tip">예상은 마지막 배당이 말해 주는 확률입니다. 흐름이 <b>더 알려 주는 것</b>은 아직 보이지 않습니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(5)}
<div class="kicker">④ 일찍 vs 늦게</div>
<h2>언제 내렸는지도<br>차이를 못 찾았습니다</h2>
{table(['흐름', '실제 3착 안', '예상'], [['일찍 내림 256두', '23.8%', '24.9%'], ['늦게 내림 129두', '38.8%', '34.1% ±7.6'], ['계속 내림 271두', '29.2%', '30.0%']], '1.4fr 1fr 1fr')}
<div class="tip">조건을 잘게 나눠 약 70칸을 봤습니다. 이 정도면 <b>우연히 좋아 보이는 칸</b>이 나옵니다. 앞뒤 기간 모두 같은 방향인 칸만 믿기로 했습니다.</div>
<div class="foot">{SRCN} · 15·10·5분 사진이 모두 있는 113경주</div></div>''')

S.append(f'''<div class="card dark">{brand()}{page(6)}
<div class="kicker">정리</div>
<h2 style="color:#fff">마지막 배당이<br>흐름을 이미 담고 있습니다</h2>
<div class="sub">흐름만으로 시장보다 낫다는 근거는 아직 없습니다. 경주가 두 배쯤 쌓이면 같은 기준으로 다시 확인합니다.</div>
<div class="url">gachima.co.kr</div>
<div class="tg">인스타그램 · 텔레그램 채널 @gachima_kr</div>
<div class="foot">{FOOT}</div></div>''')

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1080, 'height': 1350}, device_scale_factor=1)
    for i, body in enumerate(S, 1):
        pg.set_content(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}{X}</style></head><body>{body}</body></html>', wait_until='networkidle')
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, f'{i:02d}.png'))
    b.close()
print(OUT)
