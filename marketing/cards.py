"""인스타그램 카드뉴스 만들기 (1080×1350, 가치마 색)

  python3 marketing/cards.py marketing/week-1129.json  → marketing/out/week-1129/01.png ...

데이터 JSON 하나로 표지·1위 말·★·이주의 경주·눈에 띈 것·마무리 6장을 만든다.
★ 장은 적중 건수와 회수율만 쓴다 (원 단위 손익·초록/빨강 없음). star.days[].pnl 은 회수율 계산에만 쓴다.
"""
import json, os, sys, html
from playwright.sync_api import sync_playwright

src = sys.argv[1]
D = json.load(open(src, encoding='utf-8'))
out = os.path.join(os.path.dirname(os.path.abspath(src)), 'out', os.path.splitext(os.path.basename(src))[0])
os.makedirs(out, exist_ok=True)
LOGO = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kra-web', 'src', 'main', 'resources', 'static', 'logo.svg'), encoding='utf-8').read()
e = html.escape

CSS = """
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
*{box-sizing:border-box;margin:0;padding:0}
:root{--ink:#131a2e;--muted:#5b6478;--line:#d6dbe5;--bg:#eceff4;--paper:#fff;--model:#2f5bd3;--value:#e3a21a;--value-soft:#fbefd2;--win:#2e9d6a;--lose:#c0392b;--board:#131a2e}
html,body{width:1080px;height:1350px}
body{word-break:keep-all;font-family:Pretendard,'Noto Sans CJK KR',sans-serif;background:var(--bg);color:var(--ink);font-feature-settings:'tnum'}
.card{width:1080px;height:1350px;padding:88px 84px 72px;display:flex;flex-direction:column;position:relative}
.dark{background:var(--board);color:#eef1f8}
.brand{display:flex;align-items:center;gap:14px;font-weight:800;font-size:34px;letter-spacing:-.5px}
.brand svg{width:60px;height:60px;background:#fff;border-radius:16px;padding:4px}
.kicker{margin-top:auto;font-size:30px;font-weight:700;color:var(--model);letter-spacing:.5px}
.dark .kicker{color:#7a9bff}
h1{font-size:96px;line-height:1.12;font-weight:850;letter-spacing:-2.5px;margin-top:18px}
h2{font-size:64px;line-height:1.18;font-weight:850;letter-spacing:-1.6px;margin-top:22px}
.sub{font-size:34px;color:var(--muted);margin-top:26px;line-height:1.45}
.dark .sub{color:#9aa6c2}
.page{position:absolute;right:84px;top:96px;font-size:26px;color:var(--muted);font-weight:700}
.dark .page{color:#8f9ab3}
.foot{margin-top:auto;font-size:22px;color:var(--muted);line-height:1.5;border-top:2px solid var(--line);padding-top:22px}
.dark .foot{color:#8f9ab3;border-color:#2a3550}
.big{font-size:150px;font-weight:900;letter-spacing:-5px;line-height:1}
.big small{font-size:56px;letter-spacing:-1px;font-weight:800;color:var(--muted);margin-left:12px}
.panel{background:var(--paper);border-radius:28px;padding:40px 44px;margin-top:40px}
.bars{display:flex;gap:34px;align-items:flex-end;height:330px;margin-top:20px}
.bcol{flex:1;display:flex;flex-direction:column;align-items:center;gap:10px;height:100%;justify-content:flex-end}
.bpair{display:flex;gap:10px;align-items:flex-end;height:260px}
.b{width:62px;border-radius:12px 12px 4px 4px;position:relative}
.b span{position:absolute;top:-40px;left:50%;transform:translateX(-50%);font-size:28px;font-weight:800;white-space:nowrap}
.blab{font-size:26px;color:var(--muted);font-weight:700;text-align:center;line-height:1.3}
.legend{display:flex;gap:28px;font-size:24px;color:var(--muted);margin-top:22px;font-weight:600}
.legend i{display:inline-block;width:20px;height:20px;border-radius:6px;margin-right:8px;vertical-align:-3px}
.hits{display:grid;gap:18px;margin-top:10px}
.hits div{background:var(--paper);border-radius:24px;padding:26px 30px;display:grid;grid-template-columns:150px 1fr 120px;align-items:center;gap:18px}
.hits small{font-size:28px;color:var(--muted);font-weight:700}
.hits .dots{display:flex;flex-wrap:wrap;gap:10px}
.hits .dots i{width:34px;height:34px;border-radius:50%;border:4px solid #c9cfdb;display:block}
.hits .dots i.hit{background:var(--value);border-color:var(--value)}
.hits b{font-size:44px;font-weight:850;text-align:right}
.hits b em{font-style:normal;font-size:26px;color:var(--muted);font-weight:700}
.path{display:flex;align-items:center;gap:18px;margin-top:36px}
.step{flex:1;background:var(--paper);border-radius:24px;padding:28px 10px;text-align:center}
.step small{display:block;font-size:24px;color:var(--muted);font-weight:700}
.step b{display:block;font-size:64px;font-weight:900;margin-top:6px;letter-spacing:-1px}
.step.win{background:var(--value);color:#1b1400}.step.win small{color:#5a3f00}
.arrow{font-size:44px;color:var(--muted);font-weight:800}
.chip{display:inline-block;background:var(--value-soft);color:#7a5200;font-weight:800;font-size:28px;padding:10px 22px;border-radius:999px;margin-top:28px}
.list{margin-top:40px;display:flex;flex-direction:column;gap:22px}
.item{background:var(--paper);border-radius:24px;padding:30px 34px;display:flex;gap:24px;align-items:flex-start}
.item .n{font-size:30px;font-weight:900;color:var(--model);min-width:40px}
.item b{display:block;font-size:36px;font-weight:850;letter-spacing:-.6px;line-height:1.3}
.item span{display:block;font-size:27px;color:var(--muted);margin-top:8px;line-height:1.45}
.url{font-size:60px;font-weight:900;color:#fff;margin-top:40px;letter-spacing:-1px}
.tg{font-size:34px;color:#9aa6c2;margin-top:14px;font-weight:700}
.pill{display:inline-block;border:2px solid #3a466a;border-radius:999px;padding:12px 26px;font-size:28px;color:#cfd7ea;font-weight:700;margin:8px 10px 0 0}
"""
FOOT = '경마는 결과를 장담할 수 없습니다 · 19세 미만 마권 구매 불가 · 도박 문제 상담 ☎1336<br>가치마는 정보·분석 서비스입니다 (마권 판매·중개 없음)'
N = 6

