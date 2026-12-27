#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root=$(cd ../../.. && pwd)
caddy validate --config Caddyfile --adapter caddyfile
mkdir -p "$HOME/.config/systemd/user"
for name in herdr-web-proxy herdr-web-cloudflared-named; do
  sed "s#__SELFOPS_ROOT__#$root#g" "systemd/$name.service" >"$HOME/.config/systemd/user/$name.service"
done
systemctl --user daemon-reload
systemctl --user enable --now herdr-web-proxy.service herdr-web-cloudflared-named.service
systemctl --user restart herdr-web-proxy.service
