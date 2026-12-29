#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
[[ $(id -un) == debian && $PWD == "$HOME/SelfOps/dev/dev-machine/system-protection" ]] || exit 1
/usr/bin/python3 -B -m unittest test_t3_guard
systemd-analyze --user verify ./t3-guard.{timer,service}
bash apply-gradle-limits.sh
for unit in t3-guard.service t3-guard.timer; do
  install -Dm0644 "$unit" "$HOME/.config/systemd/user/$unit"
done
systemctl --user daemon-reload
systemctl --user enable --now t3-guard.timer
systemctl --user start t3-guard.service
