"""주간 총평 글 머리 그림 (1650×630): 왼쪽 날짜별 1위 우승·예상·인기 1위, 오른쪽 ★ 손익
  python3 marketing/week_img.py marketing/week-1206.json kra-web/src/main/resources/static/guide-img/week-1206.png
"""
import json, sys, html
from playwright.sync_api import sync_playwright
D = json.load(open(sys.argv[1], encoding='utf-8')); OUT = sys.argv[2]; e = html.escape
mx = max(max(d['act'], d['exp'], d['fav']) for d in D['days'])
h = lambda v: max(6, int(300 * v / mx))
cols = ''.join(f'''<div class="col"><div class="pair">
<div class="b" style="height:{h(d['act'])}px;background:#2f5bd3"><span>{d['act']}</span></div>
<div class="b" style="height:{h(d['exp'])}px;background:#b9c8f2"><span>{d['exp']:g}</span></div>
<div class="b" style="height:{h(d['fav'])}px;background:#a3abbd"><span>{d['fav']}</span></div></div>
<div class="lab">{e(d['label']).replace(chr(10), '<br>')}</div></div>''' for d in D['days'])
s = D['star']; pm = max(abs(x['pnl']) for x in s['days']) or 1
rows = ''.join(f'''<div class="row"><span class="dl">{e(x['label'])}</span><div class="track">
<div class="bar {'pos' if x['pnl'] >= 0 else 'neg'}" style="width:{max(2, int(46 * abs(x['pnl']) / pm))}%"></div></div>
<b class="{'pos' if x['pnl'] >= 0 else 'neg'}">{x['pnl']:+,}원</b><small>★ {x['n']}건 · 적중 {x['hit']}</small></div>''' for x in s['days'])
w = D['week']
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
.row{{display:grid;grid-template-columns:90px 1fr 150px;align-items:center;gap:14px;margin-top:26px}} .row small{{grid-column:2/4;font-size:18px;color:#5b6478;margin-top:-18px}}
.dl{{font-size:21px;font-weight:700;color:#5b6478}} .track{{height:34px;position:relative}} .bar{{height:34px;border-radius:8px}}
b{{font-size:26px;font-weight:850;text-align:right}} .pos{{color:#2e9d6a}} .bar.pos{{background:#2e9d6a}} .neg{{color:#c0392b}} .bar.neg{{background:#c0392b}}
.note{{margin-top:auto;font-size:17px;color:#5b6478;line-height:1.45}}
</style></head><body>
<div class="p" style="flex:1.25"><div class="k">가치마 1위 말 · {e(D['period'])}</div><div class="t">{w['act']}승<small>모델 예상 {w['exp']:g}승</small></div>
<div class="bars">{cols}</div>
<div class="lg"><span><i style="background:#2f5bd3"></i>가치마 1위 우승</span><span><i style="background:#b9c8f2"></i>모델 예상</span><span><i style="background:#a3abbd"></i>인기 1위 우승</span></div></div>
<div class="p"><div class="k">★ 가치마 · 공식 모의 장부</div><div class="t {'pos' if s['pnl'] >= 0 else 'neg'}">{s['pnl']:+,}원<small>{s['n']}건 중 {s['hit']}건 적중 · 1,000원씩</small></div>
{rows}<div class="note">{e(s['note'])}</div></div>
</body></html>"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1650, 'height': 630})
    pg.set_content(H, wait_until='networkidle'); pg.wait_for_timeout(300); pg.screenshot(path=OUT); b.close()
print(OUT)
