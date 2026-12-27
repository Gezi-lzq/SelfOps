#!/usr/bin/env bash
set -euo pipefail
[[ -t 1 ]] || { echo '请在受信任的交互终端运行' >&2; exit 1; }
systemctl --user is-active --quiet ovis
sed 's/^OVIS_TOKEN=/Authorization: Bearer /' "$HOME/.config/selfops/ovis.env" |
  curl --noproxy '*' -fsS --max-time 10 -H @- -H 'X-Herdr-Machine: 1' -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:23001/api/devices/pair/start |
  jq -er 'select(.code and .expires_at) | "配对码 \(.code)  到期时间 \(.expires_at)"'
