#!/usr/bin/env bash
set -euo pipefail

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
  echo "run with sudo" >&2
  exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

install -D -m 0644 \
  "$SCRIPT_DIR/user-slice-memory.conf" \
  /etc/systemd/system/user.slice.d/10-memory-budget.conf
install -D -m 0644 \
  "$SCRIPT_DIR/system-slice-memory.conf" \
  /etc/systemd/system/system.slice.d/10-memory-budget.conf
install -D -m 0644 \
  "$SCRIPT_DIR/tmp-mount-size.conf" \
  /etc/systemd/system/tmp.mount.d/10-size-limit.conf
install -D -m 0644 \
  "$SCRIPT_DIR/dev-shm-size.service" \
  /etc/systemd/system/dev-shm-size.service

systemctl daemon-reload
systemctl enable dev-shm-size.service
systemctl restart dev-shm-size.service
systemctl set-property --runtime user.slice MemoryHigh=13G MemoryMax=15G MemorySwapMax=1G
systemctl set-property --runtime system.slice MemoryHigh=11G MemoryMax=14G MemorySwapMax=1G

mount -o remount,mode=1777,strictatime,nosuid,nodev,size=4G,nr_inodes=1m /tmp

echo "Applied memory limits:"
echo "  user.slice:   MemoryHigh=13G MemoryMax=15G MemorySwapMax=1G"
echo "  system.slice: MemoryHigh=11G MemoryMax=14G MemorySwapMax=1G"
echo "  /tmp:         tmpfs size=4G"
echo "  /dev/shm:     tmpfs size=2G"
