# 开发机当前状态

最近核对：2026-12-29

## 当前状态

- 2027-01-02 试用 T3 独立 Codex 实例 `codex-pm`（当前显示名 PM），沿用原生 Codex 配置，仅增加环境变量 `NMEM_AGENT_ID=pm`。Mem 的 `pm` Profile 默认使用 `default` 空间，另有专属规则 `pm-follow-up`。T3 已识别实例，按实例环境独立测试启动、恢复、压缩 Hook 和 MCP 读写通过。PM 项目独立线程使用 gpt-6.3-astra 实测，启动注入 4 条全局规则和 1 条 PM 专属规则，Working Memory 省略，连续两轮 MCP 均返回 pm/default。未切换项目默认入口或定时任务，调度链路待验证。插件 0.1.79 同时指定 Agent 和 Space 时会跳过完整上下文，试用入口不额外设置 Space。

- 2027-01-02 Nowledge Mem 启用四条全局规则。新增 `code-understanding`（按工程意图组织理解，区分本质与偶然复杂性，按需读取 Mem 中的 `intention-group` Skill）。原 `context-routing` 已归档，拆为 `project-management`（按需查 PM 总账、总控线程与项目记录，仅明确要求时交接）和 `knowledge-retrieval`（Nowledge Mem 查长期知识，Obelisk 查本机执行证据）。保留 `memory-capture`（主动记忆）。规则正文由 Mem 管理，启动时不注入 PM 总账正文或 Working Memory，每轮固定提醒保持关闭。

- 2027-01-02 在 Codex 用户配置中将 Nowledge Mem 0.1.79 的 `user_prompt_submit:0:0` 设为 `enabled = false`，取消每轮固定检索提醒。保留启动及压缩恢复指引、独立 Bridge 通知和会话同步。需要用 `NMEM_THREAD_RESUME_V1:` 续接时先恢复该 Hook。插件升级后按命令核对 Hook 用途，勿仅凭序号判断。

- 2027-01-02 归档 Nowledge Mem 的四条全局 Context Rules，后续按需添加。保留身份、个人偏好和主动检索。Codex、Claude Code 与 Antigravity 启动时不注入 Working Memory，仍可手动 `nmem wm read`。原规则和入口备份在 `~/.local/state/selfops/nmem-injection.WcFYII/`。
- gezi-dev 的 `~/.local/bin/nmem` 链到 `~/.local/lib/selfops/nmem-session-cli`（从 [本机入口](nmem-session-cli) 安装，权限 0755）。它给 Codex 和 Claude Code 的 JSON context 请求加 `--no-working-memory`，识别 Python 启动 Hook 的单独简报回退。实际 CLI 仍由 uv 管理。Antigravity 直接请求 HTTP，在 `~/.gemini/config/plugins/nowledge-mem` 应用[启动补丁](nmem-agy-startup.patch)（基于 26f01bc）。不改 Codex 信任记录。
- 升级 uv 工具或插件后核对入口和补丁。用 `nmem --json context --source-app codex --no-ensure` 核对 `working_memory.omitted`，复测各宿主启动输出及手动读取。若需重新应用，先检查 uv 实际路径、Hook 参数和 `git apply --check`，不得覆盖其他入口。

- 2027-01-02 已移除 Codex、Claude Code、Pi 和 Antigravity 的用户级长任务规则软链接，四个运行时均不再通过这些入口加载[长任务跟进规则](../environment/long-tasks.md)。保留原有 `~/AGENTS.md` 和各项目的指令文件。

