#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
envf="${PROXY_ENV:-$HOME/.config/selfops/proxy/subscription.env}"

[[ -f "$envf" ]] || { echo "缺少 $envf" >&2; exit 1; }
mode="$(stat -c %a "$envf")"
[[ "$mode" == "600" ]] || echo "警告：$envf 权限是 $mode，应为 600"

# 抓取并校验配置，不写文件
/usr/bin/python3 -I "$here/pipeline.py" --check

# 校验本地服务能带 token 取到订阅。订阅 URL 含 & 等 shell 元字符，不能 source，
# 这里只按行安全地取 SERVE_TOKEN 一项。
SERVE_TOKEN=""
while IFS= read -r line; do
  case "$line" in
    SERVE_TOKEN=*)
      SERVE_TOKEN="${line#SERVE_TOKEN=}"
      SERVE_TOKEN="${SERVE_TOKEN%\"}"; SERVE_TOKEN="${SERVE_TOKEN#\"}"
      SERVE_TOKEN="${SERVE_TOKEN%\'}"; SERVE_TOKEN="${SERVE_TOKEN#\'}"
      ;;
  esac
done < "$envf"
curl -fsS --max-time 10 "http://127.0.0.1:8980/${SERVE_TOKEN}/clash.yaml" -o /dev/null \
  && echo "本地服务校验通过"
unset SERVE_TOKEN