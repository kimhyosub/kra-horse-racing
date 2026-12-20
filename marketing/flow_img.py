"""배당 흐름 글 그림 3장 (표지 1650×630, 본문 그림 2장 1200×560)
  python3 marketing/flow_img.py  → kra-web/src/main/resources/static/guide-img/flow-cover.png, flow-close.png, flow-drop.png
숫자는 kra-analysis/odds_flow.py 결과 (2026-11-20~12-20, 190경주 1,971두). 원 단위 손익은 쓰지 않는다.
"""
import os
from playwright.sync_api import sync_playwright
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kra-web', 'src', 'main', 'resources', 'static', 'guide-img')
BASE = """@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
*{box-sizing:border-box;margin:0;padding:0}
body{background:#eceff4;font-family:Pretendard,'Noto Sans CJK KR',sans-serif;color:#131a2e;font-feature-settings:'tnum';word-break:keep-all}
.p{background:#fff;border-radius:24px;padding:30px 36px}
.k{font-size:22px;font-weight:700;color:#2f5bd3}.t{font-size:36px;font-weight:850;letter-spacing:-1px;margin-top:6px}
.n{font-size:22px;color:#5b6478;margin-top:10px;font-weight:600}
"""
COVER = BASE + """body{width:1650px;height:630px;background:#131a2e;color:#eef1f8;padding:70px 90px;display:flex;flex-direction:column}
.k{color:#7a9bff;font-size:30px}h1{font-size:92px;line-height:1.15;font-weight:850;letter-spacing:-2.5px;margin-top:16px}
.s{font-size:32px;color:#9aa6c2;margin-top:22px}
.st{display:flex;gap:70px;margin-top:auto}.st b{display:block;font-size:68px;font-weight:900;letter-spacing:-2px}.st span{font-size:24px;color:#9aa6c2;font-weight:600}
"""
cover = """<div class="k">가치마 데이터 기록 · 중간 점검</div><h1>마감 직전 배당 흐름,<br>따라가면 이길까?</h1><div class="s">출발 15·10·5분 전 배당 사진으로 확인했습니다</div>
<div class="st"><div><b>190</b><span>경주</span></div><div><b>1,971</b><span>마리</span></div><div><b>15·10·5분</b><span>출발 전 사진</span></div></div>"""

def close_chart():
    rows = [('1위', 0), ('2~3위', -8), ('4~6위', 2), ('7위 이하', 31)]
    zero, scale = 360, 6.0  # px of zero line from top, px per %
    cols = ''
    for name, v in rows:
        h = abs(v) * scale
        top = zero - h if v >= 0 else zero
        col = '#e3a21a' if v < 0 else '#2f5bd3'
        cols += f'<div style="position:relative;width:210px;height:560px"><div style="position:absolute;left:45px;width:120px;top:{top}px;height:{max(h,3)}px;background:{col};border-radius:8px"></div>' \
                f'<div style="position:absolute;left:0;width:210px;text-align:center;top:{(top-46) if v>=0 else (top+h+6)}px;font-size:34px;font-weight:850">{"+" if v>0 else ""}{v}%</div>' \
                f'<div style="position:absolute;left:0;width:210px;text-align:center;top:490px;font-size:26px;font-weight:700;color:#5b6478">{name}</div></div>'
    return BASE + 'body{width:1200px;height:660px;padding:30px}' + f"""<div class="p" style="height:600px"><div class="k">마지막 사진 이후 확정 배당까지</div><div class="t">막판 돈은 2~3위로 몰리고, 인기 없는 말에서 빠집니다</div>
<div style="position:relative;height:480px;margin-top:-30px"><div style="position:absolute;left:0;right:0;top:{zero-70}px;border-top:2px solid #d6dbe5"></div><div style="display:flex;gap:40px;justify-content:center;margin-top:0px;position:absolute;left:0;right:0;top:-70px">{cols}</div></div>
<div class="n" style="margin-top:-6px">마지막 사진 때의 인기 순위별, 확정 배당이 마지막 사진 때보다 얼마나 변했는지 (중앙값 · 190경주). 파랑=오름, 노랑=내림</div></div>"""

def drop_chart():
    def grp(name, a, b, mx=40):
        return f'<div style="text-align:center"><div style="display:flex;gap:10px;align-items:flex-end;height:260px;justify-content:center">' \
               f'<div style="width:60px;height:{a/mx*260}px;background:#2f5bd3;border-radius:6px 6px 0 0;position:relative"><span style="position:absolute;top:-34px;left:-10px;width:80px;text-align:center;font-weight:850;font-size:24px">{a}</span></div>' \
               f'<div style="width:60px;height:{b/mx*260}px;background:#b9c8f2;border-radius:6px 6px 0 0;position:relative"><span style="position:absolute;top:-34px;left:-10px;width:80px;text-align:center;font-weight:850;font-size:24px">{b}</span></div></div>' \
               f'<div style="font-size:24px;font-weight:700;color:#5b6478;margin-top:10px">{name}</div></div>'
    g = grp('25%↓', 28.4, 29.1) + grp('40%↓', 28.1, 28.8) + grp('50%↓', 27.3, 28.4)
    return BASE + 'body{width:1200px;height:560px;padding:30px;display:flex;gap:28px}' + f"""
<div class="p" style="flex:1.5"><div class="k">크게 내린 말 · 3착 안 비율(%)</div><div class="t" style="font-size:30px">내려도 배당이 말한 확률과 같습니다</div>
<div style="display:flex;gap:34px;justify-content:center;margin-top:50px">{g}</div>
<div class="n" style="margin-top:22px"><b style="color:#2f5bd3">■</b> 실제 &nbsp;<b style="color:#b9c8f2">■</b> 배당이 말한 확률</div></div>
<div class="p" style="flex:1"><div class="k">33% 이상 오른 452마리 · 1착</div><div class="t" style="font-size:30px">오른 말도 예상 범위 안</div>
<div style="display:flex;gap:40px;justify-content:center;align-items:flex-end;height:260px;margin-top:50px">
<div style="width:90px;height:{43/50*260}px;background:#2f5bd3;border-radius:6px 6px 0 0;position:relative"><span style="position:absolute;top:-36px;left:-10px;width:110px;text-align:center;font-weight:850;font-size:28px">43회</span></div>
<div style="width:90px;height:{34.1/50*260}px;background:#b9c8f2;border-radius:6px 6px 0 0;position:relative"><span style="position:absolute;top:-36px;left:-10px;width:110px;text-align:center;font-weight:850;font-size:28px">34.1회</span></div></div>
<div class="n" style="margin-top:22px">실제 43회 · 예상 34.1회 (우연 폭 ±10.7회)</div></div>"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h, html in (('flow-cover', 1650, 630, f'<style>{COVER}</style>{cover}'), ('flow-close', 1200, 660, close_chart()), ('flow-drop', 1200, 560, drop_chart())):
        pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        pg.set_content(f'<!doctype html><html lang="ko"><head><meta charset="utf-8">{"" if name=="flow-cover" else "<style>"}{"" if name=="flow-cover" else ""}</head><body>{html}</body></html>' if name == 'flow-cover' else
                       f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{html.split("<div",1)[0]}</style></head><body><div{html.split("<div",1)[1]}</body></html>', wait_until='networkidle')
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, name + '.png'))
    b.close()
print('ok')