- 2027-01-01：已安装的 11 个 Matt 技能与 `v1.3.2` 一致。Obelisk CLI 使用稳定版 `0.5.0`，技能固定到同期的 `fc8e584`。飞书 CLI 的 mise 和 Node 全局入口统一为 `1.0.102`，按该版本同步了 8 个模块，保留本地文档创作流程和会议截图指南。
- 2027-01-01 修复 Obelisk 0.5.0 重复归档告警。41 个 Codex 会话的 100 个压缩分段共用各自的会话 ID，索引器将续段当作子会话校验。用临时迁移程序在副本上按时间连续解析各段，保留各段游标后切换索引。原始文件与已安装 CLI 未改动。官方 CLI 复测 41 个会话均可搜索，123 条告警归零。
- 保留修复前索引于 `~/.local/state/selfops/obelisk-before-segments-MRNyVo/obelisk.sqlite`，升级前索引于 `~/.local/state/selfops/skill-update-1798803029447/obelisk.sqlite`。本次只修复现有分段索引。0.5.0 遇到新分段或全量重建时仍可能复现，先用副本验证。升级前后其他历史文本差异未全部核实。
- Codex 的 Nowledge Mem 使用 `nowledge-community` 市场指定的 `0.1.79`，不跟随仓库未发布的插件版本。其他 Agent 的独立入口按原来源更新了 5 个技能。
- 2027-01-01：飞书统一从 `lark` 入口按需读取 28 个模块。Matt 技能按机器清单分发。Codex 使用 Nowledge Mem 插件，旧版 7 个入口已从共享目录移除，Claude、Kiro 和 Antigravity 各自保留。
- 2027-01-01：`skill-management` 与机器清单 `manual_public_skills` 列出的 6 个辅助技能仅显式调用。更新公共缓存后用本机清单重新执行 `agent:apply` 恢复调用策略。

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
- 2026-12-29 已应用 `system-protection/apply-t3-isolation.sh`。用户级 `app-t3code.slice` 对下属 Agent 合计设置 MemoryHigh=19G / MemoryMax=22G。同级 `t3code.service` 及其每层祖先设置 MemoryLow=2G。已核对内核值，恢复原有 user.slice 26G / 30G 预算并验证 T3 Connect 可达。
- 2026-12-29 已运行 `system-protection/apply-gradle-limits.sh`，默认 Gradle 用户目录通过软链接加载 SelfOps 并发策略。Gradle 8.8 和 8.10.2 验证通过，默认 8 个 Worker、开启项目间并行，新守护进程空闲 15 分钟后退出。保留每个 Test 任务最多 2 个 fork、Scala 后端 4 线程和同线程互斥。范围与例外见 system-protection/README.md。
- 2026-12-29 已通过 `system-protection/apply-t3-guard.sh` 启用用户级 `t3-guard.timer`。每 30 秒采样，本机 journal 告警，持续 Agent 内存高压时对新构建启用最长 90 秒的等待。阈值、适用范围和回滚见 system-protection/README.md。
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
- magpie CLI：`/home/debian/.local/bin/magpie`（版本 `0.1.7773`，2026-12-26 核实）；systemd user service `magpie.service` 已启用并运行；API 监听 `*:3425`，Web 管理页监听 `127.0.0.1:3430`；Kiro 通过 `dev/dev-machine/magpie/plugins/kiro-local` 本地插件运行，请求不发送 `modelId`；Claude Code 当前直接使用 `codex/gpt-6-luna`，Codex 使用 `gpt-6.2-sol`，Pi 使用 `magpie/gpt-6-sol`；已建立 `group/openrouter-free`，按顺序使用 4 个 OpenRouter 免费模型，仅手动选择，不替换现有 agent 路由；Web Search 当前按顺序使用 You.com（无 key，Magpie 标注每日 100 次）和 Firecrawl（key 仅保存在本机 Magpie 配置）
- Obelisk CLI 版本：`0.5.0`（mise 管理）
- Obelisk 索引：`/home/debian/.obelisk/obelisk.sqlite`，当前索引包含本机 Claude Code、Codex、Pi、Kiro 和 Antigravity CLI 会话
- Obelisk 技能由 SelfOps 统一分发。`obelisk install` 仅安装技能，更新时沿用仓库固定版本。
- 按[官方安装说明](https://github.com/tommy0103/obelisk#install-manually)，首次查询自动建索引，后续增量刷新。升级前备份索引，升级后用 `obelisk --version` 和 `obelisk --query` 验证版本、检索及最新消息时间。仅在确需全量重建且历史来源完整时使用 `obelisk --build`。
- `herdr-web-cloudflared-named.service` 承载[共享 Named Tunnel](./terraform/cloudflare/)。仅 Ovis 使用 Cloudflare Access。
- Magpie Web：`https://magpie.gezi.fyi` 经 Caddy `127.0.0.1:8781` 转发到 `127.0.0.1:3430`，使用 Magpie Web key 登录。`MAGPIE_WEB_URL` 和 `MAGPIE_PUBLIC_URL` 均设为该域名。移除 Access 后用户已确认插件页恢复。
- 2027-01-01 主动停止 Paseo 和 Ovis，并关闭 `paseo-daemon.service` 和 `ovis.service` 的用户级自启。保留配置和数据，按需手动启动。巡检时不要求这两个服务常驻或入口可用。
- [Ovis](./ovis/) 0.5.19 连接 Herdr Core 0.1.23。`https://ovis.gezi.fyi/` 回源 `127.0.0.1:23001`，使用 Google 单账号 Access、Tunnel JWT 校验和 Ovis 设备配对。2026-12-28 Actions 52227050351 已完成域名切换。Alma 已停用，保留数据。
- `herdr-web-proxy.service` 只为 Magpie Web 提供 8781 反代，独立于 Ovis。
- `ducter.service`：Ducter [`0.1.311`](https://github.com/wey-gu/ducter/releases/tag/v0.1.311)（2026-12-27，Linux x64，`d74fc39`），监听 `127.0.0.1:7777`，数据目录 `~/.ducter`。Named Tunnel 将 `https://ducter.gezi.fyi` 直接转到本机端口，使用原生设备配对。
  - 飞书 uint64 修复（[PR #937](https://github.com/wey-gu/ducter/pull/937)）已合入上游（merge `9da03c2`），2026-12-27 切回官方版，夜间自动更新恢复（fork 的 `+gezi.1` 版本 pin 随版本字符串一并失效）。
  - 备份：`~/.local/state/ducter-backups/` 保留原版 `ducter-0.1.301-8b79291` 与 fork `ducter-0.1.301+gezi.1-3665463`。回滚时替换 `~/.local/bin/ducter` 并重启用户服务，再运行检查脚本。
  - 2026-12-26：GitHub Actions 51989290527 新增代理 DNS 和回源，51989371374 和 51992453741 确认零变更。新域名为唯一 reach 地址。直连公网配对并收到 WebSocket 消息，匿名 `/ws` 返回 401。旧 ngrok 路径返回 404。
  - 新域名上线后部分出口出现 `ERR_CONNECTION_CLOSED`。升级后仍有失败。18:53 UTC 观察到 Google DNS 的 NXDOMAIN 缓存到期，6 个出口复测通过，用户确认恢复。未确认用户所用解析器。普通 Chrome 已完成配对并收到 WebSocket 消息，测试设备已撤销。
  - 检查脚本：`dev/dev-machine/ducter/check.sh`，校验服务/监听范围/文件权限/唯一配对地址/本地与公网健康检查及匿名拒绝，运行全绿。
- `caddy` 版本：`v2.11.4`，由 `mise` 管理
- `cloudflared` 版本：`2026.9.3`，由 `mise` 管理
- Mihomo 已启用并运行，使用[本机模板](./mihomo/airport-provider.yaml.tmpl)和原生 HTTP 订阅 `airport`。不读取聚合产物，`mihomo-subscription.timer` 已禁用。
  - `/etc/mihomo/airport.env` 保存订阅链接。`config.yaml` 含渲染后的链接，`airport.yaml` 缓存节点凭证。三份文件均为 root 所有，权限 `0600`。
  - 2026-12-28 17:42 UTC 验证，AI 手动选中台湾 05，ChatGPT 出口为 TW，proxycheck 返回 Residential、risk 0。OpenAI、Anthropic、Antigravity 接口均命中台湾 05。日常组走香港 01。隔离测试确认订阅重排不换节点，移除所选节点后回到 `REJECT`。
  - 原生订阅每 15 分钟尝试刷新。17:42 UTC 手动刷新和 17:46 UTC 定时刷新均收到上游 HTTP 403，仍用预置的 174 个节点。隔离实例用模拟 HTTP 订阅验证，403 时保留缓存，恢复 200 后能更新并保持缓存权限。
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
  - 容器：`nowledge-mem`，当前镜像 `nowledgelabs/mem:0.10.145`。
  - 定时备份直接调用容器内的 `/data/export`，校验 ZIP 后再上传，避免依赖 Compose 的 `.env` 读取权限。
  - Web Wiki 的相关记忆优先使用 `top_memories`，缺少代表性记忆时才查询最近记录。未改动图谱。仅验证过 0.10.136。
  - 复现时在原版服务运行期间进入部署目录，执行 `python3 ~/SelfOps/dev/dev-machine/nmem-wiki.py`。将生成文件通过 `compose.local.yaml` 的 `mem.volumes` 以 `./knowledge-wiki-view-YjzxSoxA.js:/usr/local/share/nowledge-mem/web-dist/assets/knowledge-wiki-view-YjzxSoxA.js:ro` 挂载。回退时仅移除这一挂载。
  - 应用或回退时执行 `NOWLEDGE_COMPOSE_PROJECT_DIR=$PWD docker compose -p docker -f compose.yaml -f compose.updater.yaml -f compose.local.yaml up -d --no-deps --pull never --wait mem`。强制刷新后比对主题列表与索引的代表性记忆。升级后若资源文件名变化，旧挂载不会生效，需重新验证。
  - nmem LLM provider 当前使用本机 Magpie：容器通过 `host.docker.internal:3425` 访问宿主机 `magpie`，映射由该部署目录的 `compose.local.yaml` 提供；API key 仅保存在服务配置中
  - 2027-01-01 核对：nmem 的 `default` 和 `background` 均通过 Magpie 调用。`default` 使用 `group/nmem-astra-low`，唯一成员为 `codex/gpt-6.3-astra:low`，思考等级固定为 `low`。`background` 使用 `auto/deepseek-v4.1-flash`。
  - 2026-12-29：nmem 默认模型曾使用 `auto/gpt-6.3-astra`。当时记录的 nmem 0.10.145 手动会话提炼使用后台模型。
  - 2026-12-30：移除临时历史补提炼和冲突审阅脚本及服务，改用 nmem 原生后台任务提炼会话。
  - 用 `nmem config provider list` 核对用途分配，用 `magpie group nmem-astra-low` 核对组成员。该组由 `magpie group add nmem-astra-low models=codex/gpt-6.3-astra:low` 创建，通过 `nmem config provider purpose set default --provider magpie --model group/nmem-astra-low` 设为默认。
  - controller：`nmemctl 2.4.0`
  - Docker 发布 `0.0.0.0:14242` 和 `[::]:14242`。内置 Access Anywhere 已停止，自动启动关闭。共享 Named Tunnel 提供 Web、REST 和 MCP。
  - 2026-12-26：GitHub Actions 51987241974 移除 Mem MCP 的 404 规则，51987354828 确认无剩余变更。更新器同期将 Mem 升至 `0.10.145`。公网 `/mcp` 和 `/remote-api/mcp/` 匿名初始化返回 401，使用 Mem API key 初始化和 `tools/list` 均返回 200，各列出 76 个工具。
  - auto-update sidecar：`nowledge-mem-updater`，当前 enabled/running/healthy
  - 容器内存上限：`mem_limit: 8g`
  - Kuzu buffer pool：`NOWLEDGE_KUZU_BUFFER_POOL_SIZE=2GB`
  - 本机 overlay：compose.local.yaml，通过 .nmemctl-state 与 compose.updater.yaml 一起持久加载
- 订阅聚合服务：`dev/dev-machine/proxy`（2026-12-28）
  - 用户服务 `proxy-serve.service`（监听 `127.0.0.1:8980`，token 鉴权）与 `proxy-pipeline.timer`（每 6 小时）已 enabled 并运行
  - 流水线 `pipeline.py`：保留 iKuuu 基底并置顶 AI 规则。2026-12-28 发布评分版，按台湾地区白名单、住宅类型、风险和双站点出口检查筛选 AI 节点，并记录 7/30 天出口指纹历史。首次发布包含 46 个日常节点和台湾 3。
  - 2026-12-28 后续修订：允许 Residential 与 Business，保留 TW、风险和双站点检查。每轮另做三次独立登录域名 TLS 验证。隔离复测三个候选均出现过 TLS 故障，未手动发布或重启。定时刷新仍按既有空组 REJECT 策略执行。
  - 输出 `~/.local/state/proxy/clash.yaml`（600），已通过 `mihomo -t` 校验；订阅地址 `https://proxy.gezi.fyi/<token>/clash.yaml`
  - 敏感项在 `~/.config/selfops/proxy/subscription.env`（600）：`PRIMARY_SUB_URL`、`SECONDARY_SUB_URL`、`SERVE_TOKEN`，不提交仓库
  - 2026-12-28：Cloudflare Terraform（Actions 52239093561）已新增 `proxy.gezi.fyi` CNAME 和 Tunnel 路由，回源 `127.0.0.1:8980`。部署后 plan 无变更。
  - 无 token 和错误 token 均返回 404。gezi-dev 默认 DNS 已恢复，评分版公网 HTTPS 验证返回 200，与本地产物逐字节一致。
  - 2026-12-28 旧源的台湾节点因 TLS 握手失败全部被剔除，AI 组只剩 `REJECT`，Codex 报 `workspace routing discovery failed`。本机已退出聚合模式，其他设备的聚合服务继续运行。
  - 本机切换前的聚合配置备份为 `/etc/mihomo/config.yaml.before-newairport-20261228170924`。启用原生订阅前的单机场快照为 `/etc/mihomo/config.yaml.before-provider-20261228173153`。试用的更新器和单元已移至 `/etc/mihomo/retired-airport-updater-20261228/`。

## 历史变更

以下版本和验证结果按操作时记录。当前运行状态见文首。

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
- 安装并配置 Codex CLI，版本 `0.172.0`
  - 配置位置：`/home/debian/.codex/config.toml`
  - Codex app-server daemon：`0.172.0`，通过 `codex app-server daemon bootstrap` 管理
  - Mailroom 的 systemd PATH 优先使用 mise 安装的 Codex `0.172.0`
  - provider：本机私有 `magpie` provider（endpoint 与本地运行态配置仅保存在本机）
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
  - Codex plugin：`nowledge-mem@nowledge-community`，版本 `0.1.59`，已 enabled
  - Codex MCP：`nowledge-mem` -> `http://10.1.0.240:14242/mcp`，已 enabled
  - Stop hook：`/home/debian/.codex/hooks/nowledge-mem-stop-save.py`
  - hooks config：`/home/debian/.codex/hooks.json`
  - plugin Stop hooks 已 disabled；保留 fallback Stop hook，避免 `PLUGIN_ROOT` 缺失导致重复保存或 hook 127
  - 2026-12-26 验证：CLI `0.10.139` / server `0.10.143`，本机状态检查、记忆搜索和写入通过。NetBird 当时没有在线对端，未验证跨设备访问。
  - 2026-08-13：历史 `custom` provider 曾返回 `426 WebSocket upgrade required`；当前已切换到本机 `magpie` provider，并验证 `supports_websockets = false` 下 Responses 请求和 MCP 链路正常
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

## 按需启用

- 需要从 k3s Ingress 管理公网路由时，再评估 Cloudflare 控制器。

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

## 2026-11-23 T3 Project

- gezi-dev 已将 `/home/debian/automq-topic-view` 注册为 T3 Project，项目名为 `automq-topic-view`。
- Project ID 为 `317e4b34-6348-4deb-b0a1-820c11f30a45`，当前未创建 T3 Thread。

## 2026-11-23 T3 Project

- 已从 `https://github.com/AutoMQ/automq` clone `/data/projects/automq`，并注册为 T3 Project，项目名为 `automq`。
- Project ID 为 `2d7e8d30-a1ea-47c1-a92d-71ed530e51fe`，checkout 当前位于 `main` 并跟踪 `origin/main`。

## 2026-11-23 Paseo Project

- Paseo 已将 `/data/projects/automq` 注册为 Project，项目名为 `automq`。
- Paseo Project ID 为 `prj_e3bf2cf290e61e69`。

## 2026-11-28 Mihomo 代理策略

- `update-mihomo-subscription` 会在订阅更新后保留 Cloudflare Tunnel 直连规则：
  - `v2.argotunnel.com`、`argotunnel.com` 使用 `DIRECT`。
  - Cloudflare Tunnel 网段 `198.41.128.0/17` 使用 `DIRECT`。
- `relay.paseo.sh`、`mcp.box.simular.ai`、`api.multica.ai` 已加入 `DIRECT`，减少不必要的代理跳数。
- 主代理组继续使用 `Fallback`，不使用持续测速切换，避免小幅延迟波动导致出口 IP 频繁变化。
- 主代理组优先顺序记录为香港 Z11、香港 Z02、香港 Z04、香港 Z08、香港 Z06、美国 Z02、台湾 Z01、新加坡 Z03，`DIRECT` 保留为末位兜底。
- 当前运行时已手动选择 `🇭🇰 香港Z11 | IEPL`。该节点最近探测延迟约 35 ms，当前连接保持稳定。
- 2026-11-28 验证：订阅更新成功、Mihomo 配置检查通过、T3 Connect 为 `Tunnel connected`、Raft Computer 连接正常。

## 2026-11-28 Raft Computer 升级

- Raft Computer 从 `1.25.10` 升级到稳定版 `1.25.19`。
- release channel 保持 `latest`。
- 升级后 `/gezi-s-lab` attachment、runner 和 `doctor` 检查均正常。
- 升级时没有运行中的 Agent job。
## 2026-11-30 Claude Code / Magpie
- Claude Code 使用 Magpie Anthropic Messages gateway。
  - ANTHROPIC_BASE_URL=http://127.0.0.1:3425
  - ANTHROPIC_API_KEY=magpie-claude
- Magpie gateway active，/api/hello 返回正常，/v1/models 可认证读取 27 个模型。
- 原 127.0.0.1:8000 配置已移除，原配置备份保存在 ~/.claude/backups/。
- 不记录 API key 内容，仅记录按应用标识生成的 key 名称。

## 2026-12-07 T3Code / Pi / Dim 模型目录同步

- Magpie `GET http://127.0.0.1:3425/v1/models` 当前返回 29 个模型。
- 新增 `dev/dev-machine/dim/refresh-models`，从 Magpie 实时模型目录同步：
  - Pi `~/.pi/agent/models.json` 和默认模型。
  - Dim `~/.config/selfops/dim/model-magpie.json`。
  - T3Code `~/.t3/userdata/settings.json` 中 `acpRegistry_dimcode.config.customModels`。
- Pi 默认模型已切换为 `magpie/codex/gpt-6.2-sol`，对应 Magpie 当前有效 ID `codex/gpt-6.2-sol`。
- 重启 `t3code.service` 后，T3Code Pi 和 Dim 缓存均显示 29 个模型，且与 Magpie 模型 ID 集合完全一致。
- 同步脚本会在本机配置旁生成带时间戳的 refresh backup，不写入 Git。

## 2026-12-10 Mihomo 节点优先级复测

- 主代理组仍使用 `Fallback`，优先级调整为香港 Z02、香港 Z11、香港 Z04、香港 Z08、香港 Z06、美国 Z02、台湾 Z01、新加坡 Z03，`DIRECT` 保留为末位兜底。
- 本次复测香港 Z02 中位延迟约 35 ms，香港 Z11 约 36 ms；更新器已执行成功，配置检查和联网检查通过。
- 更新后运行时仍保持香港 Z11，因为该节点当前健康，`Fallback` 会保留现有可用出口。
- 通过当前代理访问 `gstatic.com` 返回 204、`api.github.com` 返回 200、`chatgpt.com` 返回 200。

## 2026-12-16 Mihomo 双订阅

- 已部署双源更新器。原 timer 每 6 小时更新两源，本机 `subscription.env` 由 root 持有，权限 `0600`。操作见 [Mihomo](./mihomo/README.md)。
- 主组按主源付费、备用、主源免费、`DIRECT` 排序，备用只导入节点。两源可分别回用 `config.yaml.last-known-good` 中对应部分。
- 首次应用时主源下载超时，保留其 46 个节点，新增 61 个备用节点。DNS、TUN、原有分流规则不变。ChatGPT 和 npm 均命中香港 Z02，NetBird Management、Signal 已连接。四级降级与切回在隔离实例验证。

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

## 2026-12-28 Nowledge Mem 内存与会话同步

- 旧容器中的 `nmem-server` 曾触发容器级 OOM。新容器也曾触及 8 GiB 上限，未发生 OOM。通过 `docker update` 在线提高内存上限，已在 `~/nowledge-mem/community/docker/compose.local.yaml` 持久化 `mem_limit: 12g` 和 `memswap_limit: 16g`（内存与 Swap 合计）。保留 2 GiB Kuzu 缓冲池和原有 system.slice 预算。
- T3 补偿同步允许多个空间共存。捕获和历史预览显式绑定个人 `default` 空间。目标缺失、类型不符或服务非本地时停止同步。

## 2026-12-28 Codex 多文件补偿同步

- 复核 6 条历史冲突。5 条会话追加 230 条消息，1 条重复请求保留原记录。回读验证 533 条原消息的 ID、正文、角色和时间戳未变。存档与同步进度的修复前备份保存在用户私有目录 `~/.local/state/selfops/t3-nmem-sync/repair-1228/`。
- 当前部署支持 `nmem t recover` 预览，拒绝执行原子恢复。定时任务通过本机追加接口补齐已验证的后续文本，详见 [补偿同步](./t3-nmem-sync/README.md)。复跑时冲突为 0。

## 2026-12-28 Magpie 分组和客户端模型

- Magpie 0.1.7906 保留 5 个同模型组。GPT-6.3 Astra、GPT-6.2 Sol、GPT-6 Luna 走 Codex，DeepSeek V4 Pro 0813、V4.1 Flash 走 `automq-gpt`。每组当前只有一个有效供应商，无跨供应商故障切换。保留现有组 ID，移除已禁用的 `group/group`。
- `group/openrouter-free` 保留 4 个成员，按原顺序切换，上下文取最小值。6 组均用 `listed=no` 隐藏重复成员。未入组的模型仍可直选。用 `magpie groups` 核对成员，用 `magpie models pi` 核对可见入口。
- Ducter 的 Pi 使用 `magpie/auto/deepseek-v4.1-flash`。Pi 和 Dim 默认使用 `auto/gpt-6.2-sol`。Nowledge Mem 和 Claude Code 保留原有组引用。Magpie 用量记录中的 `group/auto-…` 可对应模型列表中的 `auto/…`。
- 更新分组后运行 [refresh-models](./dim/refresh-models)，从网关刷新 Pi、Dim 和 T3 Dim 的模型目录。核对三个目录与 `/v1/models` 的 ID 一致。本次共 13 项。
- 停用的 `automq` 刷新目录后仍会参与自动分组，额外生成 7 个入口。已执行 `magpie group auto skip automq`，复核为 6 组、13 个入口。重新启用该供应商时用 `magpie group auto` 核对排除项。

## 2026-12-29 Magpie 默认模型（北京时间）

- 当时 Claude Code、Pi、Dim 和 Ducter 默认使用 `auto/deepseek-v4.1-flash`。Claude Code 使用 Magpie 生成的 `[1m]` 标记。Codex 保留 `gpt-6.3-astra`。Ducter 当天稍后切换到 `magpie/group/smart`，见下方智能路由记录。Nowledge Mem 的当前分工见上方 LLM provider 记录。
- `automq-gpt` 新增三个可选入口。用 `magpie group add <名称> models=automq-gpt/<模型> routing=smart listed=no` 建立 `group/glm-5.4`、`group/kimi-k3.1-pro` 和 `group/qwen4-max`，模型名与组 ID 去掉前缀后一致。共 9 组、16 个入口。未启用任务分类器。
- 三个新增组和 Claude Code、Pi、Dim 默认调用均返回 OK。修改目录后运行 [refresh-models](./dim/refresh-models) 同步 Pi、Dim 和 T3 Dim。

## 2026-12-29 Magpie 共享网关与意图路由（北京时间）

- gezi-dev 是主网关。保持现有共享范围，远程客户端经 NetBird 访问 3425，每台客户端使用专用网关密钥。管理页与推理 API 分开。不要复用 nmem 密钥。此次从本机非回环地址验证，匿名与旧 LAN 密钥返回 401，已启用的 nmem 密钥能读取目录。未验证其他机器。
- 独立入口 `group/smart`，远程客户端选择 `<远程供应商 ID>/group/smart`。保留各应用固定默认模型。共 10 组、17 个入口。用 `magpie group rule smart` 核对优先级，用 `magpie usage --csv --last 5m` 在本机核对实际命中的模型，勿分享原始记录。
- 成员按 Flash、Pro、Astra 排序。使用 `routing=order stays=turn context=smallest output=128k`。优先把压缩交给 Flash、图片交给 Astra。其余由 Flash 判断最新消息，复杂设计和并发推理首选 Astra，常规编程和测试首选 Pro，短问答、翻译和未命中首选 Flash。选用此组时分类和推理可能使用不同供应商。
- 复建时先确认同名组不存在，`group add` 会替换同名组。按顺序执行下列命令，再运行 [refresh-models](./dim/refresh-models)。

```bash
f=automq-gpt/deepseek-v4.1-flash
p=automq-gpt/deepseek-v4-pro-0813
a=codex/gpt-6.3-astra
magpie group add smart models=$f,$p,$a routing=order stays=turn context=smallest output=128k
magpie group rule add smart use=$f compact
magpie group rule add smart use=$a images
magpie group rule add smart use=$a classifier=$f intent='复杂系统设计、跨模块重构、分布式故障根因分析、并发正确性证明，或需要多步权衡的高难度工程任务'
magpie group rule add smart use=$p intent='常规编程实现、修复局部错误、编写或修复测试、代码审查、SQL 与日志分析'
magpie group rule add smart use=$f intent='闲聊、简单问答、翻译、摘要、改写、提取信息或查询单条命令'
```

## 2026-12-29 Ducter 使用 Pi 智能路由

- Ducter 独立配置 `~/.ducter/settings.json` 的 `brain.harness=pi` 和 `brain.model=magpie/group/smart`。Pi 全局默认仍为 `magpie/auto/deepseek-v4.1-flash`。
- 确认无进行中或等待任务后重启 Ducter。[健康检查](./ducter/check.sh) 通过。使用配置中的模型 ID 运行 Pi 临时翻译请求，Magpie 记录 `group/smart` 命中 Flash，返回 HTTP 200。

## 2026-12-29 Magpie 原生模型目录（北京时间）

- Magpie 0.1.7906 已接管 T3 的 `magpie`、`magpie-codex` 和 Pi 目录。保留原生 Codex 与既有实例。将旧排序中的同名模型映射到有效组，去重并移除失效项，30 项保留 13 项。隐藏偏好、项目和历史线程未改动。
- Dim 0.1.0-alpha.27 的默认目录与 T3 专用目录均使用内置 Magpie Provider。T3 Dim 通过 ACP 发现模型。旧 JSON 和手填模型列表已退出调用链。Pi、Dim 默认 Flash，Ducter 独立使用 smart。
- 用户级 `magpie-dim.path` 监听 Pi 和 T3 Codex 的目录变化，仅为独立的 T3 Dim 触发原生刷新。已测试触发和 17 项目录一致性。未重启 T3。复建和检查见 [Dim 说明](./dim/README.md)。

## 2026-12-29 每日巡检（北京时间）

- SelfOps 项目已启用 T3 定时任务「gezi-dev 每日巡检与安全修复」。每天北京时间 08:35（UTC 00:35）检查当前状态与近 24 小时事件。独立巡检线程，每轮使用新会话。任务详情以 T3 调度器保存的提示词为准。
- 检查资源与 OOM、存储、备份、网络、系统及用户服务、Docker、本机 k3s、代理、模型目录和调用、会话同步。仅在确认故障后尝试一次受限恢复，复测并在巡检线程汇报。
- 2027-01-01 精简每日任务。独立 `/tmp` 纳入容量检查。配置、版本与技能分发仅在相关变更或异常时核对。升级验收和历史问题排查不作为每日检查。正常时只报摘要和记忆治理统计。
- 独立审理 Nowledge Mem 个人 default 空间的待审记忆冲突，与同步冲突分开统计。只在证据充分且原生审核接口允许时处理，实质取舍交由本人决定。
- 允许启动意外失败且符合任务条件的 Ducter、Multica、同步计时器和 Dim 路径单元。可按条件刷新独立 Dim 目录或重试常规同步。禁止强制修复历史、改网络或凭证、重启主机和核心服务。
- 用 T3 任务列表核对启用状态、下次执行时间与最近结果。调度依赖本机 T3 可用，不能覆盖整机离线。

## 2026-12-29 移除旧用户服务

已从用户级 systemd 移除 `cliproxyapi.service`、`kiro-gateway.service` 和 `alma-server.service`。重载后，三个单元的 `LoadState` 均为 `not-found`。旧单元文件归档在 `~/.local/state/selfops/retired-units-20261229-4cSfjS/`。保留程序、源码、凭证和应用数据。

## 2026-12-30 T3 Connect 直连（北京时间）

- Mihomo 原生订阅模板和运行配置已加入 `DOMAIN-SUFFIX,t3.codes,DIRECT`，避免 T3 Connect 访问经过日常代理。10:36 热加载后，6 次 TUN 和 2 次显式代理请求均命中直连并返回 HTTP 302。隧道保持 4 条 QUIC 连接。
