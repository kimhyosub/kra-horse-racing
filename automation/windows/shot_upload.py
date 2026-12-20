"""폰이 찍어 PC 에 보이는 더비온 화면 중 '출발 15·10·5분 전' 사진만 골라 서버(/api/shot)에 올린다.

  python shot_upload.py          연습: 무엇을 올릴지 보여 주기만 한다
  python shot_upload.py --send   실제로 올린다
토큰: 사용자 환경변수 GACHIMA_SHOT_TOKEN. 사진 폴더: photo_dir() 참고.
시각표는 1분마다 다시 읽어 바뀐 출발 시각을 따라간다.
파일 이름의 찍은 시각으로 고르며, 다른 앱 이름이 붙은 캡처(메시지·카카오톡 등)는 건드리지 않는다.
"""
import datetime as dt, os, re, sys, time
from pathlib import Path

import requests

BASE = 'https://gachima.co.kr'
# Screenshot_20261218_103512.jpg 또는 뒤에 더비온 이름이 붙은 것, 같은 이름 사본(" 1")까지
NAME = re.compile(r'^Screenshot_(\d{8}_\d{6})(?:_(?:더비온|DERBY)[^.]*?)?(?: \d+)?\.(?:jpe?g|png)$', re.I)
BEFORE, AFTER = 70, 70      # 목표 시각 앞뒤 몇 초까지의 사진을 쓸지
SYNC_WAIT = 90              # 사진이 PC 에 도착하기를 더 기다리는 초
MAX_FILES = 4
FULL_SET = 3                # 매크로가 한 번에 찍는 장수. 이만큼 모이면 기다리지 않고 보낸다
MINUTES = (15, 10, 5)     # 출발 몇 분 전에 찍은 사진을 보낼지 (GACHIMA_SHOT_MINUTES="15,10,5" 로 바꿀 수 있다)
REFRESH = 60                # 시각표를 다시 읽는 간격(초)
LATE = 30 * 60              # 마지막 목표 시각 뒤에도 출발이 늦춰지는지 지켜보는 초


def env(name):
    v = os.environ.get(name)
    if v:
        return v.strip()
    try:        # 방금 setx 한 값은 이미 켜진 창에 없으므로 레지스트리에서 한 번 더
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as k:
            return str(winreg.QueryValueEx(k, name)[0]).strip()
    except (ImportError, OSError):
        return ''


def photo_dir():
    """GACHIMA_SHOT_DIR → '휴대폰과 연결'이 보여 주는 폰 폴더(더 빠름) → OneDrive 카메라 롤"""
    v = env('GACHIMA_SHOT_DIR')
    if v:
        return Path(v)
    phone = sorted((Path.home() / 'CrossDevice').glob('*/storage/DCIM/Screenshots'))
    return phone[0] if phone else Path.home() / 'OneDrive' / 'Pictures' / 'Camera Roll'


def taken_at(name):
    m = NAME.match(name)
    return dt.datetime.strptime(m.group(1), '%Y%m%d_%H%M%S') if m else None


def pick(names, target):
    """target 앞뒤에 찍힌 사진 이름들 (찍은 순, 같은 시각 사본은 하나, 많으면 목표에 가까운 것만)"""
    by_time = {}
    for n in sorted(names):
        t = taken_at(n)
        if t and -BEFORE <= (t - target).total_seconds() <= AFTER:
            by_time.setdefault(t, n)
    near = sorted(by_time, key=lambda t: abs((t - target).total_seconds()))[:MAX_FILES]
    return [by_time[t] for t in sorted(near)]


def targets(schedule):
    """서버의 captureAt 대신 출발 시각(stTime)에서 MINUTES 만큼 뺀 시각"""
    minutes = [int(x) for x in re.findall(r'\d+', env('GACHIMA_SHOT_MINUTES'))] or MINUTES
    out = []
    for r in schedule['races']:
        hm = re.search(r'\d{1,2}:\d{2}', r.get('stTime') or '')
        if not hm:
            continue
        start = dt.datetime.strptime(f"{r['date']} {hm[0]}", '%Y%m%d %H:%M')
        out.extend((start - dt.timedelta(minutes=m), r) for m in minutes)
    return sorted(out, key=lambda x: (x[0], x[1]['meet'], x[1]['rc']))


