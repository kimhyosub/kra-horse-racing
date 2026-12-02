#!/usr/bin/env bash
# 새 공공데이터 API 응답 모양 확인 (인증키는 화면에 찍지 않음)
#   ./probe-api.sh API310/raceHorseInfo "meet=1&numOfRows=2"
#   ./probe-api.sh API141/clincList "hrno=0047012&numOfRows=5"
set -u
[ $# -ge 1 ] || { echo "사용법: $0 API번호/기능 [추가파라미터]"; exit 1; }
if [ -z "${KRA_SERVICE_KEY:-}" ] && [ -r /etc/gachima.env ]; then set -a; . <(tr -d '\r' < /etc/gachima.env); set +a; fi
[ -n "${KRA_SERVICE_KEY:-}" ] || { echo "KRA_SERVICE_KEY 가 없습니다"; exit 1; }
KEY="${KRA_SERVICE_KEY//$'\r'/}"
URL="https://apis.data.go.kr/B551015/$1?serviceKey=$KEY&pageNo=1&_type=json${2:+&$2}"
OUT=$(curl -s -m 30 -w '\nHTTP %{http_code}' "$URL")
echo "${OUT//$KEY/<KEY>}" | head -c 3000
echo
