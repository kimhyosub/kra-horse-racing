"""카드뉴스: 선행마가 많으면 추입마가 유리할까? (전개 분석) — 1080×1350 6장

  python3 marketing/pace_cards.py  → marketing/out/pace/01.png ...
CSS 는 cards.py 것을 그대로 쓴다.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, 'cards.py'), encoding='utf-8').read()
CSS = re.search(r'CSS = """(.*?)"""', SRC, re.S).group(1)
FOOT = re.search(r"FOOT = '(.*?)'", SRC).group(1)
LOGO = open(os.path.join(HERE, '..', 'kra-web', 'src', 'main', 'resources', 'static', 'logo.svg'), encoding='utf-8').read()
OUT = os.path.join(HERE, 'out', 'pace')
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




def bars(rows, mx):
    return '<div class="hb">' + ''.join(
        f'<div><span><b>{a}</b><small>{b}</small></span><i class="{"hi" if hi else ""}" style="width:{int(100 * v / mx)}%"></i><span class="v">{v:.1f}%</span></div>'
        for a, b, v, hi in rows) + '</div>'


SRCN = '한국마사회 공개 자료 · 2023.01~2026.11 서울·제주·부경 7,885경주, 출주 81,344건'
S = []
S.append(f'''<div class="card dark">{brand()}{page(1)}
<div class="kicker">가치마 데이터 분석 · 전개</div>
<h1>선행마가 많으면<br>추입마가 유리할까?</h1>
<div class="sub">"앞에서 다투다 지치면 뒤에서 온 말이 이긴다" — 8만 출주로 확인해 봤습니다</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(2)}
<div class="kicker">① 전개 유형별 승률</div>
<h2>앞에 서는 말이<br>2.5배 더 자주 이깁니다</h2>
{bars([('선행', '초반 1~2위', 14.7, True), ('선입', '초반 3~5위', 11.4, False), ('중단', '초반 5~7위', 8.2, False), ('추입', '초반 8위 이후', 5.8, False)], 16)}
<div class="sub" style="font-size:28px;margin-top:28px">전개 유형은 그 경주 전 최근 4경주의 초반 위치 평균으로 정했습니다. 경주 전에 알 수 있는 정보만 썼습니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(3)}
<div class="kicker">② 같은 경주 선행마 수에 따라</div>
<h2>혼자 앞에 서는 말이<br>가장 유리합니다</h2>
{bars([('1마리', '혼자 앞에', 17.6, True), ('2마리', '', 15.0, False), ('3마리 이상', '앞 경쟁', 12.9, False)], 20)}
<div class="tip">선행마의 승률 — 앞에서 경쟁하는 말이 늘수록 서로 깎아 먹습니다. 여기까지는 통념 그대로입니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(4)}
<div class="kicker">③ 그럼 추입마는?</div>
<h2>선행마가 많아도<br>추입마는 그대로입니다</h2>
{bars([('선행마 0', '', 6.1, False), ('선행마 1', '', 5.5, False), ('선행마 2', '', 5.7, False), ('선행마 3+', '앞 경쟁', 5.6, True)], 16)}
<div class="tip">추입마의 승률. 앞이 지쳐도 우승은 대부분 <b>선입마나 덜 지친 선행마</b>가 가져갑니다. 맨 뒤에서 오는 말까지는 잘 오지 않습니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(5)}
<div class="kicker">④ 그런데 배당은 이미 알고 있다</div>
<h2>알고 사도<br>이득은 없습니다</h2>
<div class="vs" style="grid-template-columns:1.4fr 1fr 1fr">
<div class="h">유형</div><div class="h r">배당 대비</div><div class="h r">단승 회수율</div>
<div class="k">선행</div><div class="r">1.01</div><div class="r">79%</div>
<div class="k">선입</div><div class="r">1.03</div><div class="r">76%</div>
<div class="k">중단</div><div class="r">0.97</div><div class="r">74%</div>
<div class="k">추입</div><div class="r">0.96</div><div class="r">70%</div>
</div>
<div class="sub" style="font-size:28px">배당 대비 1.00 = 사람들이 매긴 확률대로 이김. 선두를 경주 전 정보로 예측해도(적중 41%) 그 말 역시 배당대로였습니다.</div>
<div class="foot">배당 대비 = 실제 우승 ÷ 배당이 매긴 확률의 합. 회수율 = 모두 단승으로 샀을 때 돌려받는 비율.</div></div>''')

S.append(f'''<div class="card dark">{brand()}{page(6)}
<div class="kicker">가치마 경주 화면</div>
<h2 style="color:#fff">전개는 이제<br>경주마다 보여 드립니다</h2>
<div style="margin-top:36px"><span class="pill">선두 후보와 확률</span><span class="pill">선행형 말 수</span><span class="pill">말 비교 '선두 확률'</span></div>
<div class="sub">이득을 주는 정보는 아니지만, 경주가 어떻게 흘러갈지 읽는 데 씁니다.</div>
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
