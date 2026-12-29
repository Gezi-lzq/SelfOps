#!/usr/bin/env bash
set -euo pipefail

# Run from debian's login session. Only the system manager needs root.
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
[[ $(id -un) == debian && $EUID == 1000 ]] || {
  echo 'Run as debian (uid 1000), without sudo.' >&2
  exit 1
}
parent=/sys/fs/cgroup/user.slice
app=$parent/user-1000.slice/user@1000.service/app.slice
agents=$app/app-t3code.slice
[[ -d $app && -f $parent/memory.current ]] || exit 1

# Never force an ongoing build through a lower hard limit during installation.
check_usage() {
  local path=$1 limit=$2
  if [[ -f $path/memory.current ]] && (( $(<"$path/memory.current") >= limit * 1024**3 )); then
    echo "$path is using >= $limit GiB. Drain builds before retrying." >&2
    exit 1
  fi
}
check_usage "$agents" 19
check_usage "$parent" 26

for unit in user.slice user-1000.slice user@1000.service; do
  sudo install -Dm0644 "t3-${unit##*.}-protection.conf" \
    "/etc/systemd/system/$unit.d/80-t3-protection.conf"
done
sudo systemctl daemon-reload

units=$HOME/.config/systemd/user
install -Dm0644 t3-slice-protection.conf "$units/app.slice.d/80-t3-protection.conf"
install -Dm0644 t3-service-protection.conf "$units/t3code.service.d/80-t3-protection.conf"
install -Dm0644 t3-agent-budget.conf "$units/app-t3code.slice.d/80-t3-budget.conf"
systemctl --user daemon-reload

# daemon-reload alone can leave active cgroups at their previous limits.
# Mirror the drop-ins for this boot, then verify the kernel, not just systemctl.
for unit in user.slice user-1000.slice user@1000.service; do
  sudo systemctl set-property --runtime "$unit" MemoryLow=2G
done
systemctl --user set-property --runtime app.slice MemoryLow=2G
systemctl --user set-property --runtime t3code.service MemoryLow=2G
systemctl --user set-property --runtime app-t3code.slice MemoryHigh=19G MemoryMax=22G

verify() {
  local file=$1 expected=$2
  for attempt in {1..20}; do
    [[ $(<"$file") == "$((expected * 1024**3))" ]] && return 0
    sleep 0.1
  done
  echo "Unexpected $file (expected $expected GiB). Check runtime overrides." >&2
  exit 1
}
for path in "$parent" "$parent/user-1000.slice" "$app/.." "$app" "$app/t3code.service"; do
  verify "$path/memory.low" 2
done
if [[ -d $agents ]]; then
  verify "$agents/memory.high" 19
  verify "$agents/memory.max" 22
fi
echo "T3 isolation applied."
