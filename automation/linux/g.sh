#!/usr/bin/env bash
# PC 단축 명령(gachimatest 등)이 서버에서 부르는 스크립트:  bash g.sh <명령> [인자]
#   test            웹 테스트를 뒤에서 시작 (별도 폴더에 복사해서 돌림 → 서비스 jar 를 건드리지 않음)
#   testlog         테스트 결과: 통과 / 실패 목록 / 아직 도는 중
#   web [시작 끝]   수집 없이 웹용 파일 다시 만들기 (기본: 7일 전 ~ 4일 뒤, YYYY-MM-DD)
#   log [줄 수]     가장 최근 수집 로그 끝부분
#   status          서버 상태 한눈에
#   weekly [금요일]  주간 총평 재료 (금·토·일 일간 총평 + 검증 리포트 글)
#   (자동 배포는 autoops.sh 가 2분마다: 새 커밋 → 테스트 → 배포 → ops-log 브랜치에 결과)
#   run <명령...>   저장소 폴더에서 아무 명령 실행 (예: run python3 kra-analysis/check_conv.py /srv/kra-data/web)
export LANG=C.UTF-8 LC_ALL=C.UTF-8
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
DATA=/srv/kra-data
TLOG=~/web-test.log
TDIR=~/.gachima-test
cmd="${1:-}"; shift || true

case "$cmd" in
  test)
    if pgrep -f "$TDIR/kra-web" >/dev/null 2>&1; then echo "이미 테스트가 도는 중입니다. 결과: gachimatestlog"; exit 0; fi
    mkdir -p "$TDIR"
    if command -v rsync >/dev/null; then rsync -a --delete --exclude target "$REPO/kra-web/" "$TDIR/kra-web/"
    else rm -rf "$TDIR/kra-web" && cp -r "$REPO/kra-web" "$TDIR/kra-web" && rm -rf "$TDIR/kra-web/target"; fi
    echo "시작 $(date '+%H:%M:%S') · $(git -C "$REPO" log -1 --format='%h %s')" > "$TLOG"
    nohup bash -c "cd '$TDIR/kra-web' && env -u TELEGRAM_BOT_TOKEN -u GACHIMA_TELEGRAM_CHATS -u GACHIMA_TELEGRAM_CHANNEL -u ANTHROPIC_API_KEY mvn -q -B test >> '$TLOG' 2>&1; echo EXIT=\$? >> '$TLOG'" >/dev/null 2>&1 &
    echo "테스트 시작 (보통 2~4분). 결과 보기: gachimatestlog"
    ;;
  testlog)
    [ -f "$TLOG" ] || { echo "테스트 기록이 없습니다. 먼저 gachimatest"; exit 0; }
    head -1 "$TLOG"
    last=$(tail -1 "$TLOG")
    case "$last" in
      EXIT=0) echo "✅ 통과 (EXIT=0)" ;;
      EXIT=*) echo "❌ 실패 ($last)"
              grep -E '\[ERROR\] +[A-Za-z]+Test\.|Tests run:.*Fail|expected|COMPILATION ERROR|cannot find symbol|\.java:\[' "$TLOG" | grep -v 'Help 1' | head -30 ;;
      *) echo "⏳ 아직 도는 중 ($(( ($(date +%s) - $(stat -c %Y "$TLOG" 2>/dev/null || date +%s)) ))초 전 마지막 출력)"; tail -3 "$TLOG" ;;
    esac
    ;;
  web)
    F="${1:-$(date -d '-7 day' +%F)}"; T="${2:-$(date -d '+4 day' +%F)}"
    echo "웹용 파일 다시 만들기 $F ~ $T (수집 없이)"
    if bash "$REPO/automation/linux/kra-daily.sh" --from "$F" --to "$T" --skip-collect; then
      echo "✅ 끝. 1분 안에 웹이 새 파일을 불러옵니다."
    else
      echo "❌ 실패 — 위 오류를 확인하세요 (웹은 이전 파일 그대로)"; exit 1
    fi
    ;;
  log)
    f=$(ls -t "$DATA"/logs/daily-*.log 2>/dev/null | head -1)
    [ -n "$f" ] && { echo "== $f"; tail -n "${1:-40}" "$f"; } || echo "수집 로그가 없습니다"
    ;;
  status)
    bash "$REPO/automation/linux/status.sh"
    ;;
  weekly)
    f=/srv/kra-data/weekly-input.txt
    python3 "$REPO/kra-analysis/weekly_input.py" "$@" > "$f" && cat "$f" && echo && echo "== 저장: $f ($(wc -c < "$f") 바이트)"
    ;;
  run)
    cd "$REPO" && git pull -q --ff-only || true
    eval "$@"
    ;;
  *)
    sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
    ;;
esac
