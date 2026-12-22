"""전날 예상 + 과거 배당 시험 글 그림 2장 (표지 1650×630, 경마장별 1200×560)
  python3 marketing/preodds_img.py  → kra-web/src/main/resources/static/guide-img/preodds-cover.png, preodds-meet.png
숫자는 kra-analysis/pre_odds_test.py 결과 (검증 2025-07~ 3,536경주). 원 단위 손익은 쓰지 않는다.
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
.k{color:#7a9bff;font-size:30px}h1{font-size:88px;line-height:1.15;font-weight:850;letter-spacing:-2.5px;margin-top:16px}
.s{font-size:32px;color:#9aa6c2;margin-top:22px}
.st{display:flex;gap:70px;margin-top:auto}.st b{display:block;font-size:68px;font-weight:900;letter-spacing:-2px}.st span{font-size:24px;color:#9aa6c2;font-weight:600}
"""
cover = """<div class="k">가치마 데이터 기록 · 시험</div><h1>지난 경주에서 인기였던 말,<br>다음에도 더 잘 뛸까?</h1><div class="s">전날 예상에 과거 배당을 넣어 3,536경주로 확인했습니다</div>
<div class="st"><div><b>9,677</b><span>경주 (서울·제주·부경)</span></div><div><b>3,536</b><span>검증 경주</span></div><div><b>±0.5%p</b><span>1위 우승 변화</span></div></div>"""

def grp(name, a, b, mx=36):
    bar = lambda v, c: (f'<div style="width:78px;height:{v/mx*215}px;background:{c};border-radius:6px 6px 0 0;position:relative">'
                        f'<span style="position:absolute;top:-34px;left:-14px;width:106px;text-align:center;font-weight:850;font-size:26px">{v}%</span></div>')
    return (f'<div style="text-align:center"><div style="display:flex;gap:12px;align-items:flex-end;height:250px;justify-content:center">'
            f'{bar(a, "#2f5bd3")}{bar(b, "#b9c8f2")}</div><div style="font-size:26px;font-weight:700;color:#5b6478;margin-top:12px">{name}</div></div>')

meet = BASE + 'body{width:1200px;height:560px;padding:30px}' + f"""<div class="p" style="height:500px"><div class="k">1위로 꼽은 말이 우승한 비율</div>
<div class="t" style="font-size:32px">세 경마장 모두 조금씩 낮아졌습니다</div>
<div style="display:flex;gap:90px;justify-content:center;margin-top:30px">{grp('서울 · 1,507경주', 30.4, 30.0)}{grp('제주 · 1,016경주', 28.9, 28.7)}{grp('부경 · 1,013경주', 28.9, 28.4)}</div>
<div class="n" style="margin-top:18px"><b style="color:#2f5bd3">■</b> 지금 전날 예상 &nbsp;<b style="color:#b9c8f2">■</b> 과거 배당을 더하면 · 2025.7 이후 검증</div></div>"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h, css, body in (('preodds-cover', 1650, 630, COVER, cover), ('preodds-meet', 1200, 560, None, meet)):
        pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        if css is None:
            css, body = body.split('<div class="p"', 1); body = '<div class="p"' + body
        pg.set_content(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>', wait_until='networkidle')
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, name + '.png'))
    b.close()
print('ok')
