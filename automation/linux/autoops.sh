#!/usr/bin/env bash
# 가치마 자동 운영 (gachima-autoops.timer 가 2분마다 실행)
#
# 1) 자동 배포: GitHub main 에 새 커밋이 있으면
#      웹 코드가 바뀌었으면 별도 폴더에서 테스트 → 실패하면 배포하지 않음 (지금 사이트 그대로)
#      통과하면 deploy.sh (git pull → 바뀐 모듈 빌드 → 웹 재시작)
#      kra-raceday 가 바뀌었으면 웹용 파일 다시 만들기 (g.sh web)
# 2) 요청 실행: ops-req 브랜치의 req.txt 가 바뀌면 한 줄씩 실행 (아래 허용 목록만)
#      web [시작 끝] · weekly [금요일] · log [줄] · status · py kra-analysis/<이름>.py [인자...]
# 3) 결과 보고: GACHIMA_GH_TOKEN 이 있으면 ops-log 브랜치에 기록 파일을 올리고 커밋 상태(gachima/deploy)를 남긴다.
#      토큰 권한: 이 저장소만 · Contents 읽기/쓰기 · Commit statuses 읽기/쓰기
#
# 수동 실행:  bash automation/linux/autoops.sh      로그: /srv/kra-data/autoops/
export LANG=C.UTF-8 LC_ALL=C.UTF-8
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
GHR="${GACHIMA_GH_REPO:-kimhyosub/kra-horse-racing}"
TOKEN="${GACHIMA_GH_TOKEN:-}"
ST="${GACHIMA_DATA:-/srv/kra-data}/autoops"
TDIR=~/.gachima-autotest
mkdir -p "$ST"
exec 9>"$ST/lock"
flock -n 9 || exit 0

now() { date '+%F %T'; }

