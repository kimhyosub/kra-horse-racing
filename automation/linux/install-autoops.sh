#!/usr/bin/env bash
# 자동 운영 타이머 설치 (한 번만):  bash automation/linux/install-autoops.sh
# 2분마다 autoops.sh: GitHub 새 커밋 → 테스트 → 통과하면 배포 → 결과를 ops-log 브랜치에
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ME=$(whoami)
sudo tee /etc/systemd/system/gachima-autoops.service >/dev/null <<U
[Unit]
Description=가치마: 자동 배포·요청 실행
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=$ME
EnvironmentFile=/etc/gachima.env
ExecStart=/usr/bin/bash $HERE/autoops.sh
TimeoutStartSec=90min
U
sudo tee /etc/systemd/system/gachima-autoops.timer >/dev/null <<U
[Unit]
Description=가치마: 자동 배포 2분마다

[Timer]
OnBootSec=3min
OnUnitInactiveSec=2min
Persistent=false

[Install]
WantedBy=timers.target
U
# 지금 서버 코드를 '이미 처리한 커밋'으로 표시 (설치 직후 옛 커밋을 다시 배포하지 않게)
ST="${GACHIMA_DATA:-/srv/kra-data}/autoops"; mkdir -p "$ST"
git -C "$HERE/../.." rev-parse HEAD > "$ST/last-tried"
git -C "$HERE/../.." fetch -q origin ops-req 2>/dev/null && git -C "$HERE/../.." rev-parse origin/ops-req > "$ST/last-req" || true
sudo systemctl daemon-reload
sudo systemctl enable --now gachima-autoops.timer
if grep -q '^GACHIMA_GH_TOKEN=.\+' /etc/gachima.env 2>/dev/null; then
  echo "✅ 토큰 있음 → 결과를 GitHub ops-log 브랜치에 보고합니다"
else
  echo "⚠ /etc/gachima.env 에 GACHIMA_GH_TOKEN 이 없습니다. 배포는 되지만 결과 보고는 안 됩니다."
fi
systemctl list-timers gachima-autoops.timer --no-pager