def fetch(head):
    """시각표를 받는다. (응답 코드, 시각표 JSON 또는 None)"""
    res = requests.get(f'{BASE}/api/shot/schedule', headers=head, timeout=30)
    return res.status_code, res.json() if res.status_code == 200 else None


def starts(schedule):
    return {(r['meet'], r['rc']): (r['meetName'], r.get('stTime')) for r in schedule['races']}


def log(msg):
    line = f'{dt.datetime.now():%m-%d %H:%M:%S} {msg}'
    try:        # 사람이 없어도 나중에 볼 수 있게 파일에도 남긴다
        with open(env('GACHIMA_SHOT_LOG') or r'C:\kra-data\shot-upload.log', 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except OSError:
        pass
    if sys.stdout:          # pythonw 로 창 없이 돌면 stdout 이 없다
        print(line, flush=True)


def main():
    send = '--send' in sys.argv
    token = env('GACHIMA_SHOT_TOKEN')
    if not token:
        sys.exit('GACHIMA_SHOT_TOKEN 이 없습니다. 사용자 환경변수에 넣고 다시 실행하세요.')
    folder = photo_dir()
    if not folder.is_dir():
        sys.exit(f'사진 폴더가 없습니다: {folder}')
    head = {'X-Gachima-Token': token}
    code, schedule = fetch(head)
    if code != 200:
        sys.exit(f'시각표를 못 받았습니다 (HTTP {code}). 토큰을 확인하세요.')
    plan = targets(schedule)
    start = dt.datetime.now()
    read_at = time.monotonic()
    done = set()            # (경마장, 경주, 목표 시각): 출발이 바뀌면 새 목표만 다시 처리
    left = sum(1 for t, _ in plan if t + dt.timedelta(seconds=AFTER) > start)
    log(f"{'실제 전송' if send else '연습'} · 남은 캡처 {left}건 · {folder}")
    while True:
        if time.monotonic() - read_at >= REFRESH:
            read_at = time.monotonic()
            try:
                new = fetch(head)[1]
                if new and new['races']:     # 못 받았거나 비었으면 갖고 있던 것을 그대로 쓴다
                    old = starts(schedule)
                    for key, (name, st) in starts(new).items():
                        if key in old and old[key][1] != st:
                            log(f'{name} {key[1]}R 출발 시각 변경: {old[key][1]} → {st}')
                    schedule, plan = new, targets(new)
            except (requests.RequestException, ValueError, KeyError):
                pass
        todo = [(t, r) for t, r in plan
                if t + dt.timedelta(seconds=AFTER) > start and (r['meet'], r['rc'], t) not in done]
        if not todo:
            if not plan or dt.datetime.now() > plan[-1][0] + dt.timedelta(seconds=LATE):
                break
            time.sleep(30)
            continue
        target, r = todo[0]
        wait = (target + dt.timedelta(seconds=AFTER + SYNC_WAIT) - dt.datetime.now()).total_seconds()
        if wait > 0 and len(pick([p.name for p in folder.iterdir()], target)) < FULL_SET:
            early = (target - dt.timedelta(seconds=BEFORE) - dt.datetime.now()).total_seconds()
            time.sleep(min(wait, 30 if early > 30 else 5))
            continue
        if wait > 0:
            time.sleep(5)       # 마지막 사진이 다 내려올 틈
        done.add((r['meet'], r['rc'], target))
        label = f"{r['meetName']} {r['rc']}R (출발 {r['stTime']}, 목표 {target:%H:%M})"
        names = pick([p.name for p in folder.iterdir()], target)
        if not names:
            log(f'{label}: 사진 없음')
            continue
        if not send:
            log(f'{label}: 올릴 사진 {", ".join(names)}')
            continue
        try:
            files = [('file', (n, (folder / n).read_bytes(), 'image/png' if n.lower().endswith('png') else 'image/jpeg'))
                     for n in names]
            res = requests.post(f'{BASE}/api/shot', headers=head, files=files, timeout=120,
                                data={'date': r['date'], 'meet': r['meet'], 'rc': r['rc'], 'device': 'pc'})
            msg = res.json().get('message', '') if res.headers.get('content-type', '').startswith('application/json') else ''
            log(f'{label}: HTTP {res.status_code} {msg}'.strip())
        except (OSError, requests.RequestException, ValueError) as e:
            log(f'{label}: 전송 실패 ({type(e).__name__})')
    log('오늘 캡처 끝')


if __name__ == '__main__':
    main()