def page(i): return f'<div class="page">{i} / {N}</div>'

def brand(): return f'<div class="brand">{LOGO}<span>가치마</span></div>'

slides = []
# 1 표지
slides.append(f'''<div class="card dark">{brand()}{page(1)}
<div class="kicker">{e(D["period"])} · 주간 결과</div>
<h1>{e(D["title"]).replace(chr(10), "<br>")}</h1>
<div class="sub">{e(D["subtitle"])}</div>
<div class="foot">{FOOT}</div></div>''')
# 2 1위 말
hasfav = all("fav" in d for d in D["days"])
mx = max(max(d["act"], d["exp"], d.get("fav", 0)) for d in D["days"])
cols = ''
for d in D["days"]:
    h = lambda v: max(8, int(250 * v / mx))
    cols += f'''<div class="bcol"><div class="bpair">
<div class="b" style="height:{h(d["act"])}px;background:var(--model)"><span>{d["act"]}</span></div>
<div class="b" style="height:{h(d["exp"])}px;background:#b9c8f2"><span>{d["exp"]:g}</span></div>
{f'<div class="b" style="height:{h(d["fav"])}px;background:#a3abbd"><span>{d["fav"]}</span></div>' if hasfav else ''}</div>
<div class="blab">{e(d["label"]).replace(chr(10), "<br>")}</div></div>'''
w = D["week"]
slides.append(f'''<div class="card">{brand()}{page(2)}
<div class="kicker">당일 1위 말</div>
<div class="big" style="margin-top:22px">{w["act"]}승<small>/ 예상 {w["exp"]:g}승</small></div>
<div class="sub">{e(w["comment"])}</div>
<div class="panel"><div class="bars">{cols}</div>
<div class="legend"><span><i style="background:var(--model)"></i>당일 1위 우승</span><span><i style="background:#b9c8f2"></i>모델 예상</span>{'<span><i style="background:#a3abbd"></i>배당 1위 우승</span>' if hasfav else ''}</div></div>
<div class="foot">모델이 매긴 1위 확률을 더한 값이 '예상 우승 수'입니다. 실제가 이 근처면 확률대로 맞은 것.</div></div>''')
# 3 ★
s = D["star"]
roi = round(100 * (s["pnl"] + 1000 * s["n"]) / (1000 * s["n"])) if s["n"] else 0
dots = lambda d: ''.join('<i class="hit"></i>' if k < d["hit"] else '<i></i>' for k in range(d["n"]))
cells = ''.join(f'<div><small>{e(d["label"])}</small><span class="dots">{dots(d)}</span><b>{d["hit"]}<em>/{d["n"]}건</em></b></div>' for d in s["days"])
slides.append(f'''<div class="card">{brand()}{page(3)}
<div class="kicker">★ 가치마 · {e(s.get("basis", "공식 모의 장부"))}</div>
<div class="big" style="margin-top:22px">{s["hit"]}<small>/ {s["n"]}건 적중</small></div>
<div class="sub" style="font-size:32px;margin-top:6px">이번 주 회수율 {roi}% · 표본 {s["n"]}건이라 한 주 숫자는 크게 흔들립니다</div>
<div class="hits" style="margin-top:36px">{cells}</div>
<div class="sub" style="font-size:30px">{e(s["note"])}</div>
<div class="foot">★ = 모델 확률 × 배당이 1.1 이상이고 배당 20배 이하인 말. 출발 전 마지막 배당으로 기록하고 확정 배당으로 정산합니다.</div></div>''')
# 4 이주의 경주
r = D["race"]
steps = ''
for i, (k, v) in enumerate(r["path"]):
    if i: steps += '<div class="arrow">→</div>'
    steps += f'<div class="step{" win" if i == len(r["path"]) - 1 else ""}"><small>{e(k)}</small><b>{e(v)}</b></div>'
