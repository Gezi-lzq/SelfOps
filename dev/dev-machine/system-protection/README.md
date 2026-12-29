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
  disposable builds and containers from exhausting the 64 GiB VM. T3 Agent workloads have a separate budget below this limit.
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

## T3 资源隔离

在 gezi-dev 的 debian 登录会话中执行。新机器先按下方 Validation 安装整机预算。
单独更新 T3 策略无需重新挂载 tmpfs 或重启 T3。

```bash
bash dev/dev-machine/system-protection/apply-t3-isolation.sh
```

- T3 会动态设置 `app-t3code-agents.slice`。在其父级 `app-t3code.slice` 设置
  MemoryHigh=19G 和 MemoryMax=22G，覆盖所有子任务的合计用量。
  超过高水位时优先在该组内回收，硬上限可能触发组内 OOM。
  Docker 和 k3s 创建在其他组内的容器不计入这里。
- `t3code.service` 与上述组同级。沿 user.slice → user-1000.slice →
  user@1000.service → app.slice → t3code.service 设置 MemoryLow=2G。
  这是尽力保护，无法保证独占内存或消除宿主机 I/O 争用。
- 脚本在用量达到目标高水位时拒绝安装，先等待构建结束并释放空闲守护进程。
  脚本同步写入当前启动周期的运行时属性，避免 daemon-reload 后内核仍保留旧值。
  重启后复查，尤其是在 T3 更新或改变分组之后。

```bash
app=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice
cat "$app"/app-t3code.slice/memory.{current,high,max,events}
cat "$app"/t3code.service/memory.low
systemctl --user show app-t3code.slice t3code.service -p DropInPaths -p ControlGroup
t3 connect status
```

回滚时仅移除脚本安装的三个系统级和三个用户级 80-t3-*.conf 文件，
依次执行 `sudo systemctl daemon-reload` 和 `systemctl --user daemon-reload`。
运行时属性保留到重启。若需立即回滚，使用 set-property --runtime 将上述五层的 MemoryLow 恢复为原值（T3 为 1536M，其他为 0），并将 app-t3code.slice 的 MemoryHigh 和 MemoryMax 恢复为 infinity。保留整机预算和 T3 原有配置。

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
