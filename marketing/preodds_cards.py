"""카드뉴스: 전날 예상 + 과거 배당 시험 — 1080×1350 6장

  python3 marketing/preodds_cards.py  → marketing/out/pre-odds/01.png ...
CSS 는 cards.py 것을 그대로 쓴다.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, 'cards.py'), encoding='utf-8').read()
CSS = re.search(r'CSS = """(.*?)"""', SRC, re.S).group(1)
FOOT = re.search(r"FOOT = '(.*?)'", SRC).group(1)
LOGO = open(os.path.join(HERE, '..', 'kra-web', 'src', 'main', 'resources', 'static', 'logo.svg'), encoding='utf-8').read()
OUT = os.path.join(HERE, 'out', 'pre-odds')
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


SRCN = '가치마 과거 기록 · 서울·제주·부경 9,677경주 중 2025.7 이후 3,536경주로 검증'
S = []
S.append(f'''<div class="card dark">{brand()}{page(1)}
<div class="kicker">가치마 데이터 기록 · 시험</div>
<h1>지난 경주에서<br>인기였던 말,<br>다음에도 더 잘 뛸까?</h1>
<div class="sub">전날 예상에 과거 배당을 넣어 3,536경주로 확인했습니다</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(2)}
<div class="kicker">① 무엇을 더 넣었나</div>
<h2>확정 단승 배당으로<br>'지난 인기'를 만들었습니다</h2>
<div class="two"><div><b>직전 경주</b><em>넣은 것</em><span>바로 전 경주에서 그 말이 얼마나 인기였나</span></div>
<div><b>최근 3경주</b><em>넣은 것</em><span>최근 세 경주 인기의 평균</span></div></div>
<div class="tip">이번 경주의 배당은 <b>쓰지 않았습니다.</b> 전날 저녁에도 알 수 있는 정보만 넣었습니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(3)}
<div class="kicker">② 시험 방법</div>
<h2>처음 보는 경주로만<br>비교했습니다</h2>
<div class="path"><div class="step"><small>계산 방식 정하기</small><b>6,141</b><small>경주 · ~2025.6</small></div>
<div class="step"><small>새로 맞혀 보기</small><b>3,536</b><small>경주 · 2025.7~</small></div></div>
<div class="tip">이미 아는 결과에 맞춘 숫자가 아니라, <b>정한 뒤에 본 적 없는 경주</b>의 결과입니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(4)}
<div class="kicker">③ 결과</div>
<h2>순위 맞히기는<br>그대로였습니다</h2>
{table(['항목', '지금', '더하면'], [['1위가 우승', '29.6%', '29.2%'], ['1위가 3착 안', '59.5%', '59.8%'], ['상위 3두 중 3착 안(평균)', '1.51마리', '1.51마리'], ['상위 5두 안에 우승마', '81.0%', '81.2%']], '1.7fr 1fr 1fr')}
<div class="tip">차이는 모두 <b>0.5%포인트 안팎</b>. 우연으로도 나오는 폭입니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(5)}
<div class="kicker">④ 나눠 봐도</div>
<h2>어디서도 나아지지<br>않았습니다</h2>
{table(['1위 우승', '지금', '더하면'], [['서울 1,507경주', '30.4%', '30.0%'], ['제주 1,016경주', '28.9%', '28.7%'], ['부경 1,013경주', '28.9%', '28.4%'], ['검증 앞 절반', '29.8%', '29.7%'], ['검증 뒤 절반', '29.3%', '28.6%']], '1.5fr 1fr 1fr')}
<div class="tip">확률 숫자는 아주 조금 정확해졌지만, 그 정보는 <b>이미 다른 요인에 담겨 있었습니다.</b></div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card dark">{brand()}{page(6)}
<div class="kicker">정리</div>
<h2 style="color:#fff">전날 예상은<br>지금 그대로 둡니다</h2>
<div class="sub">더 잘 맞을 것 같다는 생각이 숫자로는 확인되지 않았습니다. 가치마는 이런 결과도 같은 무게로 기록합니다.</div>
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