slides.append(f'''<div class="card">{brand()}{page(4)}
<div class="kicker">이주의 경주 · {e(r["where"])}</div>
<h2>{e(r["horse"])}<br><span style="color:var(--value)">단승 {e(r["odds"])}</span></h2>
<div class="path">{steps}</div>
<div class="chip">{e(r["chip"])}</div>
<div class="sub">{e(r["story"])}</div>
<div class="foot">경주가 끝나면 한국마사회 공식 구간 기록으로 '경주 복기'를 자동으로 씁니다.</div></div>''')
# 5 눈에 띈 것
items = ''.join(f'<div class="item"><div class="n">{i + 1:02d}</div><div><b>{e(t)}</b><span>{e(x)}</span></div></div>' for i, (t, x) in enumerate(D["notes"]))
slides.append(f'''<div class="card">{brand()}{page(5)}
<div class="kicker">이번 주에 눈에 띈 것</div>
<div class="list">{items}</div>
<div class="foot">{FOOT}</div></div>''')
# 6 마무리
pills = ''.join(f'<span class="pill">{e(p)}</span>' for p in D["features"])
slides.append(f'''<div class="card dark">{brand()}{page(6)}
<div class="kicker">데이터로 보는 한국 경마</div>
<h2 style="color:#fff">경주 전 예상을 고정하고<br>결과를 그대로 공개합니다</h2>
<div style="margin-top:36px">{pills}</div>
<div class="url">gachima.co.kr</div>
<div class="tg">인스타그램 · 텔레그램 채널 @gachima_kr</div>
<div class="foot">{FOOT}</div></div>''')

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1080, 'height': 1350}, device_scale_factor=1)
    for i, body in enumerate(slides, 1):
        pg.set_content(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>', wait_until='networkidle')
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(out, f'{i:02d}.png'))
    b.close()
print(out)
