# 开发机当前状态

日期：2026-12-16

## 当前状态

- VM：`gezi-dev` / VMID `240`
- 规格：16 cores / 64 GiB
- 默认用户：`debian`
- 系统盘：`/dev/sda1` 挂载 `/`
- 独占 NVMe：`/dev/nvme0n1` 挂载 `/data`
- SelfOps：`/home/debian/SelfOps`
- Docker data-root：`/data/docker`
- Docker Engine/CLI：`29.8.1`；containerd：`2.3.6`；Compose：`5.5.1`；Buildx：`0.37.1`
- system containerd root：`/data/containerd`
- Docker 默认日志：`json-file`，`max-size=50m`、`max-file=3`、压缩开启
- 系统保护：`/data/swapfile` 8 GiB、`vm.swappiness=10`、journald 上限 1 GiB/保留系统盘 10 GiB 空闲
- 聚合内存预算：`user.slice` 高水位 26 GiB / 硬上限 30 GiB，`system.slice` 高水位 22 GiB / 硬上限 28 GiB；两者 Swap 上限各 1 GiB
- tmpfs 上限：`/tmp` 4 GiB，`/dev/shm` 2 GiB
- 管理通道 OOM 保护：NetBird 与 QEMU Guest Agent 为 `-750`；OpenSSH 进程保留自身 `-1000`
- k3s data-dir：`/data/k3s`
- k3s local-path：`/data/volumes/k3s`
- AutoMQ workspace：`/home/debian/automq-workspace` symlink 到
  `/data/home/debian/automq-workspace`
- AutoMQ workspace 迁移前回滚副本：
  `/home/debian/automq-workspace.pre-data-move-20260727`
- k3s 版本：`v1.35.5+k3s1`
- kubectl 版本：`1.36.5`，与 k3s API Server 保持一个 minor 以内
- k3s 节点状态：`Ready`
- CLIProxyAPI 版本：`7.1.56`
- CLIProxyAPI 安装目录：`/home/debian/cliproxyapi`
- CLIProxyAPI 配置：`/home/debian/cliproxyapi/config.yaml`
- CLIProxyAPI 管理密钥文件：`/home/debian/cliproxyapi/.management-secret`，权限 `600`，不提交仓库
- CLIProxyAPI 监听：`0.0.0.0:8317`
- CLIProxyAPI systemd user service：`cliproxyapi.service`，当前运行中，尚未 enable
- magpie CLI：`/home/debian/.local/bin/magpie`（版本 `0.1.7773`，2026-12-26 核实）；systemd user service `magpie.service` 已启用并运行；API 监听 `*:3425`，Web 管理页监听 `127.0.0.1:3430`；Kiro 通过 `dev/dev-machine/magpie/plugins/kiro-local` 本地插件运行，请求不发送 `modelId`；Claude Code 当前直接使用 `codex/gpt-6-luna`，Codex 使用 `gpt-6.2-sol`，Pi 使用 `magpie/gpt-6-sol`；已建立 `group/openrouter-free`，按顺序使用 4 个 OpenRouter 免费模型，仅手动选择，不替换现有 agent 路由；Web Search 当前按顺序使用 You.com（无 key，Magpie 标注每日 100 次）和 Firecrawl（key 仅保存在本机 Magpie 配置）
- Obelisk CLI 版本：`0.2.5`
- Obelisk 索引：`/home/debian/.obelisk/obelisk.sqlite`，数据源为本机 Claude Code 与 Codex transcript
- Obelisk agent skill：全局安装，供各项目按需查询历史证据
- 2026-12-26：GitHub Actions 51958201447 创建 Named Tunnel 等资源，使用独立用户服务 `herdr-web-cloudflared-named.service`。随后 51970505335 更新 Tunnel 配置，移除两个 Access 应用和 Google IdP。Mem 与 Magpie 入口不再要求 Google 登录。
- Magpie Web：`https://magpie.gezi.fyi` 经 Caddy `127.0.0.1:8781` 转发到 `127.0.0.1:3430`，使用 Magpie Web key 登录。`MAGPIE_WEB_URL` 和 `MAGPIE_PUBLIC_URL` 均设为该域名。移除 Access 后用户已确认插件页恢复。
- 开发机公网入口定义：`dev/dev-machine/herdr-web`
- 开发机公网入口服务：
  - `herdr-web-ttyd.service`：本地 `ttyd`，默认监听 `127.0.0.1:7681`
  - `herdr-status.service`：只读手机状态页，默认监听 `127.0.0.1:8765`
  - `herdr-web-proxy.service`：本地 Caddy path router，监听 `127.0.0.1:8780`，作为主要公网反向代理出口
  - `herdr-web-ngrok.service`：通过 ngrok 暴露 Caddy router
