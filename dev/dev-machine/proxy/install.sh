#!/usr/bin/env bash
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
envf="${PROXY_ENV:-$HOME/.config/selfops/proxy/subscription.env}"
udir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

[[ -f "$envf" ]] || {
  echo "先创建敏感配置 $envf（含 PRIMARY_SUB_URL / SECONDARY_SUB_URL / SERVE_TOKEN，权限 600）" >&2
  exit 1
}

install -d -m 0755 "$udir"
install -m 0644 "$repo/systemd/proxy-pipeline.service" "$udir/"
install -m 0644 "$repo/systemd/proxy-pipeline.timer" "$udir/"
install -m 0644 "$repo/systemd/proxy-serve.service" "$udir/"

systemctl --user daemon-reload
systemctl --user enable --now proxy-serve.service proxy-pipeline.timer

echo "已安装。手动跑一次生成订阅："
echo "  systemctl --user start proxy-pipeline.service"