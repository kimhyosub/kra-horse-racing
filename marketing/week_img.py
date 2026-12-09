"""주간 총평 글 머리 그림 (1650×630): 왼쪽 날짜별 당일 1위 우승·모델 예상·배당 1위, 오른쪽 ★ 적중 (원 단위 손익은 쓰지 않는다)
  python3 marketing/week_img.py marketing/week-1206.json kra-web/src/main/resources/static/guide-img/week-1206.png
  star.days[].pnl 은 1,000원씩 걸었을 때 손익(원). 그림에는 회수율로만 바꿔 쓴다: (pnl + n×1000) / (n×1000)
  days[].fav(배당 1위 우승)가 없으면 그 막대는 뺀다.
"""
import json, sys, html
from playwright.sync_api import sync_playwright
D = json.load(open(sys.argv[1], encoding='utf-8')); OUT = sys.argv[2]; e = html.escape
hasfav = all('fav' in d for d in D['days'])
mx = max(max(d['act'], d['exp'], d.get('fav', 0)) for d in D['days'])
h = lambda v: max(6, int(260 * v / mx))
cols = ''.join(f'''<div class="col"><div class="pair">
<div class="b" style="height:{h(d['act'])}px;background:#2f5bd3"><span>{d['act']}</span></div>
<div class="b" style="height:{h(d['exp'])}px;background:#b9c8f2"><span>{d['exp']:g}</span></div>
{f'<div class="b" style="height:{h(d["fav"])}px;background:#a3abbd"><span>{d["fav"]}</span></div>' if hasfav else ''}</div>
<div class="lab">{e(d['label']).replace(chr(10), '<br>')}</div></div>''' for d in D['days'])
s = D['star']
roi = lambda x: round(100 * (x['pnl'] + 1000 * x['n']) / (1000 * x['n'])) if x['n'] else None
dots = lambda x: ''.join('<i class="hit"></i>' if k < x['hit'] else '<i></i>' for k in range(x['n']))
rows = ''.join(f'''<div class="row"><span class="dl">{e(x['label'])}</span><div class="dots">{dots(x)}</div>
<b>{x['hit']}<small>/{x['n']}건</small></b></div>''' for x in s['days'])
w = D['week']; R = roi(s)
H = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1650px;height:630px;background:#eceff4;font-family:Pretendard,'Noto Sans CJK KR',sans-serif;color:#131a2e;display:flex;gap:30px;padding:40px;font-feature-settings:'tnum'}}
.p{{background:#fff;border-radius:24px;padding:32px 36px;flex:1;display:flex;flex-direction:column}}
.k{{font-size:22px;font-weight:700;color:#2f5bd3}} .t{{font-size:40px;font-weight:850;letter-spacing:-1px;margin-top:6px}} .t small{{font-size:24px;color:#5b6478;font-weight:700;margin-left:8px}}
.bars{{display:flex;gap:40px;align-items:flex-end;flex:1;margin-top:10px;justify-content:center}}
.col{{display:flex;flex-direction:column;align-items:center}} .pair{{display:flex;gap:8px;align-items:flex-end;height:310px}}
.b{{width:58px;border-radius:8px 8px 0 0;position:relative}} .b span{{position:absolute;top:-30px;left:0;right:0;text-align:center;font-size:21px;font-weight:800}}
.lab{{font-size:18px;color:#5b6478;text-align:center;margin-top:10px;line-height:1.3;font-weight:600}}
.lg{{display:flex;gap:20px;font-size:17px;color:#5b6478;margin-top:12px}} .lg i{{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:6px;vertical-align:-1px}}
.row{{display:grid;grid-template-columns:100px 1fr 110px;align-items:center;gap:14px;margin-top:30px}}
.dl{{font-size:21px;font-weight:700;color:#5b6478}} .dots{{display:flex;flex-wrap:wrap;gap:8px}}
.dots i{{width:26px;height:26px;border-radius:50%;border:3px solid #c9cfdb;display:block}} .dots i.hit{{background:#e3a21a;border-color:#e3a21a}}
.row b{{font-size:30px;font-weight:850;text-align:right}} .row b small{{font-size:19px;color:#5b6478;font-weight:700;margin-left:2px}}
.note{{margin-top:auto;font-size:17px;color:#5b6478;line-height:1.45}}
</style></head><body>
<div class="p" style="flex:1.25"><div class="k">당일 1위 말 · {e(D['period'])}</div><div class="t">{w['act']}승<small>모델 예상 {w['exp']:g}승</small></div>
<div class="bars">{cols}</div>
<div class="lg"><span><i style="background:#2f5bd3"></i>당일 1위 우승</span><span><i style="background:#b9c8f2"></i>모델 예상</span>{'<span><i style="background:#a3abbd"></i>배당 1위 우승</span>' if hasfav else ''}</div></div>
<div class="p"><div class="k">★ 가치마 · {e(s.get('basis', '공식 모의 장부'))}</div><div class="t">{s['hit']}건 적중<small>{s['n']}건 중 · 이번 주 회수율 {R}%</small></div>
{rows}<div class="note">{e(s['note'])}</div></div>
</body></html>"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1650, 'height': 630})
    pg.set_content(H, wait_until='networkidle'); pg.wait_for_timeout(300); pg.screenshot(path=OUT); b.close()
print(OUT)
