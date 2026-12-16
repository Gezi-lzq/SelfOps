# gezi-dev system protection

This directory records the host-level safeguards for the `gezi-dev` development
machine. The settings keep disposable test workloads from exhausting the system
disk or taking every remote recovery path down with them.

## Applied policy

- Docker default `json-file` logs rotate at 50 MiB and retain three files.
- Persistent journal usage is capped at 1 GiB, keeps 10 GiB free, and retains at
  most 14 days.
- An 8 GiB swap file lives on `/data`, with `vm.swappiness=10`.
- Aggregate cgroup budgets cap `user.slice` at 26 GiB high / 30 GiB max and
  `system.slice` at 22 GiB high / 28 GiB max, with `MemorySwapMax=1G` on each.
  The 58 GiB combined hard cap leaves headroom for the kernel and keeps
  disposable builds and containers from exhausting the 64 GiB VM. T3's runtime
  limits on `app-t3code-agents.slice` remain more permissive, but the parent
  `user.slice` limit is authoritative.
- `/tmp` is capped at 4 GiB and `/dev/shm` at 2 GiB, so tmpfs-backed test files
  cannot consume most of RAM again. systemd manages `/dev/shm` as an early
  built-in mount, so `dev-shm-size.service` remounts it with the cap at boot.
- OpenSSH keeps its built-in `OOMScoreAdjust=-1000`; NetBird and QEMU Guest
  Agent use `OOMScoreAdjust=-750`.
- The system containerd root is `/data/containerd`, separate from the 100 GiB
  system disk. k3s continues to use its own `/data/k3s` data directory.

## Files

- `docker-daemon.json`: Docker daemon defaults.
- `containerd-config.toml`: system containerd storage location.
- `journald-disk-limits.conf`: persistent journal bounds.
- `oom-protection.conf`: systemd drop-in shared by critical access services.
- `memory-protection.conf`: low-swappiness host policy.
- `user-slice-memory.conf`: aggregate memory/swap budget for user workloads.
- `system-slice-memory.conf`: aggregate memory/swap budget for system services
  and Docker containers.
- `tmp-mount-size.conf`: `/tmp` tmpfs size override.
- `dev-shm-size.service`: early-boot remount for the `/dev/shm` tmpfs cap.
- `apply-memory-limits.sh`: idempotently installs and live-applies the memory
  and tmpfs limits without restarting user workloads.

## Validation

```bash
sudo bash dev/dev-machine/system-protection/apply-memory-limits.sh
docker info --format '{{.LoggingDriver}} {{.DockerRootDir}}'
sudo containerd config dump | sed -n '1,20p'
sudo swapon --show
systemctl show user.slice system.slice -p MemoryHigh -p MemoryMax -p MemorySwapMax
systemctl is-enabled dev-shm-size.service
systemctl status dev-shm-size.service --no-pager
findmnt /tmp -o TARGET,FSTYPE,SIZE,OPTIONS
findmnt /dev/shm -o TARGET,FSTYPE,SIZE,OPTIONS
systemctl show netbird qemu-guest-agent -p OOMScoreAdjust
sudo sed -n '1p' /proc/$(systemctl show ssh -p MainPID --value)/oom_score_adj
sudo journalctl --disk-usage
df -h / /data
```

Docker log defaults only apply to newly created containers. Existing containers
retain their configured log options until they are recreated.
