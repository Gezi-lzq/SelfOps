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

## Gradle 并发预算

使用 debian 登录后在 SelfOps 根目录运行 `bash dev/dev-machine/system-protection/apply-gradle-limits.sh`。
安装脚本在默认 Gradle 用户目录建立两个软链接，遇到其他配置会拒绝覆盖。
它适用于该用户的 Gradle CLI、Wrapper 和调用 Wrapper 的 just 任务。
另设 GRADLE_USER_HOME 或使用 -g 的构建需自行加载配置。

- 默认每次构建 8 个 Worker，开启项目间并行，AutoMQ Scala 后端使用 4 个线程。
  新守护进程空闲 15 分钟后退出。显式 CLI 参数可覆盖 Gradle 默认值。
- AutoMQ 默认 maxParallelForks=2。初始化脚本在项目求值结束后将标准 Test 任务的
  并行 fork 数限制为至多 2，保留已设置的单进程测试。该值按任务计算，
  不限制测试内部线程、独立 JavaExec 或容器。
- 同一 T3CODE_THREAD_ID（缺失时使用 CODEX_THREAD_ID）下的顶层构建共享文件锁。
  另一次调用最多等 120 秒，超时则报错，原构建继续。不同线程之间不互斥。
  等待方可能已经启动守护进程。锁在构建结束时释放，进程退出也会释放。
  不要在构建中递归启动独立的 Wrapper。包含构建由外层持锁。
  为兼容配置缓存，显式启用 configuration cache 时跳过线程锁。
  非 Agent 会话没有线程 ID 时只应用并发默认值和 Test 限制。
- 这些设置不限制跨线程的 Gradle 总进程数。总内存仍由 T3 Agent cgroup 限制。

验证时在 AutoMQ 根目录执行 `./gradlew --offline :clients:classes`，
检查输出包含 `maxParallelForks=2, maxScalacThreads=4`。
使用相同的测试线程 ID 启动两个独立构建，后者应输出 `SelfOps: waiting`。
回滚时确认链接指向本目录下的 gradle 文件后，仅移除
`~/.gradle/gradle.properties` 和 `~/.gradle/init.d/selfops.gradle` 两个链接。

## T3 自动监控与保护

使用 debian 账户运行 `bash dev/dev-machine/system-protection/apply-t3-guard.sh`。
安装脚本验证单元和测试、检查 Gradle 链接，再安装用户定时器。依赖已启用的
linger、固定的 SelfOps 路径及 T3 本机端口 3773。更新单元文件后重新运行脚本。

每 30 秒检查一次本机 HTTP、user.slice 及 app-t3code.slice 的内存占用、
PSI avg10 和 memory.events 增量。空 Agent 组可消失。重启、cgroup 重建
或超过 75 秒的采样间隔不会把累计事件当成新增事件。

- HTTP 非 200、耗时至少 1 秒（2 秒超时），或任一组出现压力，
  连续 3 次异常后写用户 journal 警告。新增 oom 或 oom_kill 立即告警。
  压力指 full ≥ 5%、some ≥ 15%、新增 high ≥ 100 次或新增 max 事件。
  告警快照列出占用最大的三个 Agent scope，不采集命令行、环境或响应正文。
- 只有 Agent 组连续 3 次达到 MemoryHigh 的 95% 且同时出现该组压力，
  才暂缓新的 Agent Gradle 构建。两个连续样本不再满足条件后解除。
  hold 有效期 90 秒，保护期间每次采样续期。等待最多 90 秒，仍有压力时
  本次新构建报错退出。已有构建、T3 和其他服务不被终止、冻结或重启。
- 保护沿用上面的线程锁适用范围，作用于所有符合条件的新 Agent 构建。
  初始化脚本运行时 JVM 可能已启动。它不能回收已有进程内存，也不拦截其他工具。
  HTTP 检查仅覆盖本机服务。远端不可达时仍需核对 `t3 connect status`。
  告警仅在本机保留，无外部推送。

```bash
systemctl --user list-timers t3-guard.timer
journalctl --user -u t3-guard.service -p warning --since today
cd ~/.local/state/selfops/t3-guard
cat latest.json
# 首次触发后才有历史快照
cat last-alert.json
```

暂停保护时执行 `systemctl --user disable --now t3-guard.timer`，
再执行 `systemctl --user stop t3-guard.service`，等待标记过期或删除
`~/.local/state/selfops/t3-guard/hold`。重新启用时执行
`systemctl --user enable --now t3-guard.timer`。
