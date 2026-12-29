# 开发机目标状态

最近核对：2026-12-29

目标：把 `gezi-dev` 作为长期个人开发机，用 SelfOps 记录配置、依赖和关键变更。

## 机器

- VM：`gezi-dev` / VMID `240`
- PVE 节点：`pve1`
- SSH：`ssh gezi-dev`
- IP：`10.1.0.240/24`
- 系统：Debian 13.5
- 规格：16 cores / 64 GiB
- 系统盘：100 GiB
- 独占 NVMe：Samsung 990 PRO 1 TB

## 用户

- 默认操作用户：`debian`
- `root` 仅用于系统恢复和底层管理
- Docker、kubectl、代码开发都应由 `debian` 执行

## 目录

```text
/home/debian/
├── SelfOps/        # 管理仓库
├── work/           # 代码和开发工作区
└── automq-workspace -> /data/home/debian/automq-workspace

/data/
├── home/debian/automq-workspace/ # AutoMQ 开发工作区实际数据
├── docker/         # Docker data-root
├── containerd/     # system containerd image/snapshot data
├── k3s/            # k3s data-dir
├── services/       # 服务定义
├── volumes/        # 服务数据
├── backups/        # 备份
└── scratch/        # 临时实验
```

## 依赖

应由 SelfOps 记录和管理：

- `mise`
- 基础开发工具：`git`、`curl`、`build-essential` 等
- Docker / Compose / Buildx
- NetBird
- `mihomo` 直接从单个机场订阅同步节点，本机维护 TUN、DNS 和分流规则。AI 手动选定已核验的台湾住宅出口。节点失效或被移除时拒绝连接，不自动切换。
- k3s
- base CLI：`kubectl`、`helm`、`k9s`、`stern`、`jq`、`yq`、`rg`、`fd`、`fzf`、`tmux`、`gh`
- lab CLI：`cloudflared`、`sops`、`age`、`restic`、`rclone`
- 业务 CLI：`lark-cli`
- AI 模型网关使用 [Magpie](./magpie/)。
- apt 工具：`htop`、`ncdu`
- 后续可选：`cloudflare-tunnel-ingress-controller`、`metrics-server`、`cert-manager`

其中 base CLI、lab CLI 和 `lark-cli` 优先由 `dev/environment/config.toml` 的 `mise` 全局配置管理。
`lark-cli` 作为 `npm:@larksuite/cli` 管理；认证状态不写入仓库。
`metrics-server`、`cert-manager` 属于 k3s 集群组件，不作为本机 CLI 安装。

## 运行时约定

- Docker 数据放 `/data/docker`
- system containerd 数据放 `/data/containerd`，避免 image/snapshot 占用系统盘
- Docker 默认 `json-file` 日志限制为 `50m × 3`；journald 上限为 1 GiB，并为系统盘保留 10 GiB 空闲
- `/data/swapfile` 提供 8 GiB Swap，`vm.swappiness=10`
- 聚合内存预算：`user.slice` 高水位 26 GiB / 硬上限 30 GiB，`system.slice` 高水位 22 GiB / 硬上限 28 GiB；两者 Swap 上限各 1 GiB
- T3 构建隔离：在用户级 `app-t3code.slice` 限制所有下属 Agent 合计 19 GiB 高水位 / 22 GiB 硬上限。对同级 `t3code.service` 和每层祖先设置 2 GiB 的尽力保护，保留远程管理能力。
- Gradle 默认 8 个 Worker、开启项目间并行，标准 Test 任务最多 2 个并行 fork，AutoMQ Scala 后端 4 线程，守护进程空闲 15 分钟回收。同一 Agent 线程的普通顶层构建排队。
- 每 30 秒监控 T3 本机响应、用户和 Agent 内存压力。持续异常写入用户 journal，持续高压且接近 Agent 高水位时暂缓新的 Agent Gradle 构建，自动解除，不中断已有任务。
- tmpfs 上限：`/tmp` 4 GiB，`/dev/shm` 2 GiB
- NetBird 与 QEMU Guest Agent 使用 `OOMScoreAdjust=-750`；OpenSSH 保留自身更强的 OOM 保护
- k3s 数据放 `/data/k3s`
- k3s PVC/local-path 数据放 `/data/volumes/k3s`
- AutoMQ 开发工作区实际数据放 `/data/home/debian/automq-workspace`，并通过
  `/home/debian/automq-workspace` symlink 保持兼容路径
