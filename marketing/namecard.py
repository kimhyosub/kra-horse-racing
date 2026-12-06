"""가치마 명함 (90×50mm, 사방 재단 여백 1mm → 92×52mm) — 앞면 로고·소개, 뒷면 QR

  python3 marketing/namecard.py              → marketing/out/namecard/
  python3 marketing/namecard.py --telegram   → marketing/out/namecard-tg/  (텔레그램 채널 줄 추가)
     namecard-print.pdf   인쇄소용 (2쪽: 앞·뒤, 92×52mm, 글자는 벡터)
     front.png, back.png  미리보기 (300dpi)
     qr.svg, qr.png       QR 단독 (다른 인쇄물에 재사용)

QR 주소에 ?utm_source=card 를 붙여 명함으로 들어온 방문을 GA4 에서 따로 셀 수 있게 한다.
"""
import os, sys
import segno
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
TG = '--telegram' in sys.argv
OUT = os.path.join(HERE, 'out', 'namecard-tg' if TG else 'namecard')
os.makedirs(OUT, exist_ok=True)
URL = 'https://gachima.co.kr/?utm_source=card'
LOGO = open(os.path.join(HERE, '..', 'kra-web', 'src', 'main', 'resources', 'static', 'logo.svg'), encoding='utf-8').read()

qr = segno.make(URL, error='h', micro=False)
qr.save(os.path.join(OUT, 'qr.svg'), scale=10, border=4, dark='#131a2e')
qr.save(os.path.join(OUT, 'qr.png'), scale=20, border=4, dark='#131a2e')
QR = qr.svg_inline(scale=1, border=0, dark='#131a2e', omitsize=True)
print(f'QR 버전 {qr.version}, 오류 정정 {qr.error}, 모듈 {qr.symbol_size(border=0)[0]}칸 → {URL}')

CSS = """
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
@page{size:92mm 52mm;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:92mm}
body{font-family:Pretendard,'Noto Sans CJK KR',sans-serif;color:#131a2e;word-break:keep-all;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.side{width:92mm;height:52mm;position:relative;overflow:hidden;page-break-after:always;break-after:page}
/* 안전 영역: 재단선(1mm) 안쪽으로 4mm 더 → 글자는 5mm 안쪽 */
.safe{position:absolute;left:5mm;top:5mm;right:5mm;bottom:5mm;display:flex}

.front{background:#131a2e;color:#eef1f8}
.front .safe{flex-direction:column;justify-content:space-between}
.brand{display:flex;align-items:center;gap:2.6mm}
.brand .lg{width:11mm;height:11mm;background:#fff;border-radius:2.6mm;padding:.8mm;display:flex}
.brand .lg svg{width:100%;height:100%}
.brand b{font-size:18pt;font-weight:850;letter-spacing:-.4pt;line-height:1}
.brand small{display:block;font-size:6.5pt;color:#9aa6c2;font-weight:600;margin-top:1mm;letter-spacing:.2pt}
.tag{font-size:11pt;font-weight:800;line-height:1.35;letter-spacing:-.2pt}
.tag em{font-style:normal;color:#f0b93a}
.url{display:flex;justify-content:space-between;align-items:flex-end;font-size:8pt;font-weight:700;color:#c9d2e6}
.url span{font-size:6pt;color:#8f9ab3;font-weight:600}
.stripe{position:absolute;right:0;top:0;bottom:0;width:2.2mm;background:#e3a21a}

.back{background:#fff}
.back .safe{gap:4mm;align-items:center}
.qr{width:31mm;height:31mm;flex:none;padding:1.6mm;border:.35mm solid #d6dbe5;border-radius:2mm;display:flex}
.qr svg{width:100%;height:100%;display:block}
.info{display:flex;flex-direction:column;gap:1.6mm;min-width:0;height:100%;justify-content:center}
.info h3{font-size:9.5pt;font-weight:850;letter-spacing:-.2pt;line-height:1.25}
.info h3 em{font-style:normal;color:#2f5bd3}
.info ul{list-style:none;display:flex;flex-direction:column;gap:.9mm}
.info li{font-size:6.8pt;font-weight:600;color:#3c465c;padding-left:2.4mm;position:relative;line-height:1.3}
.info li:before{content:'';position:absolute;left:0;top:1.15mm;width:1.1mm;height:1.1mm;border-radius:50%;background:#e3a21a}
.sns{font-size:6.3pt;color:#5b6478;font-weight:600;line-height:1.45}
.sns b{color:#131a2e}
.fine{position:absolute;left:5mm;right:5mm;bottom:2.4mm;font-size:5pt;color:#8a93a6;letter-spacing:-.05pt;white-space:nowrap}
"""

TGLINE = '<span style="white-space:nowrap">텔레그램 채널 <b>t.me/gachima_kr</b> · 무료 알림</span><br>' if TG else ''
HTML = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<section class="side front">
  <div class="stripe"></div>
  <div class="safe">
    <div class="brand"><span class="lg">{LOGO}</span><div><b>가치마</b><small>GACHIMA · 경마 기록 분석</small></div></div>
    <p class="tag">감 말고 <em>기록</em>으로 보는 경마<br>출전마를 숫자로 한눈에</p>
    <div class="url"><span>무료 · 회원가입 없음</span>gachima.co.kr</div>
  </div>
</section>
<section class="side back">
  <div class="safe">
    <div class="qr">{QR}</div>
    <div class="info">
      <h3>찍으면 <em>오늘 경주</em><br>분석이 바로 열립니다</h3>
      <ul>
        <li>출전마 기록·마체중·부상 이력 비교</li>
        <li>전날 예상과 당일 배당 분석</li>
        <li>복승·삼복승 조합별 맞을 확률</li>
      </ul>
      <p class="sns">인스타 <b>@gachima_kr</b> · 블로그 <b>gachima</b><br>{TGLINE}contact@gachima.co.kr</p>
    </div>
  </div>
  <p class="fine">한국마사회와 관계없는 개인 분석 서비스 · 만 19세 이상 · 경마는 즐길 만큼만</p>
</section>
</body></html>"""

open(os.path.join(OUT, 'namecard.html'), 'w', encoding='utf-8').write(HTML)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.set_content(HTML, wait_until='networkidle')
    pg.pdf(path=os.path.join(OUT, 'namecard-print.pdf'), width='92mm', height='52mm', print_background=True,
           margin={'top': '0', 'right': '0', 'bottom': '0', 'left': '0'})
    # 미리보기: 300dpi (92mm = 1087px)
    px = 300 / 25.4
    w, h = 92 * 96 / 25.4, 52 * 96 / 25.4
    for name in ('front', 'back'):
        pg2 = b.new_page(viewport={'width': round(w), 'height': round(h)}, device_scale_factor=px / (96 / 25.4))
        one = HTML.replace('<section class="side ' + ('back' if name == 'front' else 'front') + '"', '<section hidden class="x ')
        pg2.set_content(one, wait_until='networkidle')
        pg2.screenshot(path=os.path.join(OUT, f'{name}.png'), clip={'x': 0, 'y': 0, 'width': w, 'height': h})
        pg2.close()
    b.close()
print('만듦:', ', '.join(sorted(os.listdir(OUT))))