# ---- GitHub 보고 ----
gh_api() {   # method path [json-file]
  [ -n "$TOKEN" ] || return 0
  local m=$1 p=$2 f=${3:-}
  curl -fsS -X "$m" -H "Authorization: Bearer $TOKEN" -H "Accept: application/vnd.github+json" \
       ${f:+--data-binary @"$f"} "https://api.github.com/repos/$GHR/$p" 2>>"$ST/gh-errors.log" || true
}
put_log() {   # 브랜치 ops-log 에 파일 올리기: 경로 로컬파일 메시지
  [ -n "$TOKEN" ] || return 0
  local path=$1 file=$2 msg=$3 sha body
  sha=$(gh_api GET "contents/$path?ref=ops-log" | python3 -c 'import sys,json
try: print(json.load(sys.stdin).get("sha",""))
except Exception: print("")')
  body=$(mktemp)
  python3 - "$file" "$msg" "$sha" > "$body" <<'PY'
import base64, json, sys
f, msg, sha = sys.argv[1:4]
data = open(f, 'rb').read()[-900_000:]
d = {'message': msg, 'branch': 'ops-log', 'content': base64.b64encode(data).decode()}
if sha: d['sha'] = sha
print(json.dumps(d))
PY
  gh_api PUT "contents/$path" "$body" >/dev/null
  rm -f "$body"
}
status() {   # sha state 설명
  [ -n "$TOKEN" ] || return 0
  local f; f=$(mktemp)
  python3 -c 'import json,sys; print(json.dumps({"state":sys.argv[1],"context":"gachima/deploy","description":sys.argv[2][:139]}))' "$2" "$3" > "$f"
  gh_api POST "statuses/$1" "$f" >/dev/null; rm -f "$f"
}

cd "$REPO"
git fetch -q origin main 2>>"$ST/fetch.log" || exit 0
git fetch -q origin ops-req 2>/dev/null || true

# ---- 1) 자동 배포 ----
CUR=$(git rev-parse HEAD)
NEW=$(git rev-parse origin/main)
if [ "$CUR" != "$NEW" ] && [ "$(cat "$ST/last-tried" 2>/dev/null)" != "$NEW" ]; then
  echo "$NEW" > "$ST/last-tried"
  S=${NEW:0:7}; L="$ST/deploy-$S.log"
  {
    echo "== $(now) 자동 배포 $S: $(git log -1 --format=%s "$NEW")"
    echo "   지금 $(git log -1 --format='%h %s' "$CUR")"
    git log --format='   + %h %s' "$CUR..$NEW"
  } > "$L"
  status "$NEW" pending "테스트·배포 중"
  OK=1
  if ! git diff --quiet "$CUR" "$NEW" -- kra-web; then
    echo "== $(now) 웹 테스트 (별도 폴더)" >> "$L"
    rm -rf "$TDIR" && mkdir -p "$TDIR"
    git archive "$NEW" kra-web | tar -x -C "$TDIR"
    # 테스트에는 텔레그램·AI 비밀값을 넘기지 않음 (테스트가 실제 봇·채널로 메시지를 보내지 않게)
    if (cd "$TDIR/kra-web" && timeout 30m env -u TELEGRAM_BOT_TOKEN -u GACHIMA_TELEGRAM_CHATS -u GACHIMA_TELEGRAM_CHANNEL -u ANTHROPIC_API_KEY mvn -q -B test) >> "$L" 2>&1; then
      echo "== 테스트 통과" >> "$L"
    else
      OK=0
      echo "== ❌ 테스트 실패 → 배포하지 않음 (사이트는 $(git log -1 --format=%h "$CUR") 그대로)" >> "$L"
      grep -E '\[ERROR\] +[A-Za-z]+Test\.|Tests run:.*Fail|expected|COMPILATION ERROR|cannot find symbol|\.java:\[' "$L" | grep -v 'Help 1' | head -40 > "$ST/fail-summary.txt"
      { echo; echo "== 실패 요약"; cat "$ST/fail-summary.txt"; } >> "$L"
      status "$NEW" failure "테스트 실패 — 배포 안 함. ops-log/deploy/$S.txt"
    fi
  fi
  if [ $OK = 1 ]; then
    echo "== $(now) 배포" >> "$L"
    if DEPLOY_REF="$NEW" bash "$HERE/deploy.sh" >> "$L" 2>&1; then
      if ! git diff --quiet "$CUR" "$NEW" -- kra-raceday; then
        echo "== $(now) 분석 코드가 바뀜 → 웹용 파일 다시 만들기" >> "$L"
        bash "$HERE/g.sh" web >> "$L" 2>&1 || echo "!! 웹용 파일 다시 만들기 실패 (위 로그)" >> "$L"
      fi
      echo "== ✅ $(now) 배포 끝" >> "$L"
      status "$NEW" success "배포 완료 $(now)"
    else
      echo "== ❌ 배포 실패 (위 로그)" >> "$L"
      status "$NEW" failure "배포 실패 — ops-log/deploy/$S.txt"
    fi
  fi
  put_log "deploy/$S.txt" "$L" "deploy $S"
  put_log "deploy/latest.txt" "$L" "deploy latest $S"
  ls -t "$ST"/deploy-*.log 2>/dev/null | tail -n +31 | xargs -r rm -f   # 최근 30개만
fi

# ---- 2) 요청 실행 ----
REQ=$(git rev-parse -q --verify origin/ops-req 2>/dev/null || true)
if [ -n "$REQ" ] && [ "$(cat "$ST/last-req" 2>/dev/null)" != "$REQ" ]; then
  echo "$REQ" > "$ST/last-req"
  R=${REQ:0:7}; L="$ST/req-$R.log"
  echo "== $(now) 요청 $R (코드 $(git log -1 --format='%h' HEAD))" > "$L"
  git show "origin/ops-req:req.txt" 2>/dev/null | tr -d '\r' | while read -r cmd args; do
    [ -z "${cmd:-}" ] && continue
    case "$cmd" in \#*) continue ;; esac
    echo; echo "\$ $cmd $args"
    case "$cmd" in
      web|weekly|log|status|testlog)
        # shellcheck disable=SC2086
        timeout 40m bash "$HERE/g.sh" "$cmd" $args 2>&1 | tail -n 400 ;;
      py)
        set -- $args
        if [[ "${1:-}" =~ ^kra-analysis/[A-Za-z0-9_]+\.py$ ]] && [ -f "$REPO/$1" ]; then
          (cd "$REPO" && timeout 40m python3 "$@" 2>&1 | tail -n 400)
        else
          echo "!! 허용 안 됨: py 는 kra-analysis/<이름>.py 만"
        fi ;;
      *) echo "!! 허용 안 된 명령: $cmd (web · weekly · log · status · testlog · py)" ;;
    esac
  done >> "$L" 2>&1
  echo; echo "== $(now) 요청 끝" >> "$L"
  put_log "req/$R.txt" "$L" "req $R"
  put_log "req/latest.txt" "$L" "req latest $R"
  ls -t "$ST"/req-*.log 2>/dev/null | tail -n +31 | xargs -r rm -f
fi
exit 0
