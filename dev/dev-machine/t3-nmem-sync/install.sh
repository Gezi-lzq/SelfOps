#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $PWD == "$HOME/SelfOps/dev/dev-machine/t3-nmem-sync" ]]
unit_dir="$HOME/.config/systemd/user"
mkdir -p "$unit_dir"
systemd-analyze --user verify ./t3-nmem-sync.{service,timer}
for unit in t3-nmem-sync.{service,timer}; do
    install -m 0644 "$unit" "$unit_dir/$unit"
done
systemctl --user daemon-reload
systemctl --user enable --now t3-nmem-sync.timer
systemctl --user start t3-nmem-sync.service