- `ducter.service`：Ducter [`0.1.301+gezi.1`](https://github.com/Gezi-lzq/ducter/releases/tag/v0.1.301%2Bgezi.1)（2026-12-27，Linux x64，`3665463`），监听 `127.0.0.1:7777`，数据目录 `~/.ducter`。Named Tunnel 将 `https://ducter.gezi.fyi` 直接转到本机端口，使用原生设备配对。
  - 该 fork 修复飞书 64 位帧 ID 解码和 ACK 精度。此版本跳过本机主程序的夜间更新，保留手动升级、其他工具和 worker 更新。手动切回上游前先确认飞书修复已合入。
  - 原版备份为 `~/.local/state/ducter-backups/ducter-0.1.301-8b79291`。回滚时替换 `~/.local/bin/ducter` 并重启用户服务，再运行下方检查脚本。
  - 2026-12-26：GitHub Actions 51989290527 新增代理 DNS 和回源，51989371374 和 51992453741 确认零变更。新域名为唯一 reach 地址。直连公网配对并收到 WebSocket 消息，匿名 `/ws` 返回 401。旧 ngrok 路径返回 404。
  - 新域名上线后部分出口出现 `ERR_CONNECTION_CLOSED`。升级后仍有失败。18:53 UTC 观察到 Google DNS 的 NXDOMAIN 缓存到期，6 个出口复测通过，用户确认恢复。未确认用户所用解析器。普通 Chrome 已完成配对并收到 WebSocket 消息，测试设备已撤销。
  - 检查脚本：`dev/dev-machine/ducter/check.sh`，校验服务/监听范围/文件权限/唯一配对地址/本地与公网健康检查及匿名拒绝，运行全绿。
  - `herdr-web-cloudflared.service`：可选 Cloudflare quick tunnel，绕开 ngrok pooling
  - 2026-12-26：从 8780 移除 Magpie 和 Nowledge Mem 路由及首页入口。ngrok 旧路径返回 404，Ducter 随后独立迁出，保留 Herdr。Magpie 模型网关仍监听 `*:3425`，未接入 Named Tunnel。
  - 本机环境文件：`/home/debian/.config/selfops/herdr-web.env`，不提交仓库
  - 当前 ngrok URL：`https://dichroiscopic-joella-declinate.ngrok-free.dev`
- `ttyd` 版本：`1.7.7-40e79c7`，由 `mise` 管理
- `caddy` 版本：`v2.11.4`，由 `mise` 管理
- `ngrok` 版本：`3.39.8`，安装到 `/home/debian/.local/bin/ngrok`
- `cloudflared` 版本：`2026.9.3`，由 `mise` 管理
- Mihomo：`mihomo.service` 已启用并运行，订阅由 `mihomo-subscription.timer` 每 6 小时检查
  - 订阅密钥：`/etc/mihomo/subscription.env`，权限 `600`，不提交仓库
  - 不注入 NetBird 专用规则；NetBird 公网流量由订阅原有规则决定
  - 订阅仅轮换代理入口域名时，最多每 24 小时应用并重启一次；实质配置变化立即应用
  - 2026-07-25 验证：NetBird Management、Signal、STUN/TURN 和 Relay TCP/UDP 均命中订阅默认代理策略
- Cloud storage：`dev/dev-machine/cloud-storage`
  - 当前 provider：个人 Google Drive，rclone remote 为 `gdrive`
  - OAuth scope：`drive.file`，未配置 Shared Drive
  - 本机配置：`/home/debian/.config/rclone/rclone.conf`，权限 `600`，不提交仓库
  - 远端目录：`gdrive:gezi-dev/uploads/`、`gdrive:gezi-dev/backups/`
  - 单文件上传与 MD5 校验已通过，`_smoke` 测试对象已清理
  - 已安装 `fuse3 3.17.2`，`/dev/fuse` 和 `/usr/bin/fusermount3` 可用
  - 可选挂载点：`/home/debian/Drive`；VFS 缓存：`/data/scratch/rclone-cache/gdrive`
  - `cloud-storage-gdrive-mount.service` 已完成启动、读取、写入、远端 MD5、删除和卸载验证；当前未运行且尚未 enable
  - 当前使用 rclone 公共 OAuth client，验证时遇到共享 API 配额限流
  - `cloud-storage-codex-sessions-backup.timer` 已配置为每 4 小时备份 Codex sessions、
    archived sessions 和会话索引到 `gdrive:gezi-dev/backups/codex/`；采用增量覆盖，不删除远端多余文件
  - `cloud-storage-nowledge-mem-backup.timer` 已配置为每 6 小时生成 Nowledge Mem 可移植应用层导出，
    并覆盖上传到 `gdrive:gezi-dev/backups/nowledge-mem/nowledge-mem-latest.zip`；首次导出、ZIP 完整性和远端 MD5 已验证
- rclone 版本：`1.75.1`，由 `mise` 管理
- Google Cloud CLI 版本：`586.0.0`，由 apt 管理
- Nowledge Mem Docker deploy：`/home/debian/nowledge-mem/community/docker`
  - 容器：`nowledge-mem`，2026-12-23 升级至 `0.10.136`，本机和 Web API 主题索引均通过验证。
  - 定时备份直接调用容器内的 `/data/export`，校验 ZIP 后再上传，避免依赖 Compose 的 `.env` 读取权限。
  - Web Wiki 的相关记忆优先使用 `top_memories`，缺少代表性记忆时才查询最近记录。未改动图谱。仅验证过 0.10.136。
  - 复现时在原版服务运行期间进入部署目录，执行 `python3 ~/SelfOps/dev/dev-machine/nmem-wiki.py`。将生成文件通过 `compose.local.yaml` 的 `mem.volumes` 以 `./knowledge-wiki-view-YjzxSoxA.js:/usr/local/share/nowledge-mem/web-dist/assets/knowledge-wiki-view-YjzxSoxA.js:ro` 挂载。回退时仅移除这一挂载。
  - 应用或回退时执行 `NOWLEDGE_COMPOSE_PROJECT_DIR=$PWD docker compose -p docker -f compose.yaml -f compose.updater.yaml -f compose.local.yaml up -d --no-deps --pull never --wait mem`。强制刷新后比对主题列表与索引的代表性记忆。升级后若资源文件名变化，旧挂载不会生效，需重新验证。
  - nmem LLM provider 当前使用本机 Magpie：容器通过 `host.docker.internal:3425` 访问宿主机 `magpie`，映射由该部署目录的 `compose.local.yaml` 提供；API key 仅保存在服务配置中
  - controller：`nmemctl 2.4.0`
  - Docker 发布 `0.0.0.0:14242` 和 `[::]:14242`。内置 Access Anywhere 已停止，自动启动关闭。独立 Named Tunnel 提供 Web、REST 和 MCP。
  - 2026-12-26：GitHub Actions 51987241974 移除 Mem MCP 的 404 规则，51987354828 确认无剩余变更。更新器同期将 Mem 升至 `0.10.145`。公网 `/mcp` 和 `/remote-api/mcp/` 匿名初始化返回 401，使用 Mem API key 初始化和 `tools/list` 均返回 200，各列出 76 个工具。
  - auto-update sidecar：`nowledge-mem-updater`，当前 enabled/running/healthy
  - 容器内存上限：`mem_limit: 8g`
  - Kuzu buffer pool：`NOWLEDGE_KUZU_BUFFER_POOL_SIZE=2GB`
  - 本机 overlay：compose.local.yaml，通过 .nmemctl-state 与 compose.updater.yaml 一起持久加载

## 已完成
  - 2026-09-28：已从 0.10.76 升级到 0.10.85，CLI 从 0.10.82 升级到 0.10.88；验证服务 healthy、数据库连接、embedding 未降级、nmem doctor 全部通过。
  - 2026-09-28：nmem 服务继续升级到 0.10.89；Docker/containerd、NetBird、Google Cloud CLI 和 20 项 mise 工具升级完成，服务与连接验证通过。

- 安装并配置 `mise` 开发环境
- 安装并接入 NetBird：`gezi-dev.netbird.cloud`，版本 `0.79.0`
- 安装 Docker / Compose / Buildx
- 确认目标目录模型：`/home/debian + /data`
- 将 NVMe 从 `/root` 改挂到 `/data`
- 将 SelfOps 迁到 `/home/debian/SelfOps`
- 将 Docker data-root 迁到 `/data/docker`
- 将 system containerd root 从 `/var/lib/containerd` 迁到 `/data/containerd`，释放系统盘约 16 GiB
- 配置 Docker/journald 日志上限、8 GiB Swap 和管理通道 OOM 保护；配置位于 `dev/dev-machine/system-protection`
- 配置聚合 cgroup 内存/交换预算与 tmpfs 上限；配置与幂等应用脚本位于 `dev/dev-machine/system-protection`
- 将 `automq-workspace` 实际数据迁到 `/data/home/debian/automq-workspace`，
  保留 `/home/debian/automq-workspace` 兼容路径
- 通过 `mise` 安装 base CLI 和 lab CLI
- 通过 `mise` 安装 Terraform，版本 `1.13.3`
- 通过 `mise` 安装 `just`，版本 `1.58.0`
- 通过 apt 安装 `htop`、`ncdu`、`rsync`
- 配置 `gh` 登录 GitHub，并启用 git credential helper
  - 登录用户：`Gezi-lzq`
  - token scope 包含 `repo`
- 配置 GitHub SSH over 443
  - SSH Host：`github.com` -> `ssh.github.com:443`
  - SSH 用户：`git`
  - IdentityFile：`~/.ssh/id_ed25519_github`
  - 已添加 `ssh.github.com:443` known_hosts
  - `ssh -T git@github.com` 已验证为 `Gezi-lzq`
  - 已移除 GitHub SSH 到 HTTPS 的全局 rewrite
- 配置 Git 身份与自动签名
  - `user.name`：`Gezi-lzq`
  - `user.email`：`lzqtxwd@gmail.com`
  - 签名方式：SSH signing
  - `gpg.format`：`ssh`
  - `user.signingkey`：`~/.ssh/id_ed25519_github.pub`
  - `gpg.ssh.allowedSignersFile`：`~/.config/git/allowed_signers`
  - `commit.gpgsign`：`true`
  - 非交互 signed commit 已验证为 `Good "git" signature`
- Claude Code 版本：`2.1.312`，由 `mise`/npm 管理，native Linux binary 已验证
- 安装并配置 Codex CLI，版本 `0.165.0`
  - 配置位置：`/home/debian/.codex/config.toml`
  - Codex app-server daemon：`0.165.0`，通过 `codex app-server daemon bootstrap` 管理
  - Mailroom 的 systemd PATH 优先使用 mise 安装的 Codex `0.165.0`；Pager 握手曾验证，本轮更新后未重测
  - provider：本机私有 `custom` provider（endpoint 与 bearer token 仅保存在本机配置）
  - 使用 HTTP Responses，关闭 WebSocket
  - 2026-07-27 恢复被意外覆盖的本地配置后，真实模型 smoke test 返回 `ok`
- 安装 Google Antigravity CLI，版本 `1.1.2`
  - 官方安装方式：`https://antigravity.google/cli/install.sh`
  - 二进制：`/home/debian/.local/bin/agy`
  - 更新方式：CLI 内置自更新，也可执行 `agy update`
  - `agy --version` 与 login shell PATH 已验证；首次 Google 登录尚未执行
- 部署并升级 Nowledge Mem Docker server
  - deploy 目录：`/home/debian/nowledge-mem/community/docker`
  - 已通过 `git -C /home/debian/nowledge-mem/community pull --ff-only` 更新 operator stack
  - 已通过 `./nmemctl upgrade 0.10.14` 从 `0.10.11` 升级到 `0.10.14`
  - 验证：`./nmemctl status` 显示 `/livez` OK、Pro license active、image/binary `0.10.14`
  - 验证：`/health` 返回 `status=ok`、`version=0.10.14`、build `842fe4e75497`
  - API key、license、device identity 保留在 deploy 目录 `config/`，不写入仓库
  - 修复 4GiB 内存上限下 Kuzu buffer pool 打满导致 `/health` error、database disconnected 的问题：将 `mem_limit` 调整为 `8g`，并显式设置 `NOWLEDGE_KUZU_BUFFER_POOL_SIZE=2GB`
  - 本机 overlay：compose.local.yaml，通过 .nmemctl-state 与 compose.updater.yaml 一起持久加载
  - 验证：恢复后 `/health` 返回 `status=ok`、`database_connected=true`、`services_ready=true`、`buffer_pool_current_mb=2048`，容器内存约 `1.52GiB / 8GiB`
  - 2026-08-13：已从 `0.10.53` 升级到 `0.10.54`，验证 `/livez`、Pro license、数据库和 ontology 查询正常；数据目录保持不变
  - 2026-08-15：已从 `0.10.54` 升级到 `0.10.63`，验证 `/livez`、`/health`、Pro license、数据库连接、8 GiB 容器限制和 2 GB Kuzu buffer pool 正常；数据目录保持不变
  - 2026-08-25：已从 `0.10.63` 升级到 `0.10.67`，验证 `/livez`、`/health`、Pro license、数据库连接、8 GiB 容器限制和 2 GB Kuzu buffer pool 正常；数据目录和本地 overlay 保持不变
  - 2026-08-27：已从 `0.10.67` 升级到 `0.10.70`，验证 `/livez`、`/health`、Pro license、数据库连接、8 GiB 容器限制和 2 GB Kuzu buffer pool 正常；数据目录和本地 overlay 保持不变
  - 2026-08-28：已从 `0.10.70` 升级到 `0.10.73`，验证 `/livez`、`/health`、Pro license、数据库连接、8 GiB 容器限制和 2 GB Kuzu buffer pool 正常；数据目录和本地 overlay 保持不变
  - 2026-09-02：已从 `0.10.73` 升级到 `0.10.75`，验证 `/livez`、容器健康、Pro license、数据库查询、8 GiB 容器限制和 2 GB Kuzu buffer pool 正常；数据目录和本地 overlay 保持不变
  - 2026-09-04：已从 `0.10.75` 升级到 `0.10.76`，验证 `/livez`、`/health`、容器健康、Pro license、数据库连接、8 GiB 容器限制和 2 GB Kuzu buffer pool 正常；数据目录和本地 overlay 保持不变
- 安装并配置 Nowledge Mem for Codex CLI
  - 参考文档：`https://mem.nowledge.co/docs/integrations/codex-cli.mdx`
  - `nmem` CLI：`0.10.139`
  - 安装方式：`uv tool install nmem-cli --upgrade`
  - nmem client：连接 `http://127.0.0.1:14242`。2026-12-26 已轮换容器 API key 并同步本机客户端，配置权限为 `0600`。轮换后用 `nmem --json status` 和记忆搜索验证。
  - nmem config：`/home/debian/.nowledge-mem/config.json`
  - Codex marketplace：`nowledge-community` -> `https://github.com/nowledge-co/community.git`
  - Codex plugin：`nowledge-mem@nowledge-community`，版本 `0.1.37`，已 enabled
  - Codex MCP：`nowledge-mem` -> `http://10.1.0.240:14242/mcp`，已 enabled
  - Stop hook：`/home/debian/.codex/hooks/nowledge-mem-stop-save.py`
  - hooks config：`/home/debian/.codex/hooks.json`
  - plugin Stop hook：`nowledge-mem@nowledge-community:hooks/hooks.json:stop:0:0` 已 disabled；保留 fallback Stop hook，避免 `PLUGIN_ROOT` 缺失导致重复保存或 hook 127
  - 2026-12-26 验证：CLI `0.10.139` / server `0.10.143`，本机状态检查、记忆搜索和写入通过。NetBird 当时没有在线对端，未验证跨设备访问。
  - 2026-08-13：Codex `custom` provider 的 Responses 请求曾返回 `426 WebSocket upgrade required`，导致宿主泛化提示模型不支持 tool calling；已将 `~/.codex/config.toml` 中该 provider 的 `supports_websockets` 设为 `true`，新 Codex 进程已成功调用 Nowledge Mem MCP `memory_search`
- 安装并认证 `lark-cli`，版本 `1.0.100`
  - 管理方式：`mise` npm backend（`npm:@larksuite/cli`）
  - bot 身份：ready
  - user 身份：ready；token 到期会自动续期，`refreshExpiresAt` 到 2027-01-01，若该窗口内无 user API 调用则需重跑 `lark-cli auth`
- 安装并认证 `lody`，版本 `0.108.1`（2026-10-29 更新）
  - Node.js 更新至 `26.13.0`，满足 Lody 的最低版本要求
  - 支持 Lody remote previews（机器协议能力 `previewControl`）
  - Lody 管理的 Codex runtime：`0.156.0`；机器级 Codex CLI 为 `0.165.0`
  - 管理方式：`mise` npm backend（`npm:lody`）
  - 登录用户：`Gezi-lzq (lzqtxwd@gmail.com)`
  - 机器名：`gezi-dev`
  - Machine ID：`222e26e23c99426783f1393aa1486a1f`
  - daemon：`lody daemon`，当前运行中，`Connectivity: online`
  - 本地认证状态保存在用户目录，不写入仓库
  - 首次安装后已对 `better-sqlite3` 执行 `npm rebuild`，生成 Node 26 可用的原生 binding
- 安装 Lark agent skills 到 `.agents`
  - 来源：`larksuite/cli`
  - 生效目录：`/home/debian/.agents/skills`
  - 安装方式：`npx skills add larksuite/cli -g -y`
  - 当前数量：`26`
- 安装并配置 CLIProxyAPI，版本 `7.1.56`
  - 安装方式：官方 Linux installer
  - 安装目录：`/home/debian/cliproxyapi`
  - release asset：`CLIProxyAPI_7.1.56_linux_amd64.tar.gz`
  - asset variant：`default`
  - config：`/home/debian/cliproxyapi/config.yaml`
  - 已生成本地 API key，但不写入 SelfOps
  - 已删除示例占位 API key
  - `host` 已改为 `0.0.0.0`，允许通过 NetBird 域名访问
  - `remote-management.allow-remote` 已开启
  - 已设置 `remote-management.secret-key`，明文管理密钥不写入 SelfOps
  - 明文管理密钥仅保存在 `/home/debian/cliproxyapi/.management-secret`
  - systemd user service：`/home/debian/.config/systemd/user/cliproxyapi.service`
  - 验证：`cli-proxy-api` 可执行文件输出版本 `7.1.56`
  - 已启动 `cliproxyapi.service`
  - 验证：服务日志显示监听 `0.0.0.0:8317`
  - 验证：`/management.html` GET 返回 HTTP 200
  - 验证：`/v0/management/debug` 使用管理密钥返回 `{"debug":false}`
- 安装并配置 Multica CLI，版本 `0.6.1`（2026-10-06 由 `0.3.17` 升级；`sudo multica update` 替换 `/usr/local/bin/multica`，二进制属主转为 `root:root`）
  - server_url：`https://api.multica.ai`
  - app_url：`https://multica.ai`
  - 登录用户：`zhenqi Li (lzqtxwd@gmail.com)`
  - Workspace：`Gezi`（旧 `lzqtxwd's Workspace` 已手动清理删除）
  - Workspace ID：`21dbdc57-82a4-47eb-b981-2e06b04a6e46`
  - daemon 由 systemd user service 管理：`~/.config/systemd/user/multica.service`
  - 已启用 `loginctl enable-linger debian`
  - systemd PATH 包含 mise Node 目录，确保 daemon 能找到 `codex`
  - 当前 Agents：`antigravity, claude, codex, kiro`
  - 当前 Workspaces：`1`
  - 0.6.x daemon 自带 auto-update（6h）与 auto-reload（监听二进制变更，10min），支持热更新
  - repo cache 已能通过 GitHub SSH 访问 `AutoMQ/automq`、`AutoMQ/automqbox`、`AutoMQ/automq-kafka-enterprise`
- 安装 Matt Pocock skills 到 `.agents`
  - 来源：`https://github.com/mattpocock/skills`
  - 源仓库：`/home/debian/.agents/sources/mattpocock-skills`
  - 生效目录：`/home/debian/.agents/skills`
  - 安装方式：参考上游 `scripts/link-skills.sh` 的筛选规则，非 deprecated skills 复制为本地缓存目录
  - 当前 commit：`be55a79`
  - 当前数量：`25`
  - 旧 symlink 目录备份：`/home/debian/.agents/skills.symlink-backup-20260607`
- 创建 `/home/debian/work`
- 为 `/data/services`、`/data/backups` 添加 README
- 部署单机 k3s，data-dir 使用 `/data/k3s`
- 配置 k3s local-path 数据目录为 `/data/volumes/k3s`
- 保留 Traefik 作为默认 Ingress
- 验证 local-path PVC：
  - smoke Pod 输出 `ok`
  - PVC 目录创建在 `/data/volumes/k3s`
  - 删除 Namespace 后测试目录已回收
- 完成 k3s 最小应用实验：
  - Ingress smoke app 可通过 Traefik + NetBird IP 访问
  - Redis StatefulSet 可使用 local-path PVC
  - 删除 StatefulSet 后 PVC 会保留，需显式删除 PVC 或 Namespace
  - 删除 PVC 后 `/data/volumes/k3s` 测试目录会回收
- 已退役 k3s 应用：`homepage`
  - 原用途：开发机入口页
  - 退役原因：作用不大，当前不再维护该入口页
  - 已从本机 k3s 删除 `homepage` namespace、Deployment、Service、Ingress、ConfigMap
  - 已删除仓库中的 `dev/dev-machine/k3s/apps/homepage` manifests
  - 该服务无 PVC，无持久数据需要清理
- NetBird Reverse Proxy 试验已退役：
  - 结论：访问体验偏卡，当前不采用
  - 已删除仓库中的 `dev/dev-machine/terraform/netbird` 配置
- `Homepage` 相关 Ingress 和 `HOMEPAGE_ALLOWED_HOSTS` 配置已随应用退役删除
- 添加开发机公网 Caddy router 声明：
  - 目录：`dev/dev-machine/herdr-web`
  - 方式：本机服务只监听 localhost，由 Caddy `127.0.0.1:8780` 按 path 反代，`ngrok` 对外暴露 Caddy
  - 当前主要用途：Herdr 状态页、history、desktop/mobile ttyd 终端
  - 默认浏览器终端命令：`herdr --session browser`
  - 管理入口：`mise run herdr-web:*`
- 安装并验证 Herdr 浏览器入口本地端：
  - `ttyd` 已通过 `mise install ttyd` 安装
  - `caddy` 已通过 `mise install caddy` 安装
  - `ngrok` 已通过 `mise run herdr-web:install-ngrok` 安装
  - `mise run herdr-web:install` 已生成 systemd user units 和本机 env 文件
  - `herdr-web-ttyd.service` 已启动，`http://127.0.0.1:7681` 返回 HTTP 401 basic auth
  - `herdr-web-ttyd-mobile.service` 已启动，`http://127.0.0.1:7682` 返回 HTTP 401 basic auth
  - `herdr-status.service` 已启动，`http://127.0.0.1:8765` 返回 Herdr 状态页
  - `herdr-web-proxy.service` 已启动，`http://127.0.0.1:8780/` 返回状态页，`/terminal/` 和
    `/terminal-mobile/` 返回 ttyd
  - `ngrok config add-authtoken` 已配置本机 token
  - `herdr-web-ngrok.service` 已启动；因账号 endpoint 已在线，当前本机 env 设置
    `HERDR_WEB_NGROK_POOLING=true`
  - 公网 URL 当前 path 设计：
    - `/`：gezi-dev 服务 homepage
    - 顶层入口为 `/herdr`
    - Herdr 内部/兼容路径：
      - `/herdr/api.json`：状态 JSON
      - `/herdr/history`：只读可滚动 pane history，适合手机查看当前执行输出
      - `/herdr/terminal/`：ttyd 终端
      - `/herdr/terminal-mobile/`：手机字体配置的 ttyd 终端
      - `/api.json`、`/history`、`/terminal/`、`/terminal-mobile/`：旧链接兼容别名
    - Nowledge Mem 不挂到公网 path；其前端资源使用绝对 `/app/assets` 路径，不适合稳定挂在 Caddy 子路径下
  - 后续新增对外工具时，优先添加到 `dev/dev-machine/herdr-web/Caddyfile` 的 path-specific
    `handle` block，再通过同一个 ngrok URL 暴露
  - 注意：当前 ngrok endpoint 仍存在旧 backend；pooling 下公网请求可能间歇命中旧 backend 并返回
    `ERR_NGROK_3801`。稳定使用前应在 ngrok 侧关闭旧 endpoint，或配置新的静态 endpoint 后关闭 pooling。
- 添加 Cloudflare quick tunnel 备选公网入口：
  - `herdr-web-cloudflared.service` 暴露同一个本地 Caddy router：`http://127.0.0.1:8780`
  - 管理命令：`mise run herdr-web:start-cloudflared`、`mise run herdr-web:cloudflared-url`
  - 用途：当 ngrok 静态 endpoint 因 pooling/旧 backend 不稳定时，提供单 backend 临时公网 URL

## 待完成

- [ ] 有自有域名 / Cloudflare zone 后，再评估 `cloudflare-tunnel-ingress-controller`
- [ ] 为 CLIProxyAPI 执行所需 provider OAuth 登录，例如 Codex、Claude 或 Gemini
- [ ] 需要开机自启时 enable `cliproxyapi.service`


## 2026-10-18 Mihomo DNS 复发与修复

- 北京时间 13:40:44 订阅更新重启 Mihomo 后，Meta 再次成为默认 DNS；缺少显式 DNS 配置导致公网解析 SERVFAIL。
- 此前仅调整 resolvectl 的临时恢复会在 TUN 重建后失效，不能作为持久修复。
- 已为当前配置和订阅更新器补充显式 DNS；重启后验证系统解析、TUN HTTPS、显式 HTTP 代理 HTTPS。
- 更新器增加联网检查、失败回滚、成功配置副本与并发锁；配置及备份仅保存在本机，不提交凭证。

- 北京时间 15:47 补充回归验证：
  - 通过 systemd 触发订阅更新成功；本轮只有入口别名变化，正常按 86400s 策略延后。
  - 临时令 `MIHOMO_SERVER_REFRESH_INTERVAL=0` 运行同一更新器，实际下载、安装配置并重启成功，内置联网检查通过；未持久修改刷新间隔。
  - 再单独重启 Mihomo，清空 resolved 缓存后，公网 DNS 经 Meta 成功，NetBird 私有域名仍经 wt0 成功。
  - 更新后、单独重启后，TUN 与 HTTP 代理请求均返回 204；GitHub API 返回 200，Raft 根路径返回 404（证明 HTTPS 连通，不代表 Raft 业务健康）。
  - 从当前客户端新建 NetBird SSH 连接成功；未验证异地网络连接、整机重启或故障注入回滚。

- 2026-10-18 主节点组改为 fallback，DIRECT 作为最后候选；设置固化到订阅更新器。
  - 健康探测每 60s 一次，超时 5s，检测 Apple success 页面。
  - 验证更新应用、重启与再次更新保留设置；隔离测试的不可达节点自动回退 DIRECT，HTTPS 成功。
  - 未通过停用正式节点测试全部代理失效；直连是否可用仍取决于目的服务与网络。

- 2026-10-18 整体复核与独立 subagent 确认：修正 DIRECT 可用但 Google 不可达时更新器误判并回滚的问题；使用近期同 URL 探测证据及实际联网验证识别降级状态，输出 DEGRADED。
  - 隔离故障、controller 认证、过期/矛盾探测记录拒绝测试通过；更新器已安装，实际更新与重启后正常联网检查通过。
  - 系统服务无 failed；用户 Nowledge Mem 备份任务仍 failed，属于独立待处理问题。本次未改动其权限或数据。

## 2026-11-09 Paseo headless 安装

- 按 Paseo 官方 headless 做法安装 `@getpaseo/cli` 0.16.1，并在 `dev/environment/config.toml` 中固定版本，由 mise 管理。
- 同时安装官方 `paseo` 0.16.1 Debian 桌面包；无图形会话时不启动桌面 Electron 应用。
- 添加 `dev/dev-machine/paseo/systemd/paseo-daemon.service`，以用户服务运行 `paseo daemon run`。
- daemon home 为 `~/.paseo`，只监听 `127.0.0.1:6767`；服务已启用并运行。
- 新的 workspace 管理根目录已准备为 `/data/projects`（项目 checkout）和 `/data/workspaces`（Paseo 新 worktree）；旧的 `/home/debian` 项目和 workspace 暂不迁移。
- `~/.paseo/config.json` 已设置 `worktrees.root=/data/workspaces`，并已重启 daemon 使配置生效；重启保留了现有 terminals。
- 已注册 Paseo project：`SelfOps`，路径 `/home/debian/SelfOps`，project ID `prj_d386b8ea57085150`。
- 当前保留的 Paseo projects：`SelfOps`、`automq-workspace`（`/home/debian/automq-workspace` -> `/data/home/debian/automq-workspace`）、`fluss`、`iceberg`、`pi-mono`。
- 已按 2026-11-09 用户要求移除登记：`nowledge-mem/community`、`magpie`、`automq-topic-view`、`automq-object-wal-cas`、`automqbox`、`trino`、`private-resume-publish`、`resume`、`lakehouse`；只删除 Paseo project metadata，未删除磁盘目录。
- 验证 `paseo --version` 返回 `0.16.1`，`paseo daemon status --json` 显示 daemon running，Claude 与 Codex provider 可用。

## 2026-11-22 数据盘 Project / Workspace 初始化

- 从干净远程仓库创建新的 canonical projects：
  - `/data/projects/automq-workspace`，远程分支 `private/gezi--workspace-overlay`
  - `/data/projects/automq-kafka-enterprise`
  - `/data/projects/automqbox`
  - `/data/projects/automq-playground`
  - `/data/projects/automq-marathon`
  - `/data/projects/automq-benchmark`
- 六个路径已注册为 Paseo projects。旧的同名 projects 仍保留，便于从旧工作区选择性迁移本地提交和未提交内容。
- 创建并验证了一个临时 worktree，实际路径为 `/data/workspaces/1gjn0po7/verify-data-workspace`，验证后已归档并删除。
- `automq-workspace` 旧 checkout 的本地提交和未提交文件未复制到新目录，仍保留在旧路径供人工挑选迁移。

## 2026-11-22 清理旧 Paseo 注册

- 撤销迁移前的旧 `automq-workspace`、`automq-kafka-enterprise`、`automq-benchmark`、`automq-marathon` 和 `~` Project 及其历史 workspace。
- 移除没有 active workspace 的重复 Hive scratch 注册后，为保留中的 Hive PR 6777 worktree 恢复了 Project 与 workspace 登记。
- 旧项目目录和 Paseo 管理的历史 worktree 目录保留在磁盘上，未执行文件删除。

## 2026-11-22 Paseo Project 范围收敛

- Paseo 当前只登记 `/data/projects` 下的六个 AutoMQ Project。
- `SelfOps`、`pi-mono`、`fluss`、`iceberg`、两个 Hive Project 均已撤销 Paseo 注册。
- Hive PR 6777 workspace 已归档。相关仓库和 worktree 文件仍保留在磁盘上。

## 2026-11-22 T3 Code CLI

- 按官方 Linux 安装脚本安装 T3 Code CLI `0.1.11`。
- 可执行文件位于 `~/.t3/runtime/versions/0.1.11/t3`，命令入口为 `~/.local/bin/t3`。
- `t3 --version` 验证通过。
- 当前未安装 T3 后台服务，未开启 T3 Connect 或 LAN 访问；需要使用时运行 `t3 serve`，需要常驻运行时再单独执行 `t3 service install`。

## 2026-11-14 Pi 模型接入

- Pi CLI 版本 `1.5.2`，入口 `~/.local/bin/pi` 指向 `~/.pi/agent/bin/pi`。
- `~/.pi/agent/models.json` 配置 `magpie` provider，复用 Codex 当前网关 `http://127.0.0.1:3425/v1`，使用 `openai-responses` API。
- `~/.pi/agent/settings.json` 默认使用 `magpie/gpt-6-sol`，transport 为 `sse`；模型上下文和输出上限暂用 Pi 默认值 `128000` / `16384`，不是上游能力上限声明。
- 网关凭据从 Codex 当前 provider 复制到 `~/.pi/agent/auth.json`；三份 Pi 配置权限为 `0600`，凭据不入 Git。后续网关密钥轮换时需同步 Pi 凭据。
- 修改前的配置备份位于同目录，后缀为 `.backup-20261114T062047Z`。
- 验证：模型列表可见、认证 `ready`、实际对话返回指定文本；`read` 工具成功读取临时文件并正确返回内容。验证禁用扩展、MCP、skills 和项目上下文，未验证这些集成。


## 2026-11-22 T3 Code / T3 Connect

- 开发机 gezi-dev 已安装 T3 Code CLI 0.1.11，配置为 systemd 用户服务。T3 Connect 已启用，LAN 暴露保持关闭。
- 开发机的 mihomo TUN 曾将 Cloudflare Tunnel 流量送入代理路径，导致 `TLS handshake with edge error: EOF`。已在 `/etc/mihomo/config.yaml` 和 `/usr/local/sbin/update-mihomo-subscription` 的规则中加入 `v2.argotunnel.com`、`argotunnel.com` 的 `DIRECT` 规则。
- 当前开发机验证为 `Tunnel connected · 4 connections · HTTP2`，`mihomo` 与 `t3code` 服务均正常。
- 本地 MacBook 的 Clash Verge TUN 存在相同问题。已在 Clash Verge 当前规则 profile 和活动配置中加入同样的 `DIRECT` 规则，并重载配置。
- 当前 MacBook 验证为 `Tunnel connected · 2 connections · HTTP2`。
- 未记录 T3 Connect 授权码、订阅 URL 或其他凭证。


## 2026-11-22 Linked environments

- MacBook 与 gezi-dev 已建立 T3 Code Linked environments 连接。
- 当前连接可达，权限为 `full-access`，有效期至 2026-12-22。
- 两台机器的 T3 Connect 隧道保持正常，LAN 暴露保持关闭。


## 2026-11-22 T3 Projects 初始化

- gezi-dev 已将以下 `/data/projects` canonical checkout 注册为 T3 Projects：
  - `automq-workspace`
  - `automq-kafka-enterprise`
  - `automqbox`
  - `automq-playground`
  - `automq-marathon`
  - `automq-benchmark`
- 六个 Project 的 T3 Thread 列表当前为空，未接管已有 Thread。
- 默认 provider、权限、worktree 和项目动作脚本尚未配置。


## 2026-11-22 SelfOps T3 Project

- gezi-dev 已将 `/home/debian/SelfOps` 注册为 T3 Project，项目名为 `SelfOps`。
- SelfOps 的 T3 Thread 列表当前为空。


## 2026-11-22 T3 Project defaults

- gezi-dev 环境默认新 Thread 使用 worktree，并从远端默认分支创建新 worktree。
- SelfOps Project 使用主 checkout `/home/debian/SelfOps`。
- 其他六个代码 Project 使用 worktree 模式。
- 当前环境权限保持 `full-access`。
- Project API 未保存项目级模型覆盖，Project 继承 gezi-dev 环境默认模型。当前 gezi-dev 能力列表提供 GPT-6.2-Sol。
- 项目动作脚本和物理 worktree 根目录尚未配置。

## 2026-12-16 OOM 恢复与内存保护

- VM 240 因 guest 内存压力失去响应：SSH 握手超时、QEMU Guest Agent 与串口登录无响应；上一轮启动累计触发 18 次 OOM，`Shmem` 峰值约 23–25 GiB，guest 持续读盘约 380 MB/s。
- PVE 上 ACPI 关机 45 秒未成功，随后执行 `qm reset 240` 硬重启；数据盘保留，SSH、QGA、NetBird、Docker、k3s、T3 与 Paseo 恢复。
- 新增聚合预算：`user.slice` 为 `MemoryHigh=13G` / `MemoryMax=15G` / `MemorySwapMax=1G`；`system.slice` 为 `MemoryHigh=11G` / `MemoryMax=14G` / `MemorySwapMax=1G`。T3 自身运行时的 agent slice 上限仍较宽松，但受父级 `user.slice` 硬上限约束。
- 新增 tmpfs 上限：`/tmp` 通过 `tmp.mount` drop-in 限制为 4 GiB；`/dev/shm` 通过已启用的 `dev-shm-size.service` 在开机时 remount 为 2 GiB。
- 现场验证：cgroup 内核值与 systemd 属性一致，tmpfs 大小分别为 4 GiB / 2 GiB 且权限保持 `1777`；重启后无新增 OOM，内存约 7 GiB、可用约 24 GiB。

## 2026-12-16 内存扩容至 64 GiB

- 通过 PVE `pve1` 将 VM 240 的 `memory` 从 `32768` 调整为 `65536`，保持 16 vCPU、`balloon=0`。执行 `qm shutdown 240` 正常关机后修改配置，再执行 `qm start 240`。
- 宿主机可用内存从约 282 GiB 降至约 250 GiB；VM 240 的 QEMU 进程 RSS 约 64 GiB，guest `MemTotal` 约 62 GiB。
- 同步调整聚合预算：`user.slice` 为 `MemoryHigh=26G` / `MemoryMax=30G`，`system.slice` 为 `MemoryHigh=22G` / `MemoryMax=28G`，两者 `MemorySwapMax=1G`。两者硬上限合计 58 GiB，为内核和系统开销保留约 6 GiB；`/tmp` 4 GiB、`/dev/shm` 2 GiB 保持不变。
- 重启后验证：cgroup 内核值与 systemd 属性一致；QGA、NetBird、Docker、k3s、T3、Paseo 与 Nowledge Mem 均正常，`systemctl --failed` 为 0。开机后 5 分钟采样无 `high/max/oom/oom_kill` 事件，未出现内核 OOM；当前内存约 4.5 GiB、可用约 58 GiB。

## 2026-12-23 T3 Code 会话同步

已启用 [t3-nmem-sync.timer](./t3-nmem-sync/README.md)，每 10 分钟同步到本机个人 Default 空间。四个来源均已验证捕获回执和重复提交。Codex Stop Hook 检查为 trusted。部署时发现 3 个 Codex 会话的当前文件缺少已存历史，已单独标记冲突并保留原记录。
