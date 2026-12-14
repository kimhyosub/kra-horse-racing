"""카드뉴스: 다른 거리 기록을 오늘 거리로 — 가치마 '오늘 거리 환산' 설명 — 1080×1350 6장

  python marketing/conv_cards.py  → marketing/out/dist-conv/01.png ...
CSS 는 cards.py 것을 그대로 쓴다. 숫자 근거: kra-analysis/dist_convert.py (2023.01~2026.11, 97,913출주),
예시는 2026.12.11 부경 8R(1800m) 말 비교 화면.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, 'cards.py'), encoding='utf-8').read()
CSS = re.search(r'CSS = """(.*?)"""', SRC, re.S).group(1)
FOOT = re.search(r"FOOT = '(.*?)'", SRC).group(1)
LOGO = open(os.path.join(HERE, '..', 'kra-web', 'src', 'main', 'resources', 'static', 'logo.svg'), encoding='utf-8').read()
OUT = os.path.join(HERE, 'out', 'dist-conv')
os.makedirs(OUT, exist_ok=True)
N = 6
X = """
.hb{display:flex;flex-direction:column;gap:16px;margin-top:36px}
.hb>div{display:grid;grid-template-columns:250px 1fr 150px;align-items:center;gap:20px;background:var(--paper);border-radius:22px;padding:20px 28px}
.hb b{font-size:32px;font-weight:850}
.hb small{display:block;font-size:22px;color:var(--muted);font-weight:600;margin-top:2px}
.hb i{display:block;height:30px;border-radius:15px;background:#c9d3e6}
.hb i.hi{background:var(--model)}
.hb span.v{text-align:right;font-size:36px;font-weight:850;letter-spacing:-1px}
.ex{display:flex;gap:22px;margin-top:38px}
.ex>div{flex:1;background:var(--paper);border-radius:28px;padding:30px 30px}
.ex .n{font-size:30px;font-weight:850}
.ex .n small{display:block;font-size:22px;color:var(--muted);font-weight:600;margin-top:4px}
.ex dl{margin:20px 0 0;display:grid;grid-template-columns:auto 1fr;gap:10px 14px;font-size:25px}
.ex dt{color:var(--muted);font-weight:600}
.ex dd{margin:0;text-align:right;font-weight:800}
.ex .big{margin-top:22px;padding-top:18px;border-top:2px solid var(--bg);font-size:24px;letter-spacing:0;color:var(--muted);font-weight:700}
.ex .big b{display:block;font-size:52px;color:var(--model);letter-spacing:-1px;font-weight:850}
.steps{display:flex;flex-direction:column;gap:16px;margin-top:34px}
.steps>div{background:var(--paper);border-radius:22px;padding:22px 28px;display:grid;grid-template-columns:64px 1fr;gap:20px;align-items:start}
.steps em{font-style:normal;width:56px;height:56px;border-radius:50%;background:var(--model);color:#fff;font-size:28px;font-weight:850;display:flex;align-items:center;justify-content:center}
.steps b{font-size:31px;font-weight:850;display:block}
.steps span{font-size:25px;color:var(--muted);display:block;margin-top:6px;line-height:1.45}
.tip{margin-top:30px;background:var(--board);color:#eef1f8;border-radius:24px;padding:28px 32px;font-size:29px;line-height:1.5;font-weight:600}
.tip b{color:#9cc0ff}
"""


def brand(): return f'<div class="brand">{LOGO}<span>가치마</span></div>'
def page(i): return f'<div class="page">{i} / {N}</div>'


def bars(rows, mx, unit, base=0):
    return '<div class="hb">' + ''.join(
        f'<div><span><b>{a}</b><small>{b}</small></span><i class="{"hi" if hi else ""}" style="width:{int(100 * (v - base) / (mx - base))}%"></i><span class="v">{t}{unit}</span></div>'
        for a, b, v, t, hi in rows) + '</div>'


SRCN = '한국마사회 공개 자료 · 2023.01~2026.11 서울·제주·부경 출주 97,913건으로 검증'
S = []
S.append(f'''<div class="card dark">{brand()}{page(1)}
<div class="kicker">가치마 데이터 분석 · 거리 환산</div>
<h1>1600m 기록으로<br>1800m를 비교하려면?</h1>
<div class="sub">직전 경주 거리가 말마다 다를 때, 기록을 오늘 거리로 맞춰 보는 방법</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(2)}
<div class="kicker">① 단순 비례로는 안 되는 이유</div>
<h2>거리가 길수록<br>1m가 더 느려집니다</h2>
{bars([('1000m', '서울 기준 기록 63.1초', 63.1, '63.1', False), ('1400m', '89.0초', 63.6, '63.6', False), ('1600m', '102.7초', 64.2, '64.2', False), ('1800m', '119.2초', 66.2, '66.2', True)], 66.6, '초', base=62)}
<div class="sub" style="font-size:28px;margin-top:28px">1,000m 당 걸린 시간 (서울, 거리별 중간 기록 · 막대는 62초부터). 1600m 기록에 1800/1600을 곱하면 긴 거리에서 지치는 몫이 빠져 너무 빠르게 나옵니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(3)}
<div class="kicker">② 가치마 환산은 이렇게</div>
<h2>세 가지를<br>맞춰서 바꿉니다</h2>
<div class="steps">
<div><em>1</em><p><b>거리별 기준 기록 비율</b><span>그 경마장 1600m와 1800m의 중간 기록 비율로 바꿈 (최근 3년)</span></p></div>
<div><em>2</em><p><b>그날 주로 빠르기</b><span>그날 같은 경마장 전체 기록이 평소보다 빨랐는지·느렸는지 빼고 계산</span></p></div>
<div><em>3</em><p><b>거리 바꿈 보정</b><span>거리를 늘린 말은 실제로 환산보다 조금 더 느렸던 경향을 반영</span></p></div>
</div>
<div class="tip">1년 안에 오늘 거리를 뛴 적이 있으면 그 기록을 <b>35%</b> 섞고, 직전이 같은 거리·같은 경마장이면 <b>그 기록 그대로</b> 씁니다.</div>
<div class="foot">{SRCN}</div></div>''')

S.append(f'''<div class="card">{brand()}{page(4)}
<div class="kicker">③ 예시 · 12월 11일 부경 8R 1800m</div>
<h2>직전 기록이 느린 말이<br>환산에서 앞선 이유</h2>
<div class="ex">
<div><div class="n">10번 슈펙스니케<small>직전 10/23 부경 1600m</small></div>
<dl><dt>기록</dt><dd>1:41.4</dd><dt>그날 주로</dt><dd>0.9% 느림</dd><dt>함수율</dt><dd>9~10%</dd></dl>
<div class="big">1800m 환산<b>1:56.1</b></div></div>
<div><div class="n">8번 용비샤크<small>직전 11/6 부경 1600m</small></div>
<dl><dt>기록</dt><dd>1:40.2</dd><dt>그날 주로</dt><dd>1.1% 빠름</dd><dt>함수율</dt><dd>16~17%</dd></dl>
<div class="big">1800m 환산<b>1:57.0</b></div></div>
</div>
<div class="sub" style="font-size:27px">11/6은 젖은 주로로 그날 경주 대부분이 평소보다 빨랐습니다. 그 몫을 빼면 10번이 조금 앞섭니다.</div>
<div class="foot">예시는 가치마 말 비교 화면 값. 경주 결과와 무관한 설명용입니다.</div></div>''')

S.append(f'''<div class="card">{brand()}{page(5)}
<div class="kicker">④ 얼마나 맞나</div>
<h2>다음 경주 기록과의<br>평균 오차 (짧을수록 정확)</h2>
{bars([('단순 비례', '기록 × 거리 비율', 2.33, '2.3', False), ('기준 기록 비율', '①만', 1.79, '1.8', False), ('가치마 환산', '①②③ + 35% 섞기', 1.3, '약 1.3', True), ('같은 거리 직전', '참고: 기록 그대로', 1.43, '1.4', False)], 2.5, '초')}
<div class="sub" style="font-size:27px;margin-top:26px">직전과 거리가 달랐던 말의 다음 경주 기록을 맞혀 본 결과. 다른 거리 기록도 같은 거리 직전 기록만큼은 쓸 수 있게 됐습니다.</div>
<div class="foot">{SRCN} · 앞 기간으로 기준을 만들고 뒤 기간으로 평가</div></div>''')

S.append(f'''<div class="card dark">{brand()}{page(6)}
<div class="kicker">가치마 말 비교 화면</div>
<h2 style="color:#fff">'오늘 거리 환산' 칸<br>이렇게 읽으세요</h2>
<div style="margin-top:36px"><span class="pill">1초 안팎 차이는 비슷한 수준</span><span class="pill">머리글 눌러 빠른 순 정렬</span><span class="pill">'추정' 표시 = 가치마 계산</span></div>
<div class="sub">기록은 출전마를 견주는 재료 중 하나입니다. 빠른 환산이 우승을 뜻하지는 않습니다.</div>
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