- 长期服务定义放 `/data/services` 或纳入 SelfOps
- 大块数据不要放 100 GiB 系统盘
- 敏感信息不写入仓库

## Cloud Storage

- 通过 `dev/dev-machine/cloud-storage` 维护 Agent 文件上传和异地备份约定。
- 当前目标 provider 为 Google Drive；上传和备份默认通过 `rclone` 直接传输，不依赖挂载路径，也不增加 mise wrapper。
- rclone remote 计划命名为 `gdrive`，机器远端根目录为 `gdrive:gezi-dev/`。
- `uploads/` 用于按需上传，`backups/` 用于固定目标的覆盖式备份。
- 单文件默认使用 `rclone copyto`，目录默认使用 `rclone copy`；不会默认使用带远端删除语义的 `rclone sync`。
- 定期备份按明确的源目录分别建立 systemd user service/timer，不自动备份整个 Home。
- 可选将 `gdrive:gezi-dev` 挂载到 `/home/debian/Drive`；VFS 缓存放 `/data/scratch`，mount service 默认不启用。
- OAuth token、remote 配置和其他凭证仅保存在本机，不写入 SelfOps。

## k3s

- 用作单机开发集群
- 保留默认 Traefik
- 使用默认 local-path-provisioner，不上 Longhorn
- StorageClass 支持本地 dev/test StatefulSet 和 PVC
- 重要数据靠应用级备份或手动导出，不依赖存储层高可用

## 访问方式

- Nowledge Mem 客户端在本机优先走 localhost，其他设备和接入内网的 CLI、CI 优先走 NetBird，使用 Mem API key 鉴权。
- 私有访问：NetBird 访问 `gezi-dev` 和 Traefik 暴露的服务
- kubectl：后续通过 NetBird IP / DNS 访问 k3s API
- Named Tunnel 提供 Ducter（`ducter.gezi.fyi`，原生设备配对）、Mem Web、REST、MCP 和 Magpie Web，不接入模型网关。公网 MCP 使用 `https://mem.gezi.fyi/mcp` 或 `https://mem.gezi.fyi/remote-api/mcp/`，通过 Streamable HTTP 连接，以 Mem API key 作为 Bearer Token。上述服务均由应用自身鉴权，不叠加 Cloudflare Access。
- Ovis 使用 Herdr Core 运行终端。通过同一 Named Tunnel 的 `ovis.gezi.fyi` 使用浏览器，单独启用 Google 单账号 Access 和回源 JWT 校验。
- 订阅聚合服务（`dev/dev-machine/proxy`）通过 Named Tunnel 暴露 `proxy.gezi.fyi`，回源 `127.0.0.1:8980`，应用自身用 URL 路径 token 鉴权，不叠加 Cloudflare Access。macOS 和手机可订阅公网链接。本机 Mihomo 独立运行。
- 现有公网入口由主机上的 Named Tunnel 承载。仅在需要从 k3s Ingress 管理路由时评估 `cloudflare-tunnel-ingress-controller`
- 不默认把 k3s Pod CIDR / Service CIDR 发布到 NetBird

Ingress 约定：

- Traefik 作为默认内网入口
- Cloudflare Tunnel Ingress Controller 只用于需要公网域名的服务
- Cloudflare token 等敏感信息只放 Kubernetes Secret，不写入仓库

## 扩容

当前规格为 16 cores / 64 GiB，2026-12-16 已从 32 GiB 扩容。

扩容后仍保留聚合内存与 tmpfs 预算，避免单个任务耗尽整机内存。CPU 暂不优先扩；如后续再次持续触顶，先确认是否是合法负载，再调整规格或预算。

## T3 Code 会话同步

保留官方 Hook，每 10 分钟通过 nmem CLI 补偿同步 Codex、Claude Code、Pi 和 Antigravity 的新增和更新会话。按原生 ID 去重，失败重试，检测 Codex Stop Hook 信任状态，告警写入用户 journal。
