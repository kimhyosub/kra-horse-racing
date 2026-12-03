"""카드뉴스: 출전표 숫자 읽는 법 (말 비교 화면 소개) — 1080×1350 6장

  python3 marketing/horse_read.py  → marketing/out/horse-read/01.png ...
CSS 는 cards.py 것을 그대로 쓴다.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, 'cards.py'), encoding='utf-8').read()
CSS = re.search(r'CSS = """(.*?)"""', SRC, re.S).group(1)
FOOT = re.search(r"FOOT = '(.*?)'", SRC).group(1)
LOGO = open(os.path.join(HERE, '..', 'kra-web', 'src', 'main', 'resources', 'static', 'logo.svg'), encoding='utf-8').read()
OUT = os.path.join(HERE, 'out', 'horse-read')
os.makedirs(OUT, exist_ok=True)
N = 6
X = """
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


S = []
S.append(f'''<div class="card dark">{brand()}{page(1)}
<div class="kicker">가치마 가이드 · 말 읽는 법</div>
<h1>출전표 숫자,<br>이렇게 읽으세요</h1>
<div class="sub">말 한 마리를 볼 때 확인할 네 가지 — 점수 말고, 한국마사회 공식 기록으로</div>
<div class="foot">{FOOT}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(2)}
<div class="kicker">① 최고 기록보다 최근 착순</div>
<h2>화려한 기록이<br>지금 실력은 아닙니다</h2>
<div class="vs">
<div class="h"></div><div class="h r">태산수</div><div class="h r">명성만리</div>
<div class="k">같은 거리 최고</div><div class="r g">1:47.8<br><small style="font-size:22px;color:#7a5200">9번 뛴 중 최고</small></div><div class="r">1:49.8<br><small style="font-size:22px;color:var(--muted)">3번 뛴 중 최고</small></div>
<div class="k">통산 상금</div><div class="r g">2억 1,556만</div><div class="r">9,729만</div>
<div class="k">나이</div><div class="r">7세</div><div class="r">4세</div>
<div class="k">최근 3경주</div><div class="r">8·7·5착</div><div class="r g">7·3·1착</div>
<div class="k">전날 예상 확률</div><div class="r">2.7%</div><div class="r g">32.6%</div>
</div>
<div class="sub" style="font-size:30px">최고 기록과 상금은 오래, 많이 뛸수록 좋아지는 숫자입니다. 지금 상태는 최근 착순과 '같은 거리 최근 평균'에서 보입니다.</div>
<div class="foot">이번 주말 한 경주(1300m)의 실제 기록입니다. 확률은 가치마 전날 예상 모델 값입니다.</div></div>''')

S.append(f'''<div class="card">{brand()}{page(3)}
<div class="kicker">② 막판 200m와 초반 순위 = 경주 스타일</div>
<h2>앞에서 끄는 말인가,<br>뒤에서 치고 오는 말인가</h2>
<div class="two">
<div><b>선행마</b><em>초반 순위 1~2위</em><span>출발하자마자 앞에 서서 그대로 버티는 말. 막판 200m 기록은 평범한 경우가 많습니다.</span></div>
<div><b>추입마</b><em>초반 8위 이후 · 막판이 빠름</em><span>뒤에 있다가 마지막에 치고 올라오는 말. 앞이 막히거나 페이스가 느리면 못 따라잡습니다.</span></div>
</div>
<div class="tip">출전마 중 <b>선행마가 하나뿐</b>이면 그 말이 편하게 페이스를 조절합니다. <b>선행마가 여럿</b>이면 서로 다투다 지치고, 추입마 차례가 옵니다.</div>
<div class="foot">막판 200m는 최근 4경주의 마지막 200m 평균 기록(초)입니다. 작을수록 빠릅니다.</div></div>''')

rows = [('플러터', '레이팅 50', 57.5, False), ('굿모닝컴', '레이팅 46', 55.5, False), ('레베랑스', '레이팅 43 · 수', 54.0, False), ('이클립스더퀸', '레이팅 42 · 암', 51.0, True)]
lo, hi = 49.0, 58.0
wt = ''.join(f'<div><span>{n}<small>{s}</small></span><i class="{"f" if f else ""}" style="width:{int(100 * (v - lo) / (hi - lo))}%"></i><span style="text-align:right">{v:.1f}kg</span></div>' for n, s, v, f in rows)
S.append(f'''<div class="card">{brand()}{page(4)}
<div class="kicker">③ 레이팅은 부담중량과 같이</div>
<h2>강한 말일수록<br>무거운 짐을 집니다</h2>
<div class="wt">{wt}</div>
<div class="sub" style="font-size:28px;margin-top:20px">레이팅은 마사회가 매기는 능력 점수. 핸디캡 경주에서는 점수가 높을수록 짐이 무거워져 차이가 줄어듭니다. 이 경주는 대략 1점 ≈ 0.5kg.</div>
<div class="tip" style="margin-top:20px;padding:22px 30px"><b>가볍다고 유리한 건 아닙니다.</b> 가벼운 짐은 대개 '약하다고 평가된 말'이라는 뜻 — 무게는 꼭 레이팅과 같이 보세요.</div>
<div class="foot">이번 주말 한 경주의 실제 레이팅과 부담중량입니다.</div></div>''')

S.append(f'''<div class="card">{brand()}{page(5)}
<div class="kicker">④ 진료 기록은 '무엇인지'를 보세요</div>
<h2>한 달 사이 출전마 81%에<br>진료 기록이 있습니다</h2>
<div class="lv">
<div><em>일상 관리</em><div><b>예방접종 · 피로회복 처치 · 정치(이빨 다듬기)</b><span>병명이 있는 기록 중 가장 많은 것들. 걱정할 것 없습니다.</span></div></div>
<div><em>가벼움</em><div><b>교돌상 · 찰과상 · 열창</b><span>달리다 부딪히거나 긁힌 작은 상처</span></div></div>
<div class="w"><em>지켜볼 것</em><div><b>근육통 · 부종 · 감기</b><span>회복 중인지 다음 경주까지 살펴볼 것</span></div></div>
<div class="a"><em>주의</em><div><b>파행 · 골막염 · 건염 · 골절</b><span>다리를 절거나 뼈·힘줄 문제. 경주력에 영향이 클 수 있음</span></div></div>
</div>
<div class="foot">한국마사회 경주마 진료 현황 10/31~12/1, 15,877건. 정도 구분은 병명 풀이이며 수의사 진단이 아닙니다.</div></div>''')

pills = ''.join(f'<span class="pill">{p}</span>' for p in ['최근 5경주 착순', '같은 거리 최고·최근', '막판 200m', '초반 순위', '레이팅·부담중량', '마체중 흐름', '거래가', '진료 기록'])
S.append(f'''<div class="card dark">{brand()}{page(6)}
<div class="kicker">가치마 '말 비교'</div>
<h2 style="color:#fff">이 모든 숫자를<br>경주마다 한 표로</h2>
<div style="margin-top:36px">{pills}</div>
<div class="sub">경주 화면 → 말 비교. 보고 싶은 칸만 골라 볼 수 있습니다.</div>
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
