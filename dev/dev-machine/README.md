# 开发机管理

管理 PVE 开发机 `gezi-dev` 的目标状态和已完成变更，避免配置靠临时操作散落。

| 文档 | 内容 |
|------|------|
| [PLAN.md](./PLAN.md) | 目标状态 |
| [STATE.md](./STATE.md) | 当前状态与变更记录 |
| [cloud-storage](./cloud-storage/) | Agent 文件上传与异地备份约定 |
| [ovis](./ovis/) | Ovis 与 Herdr Core 浏览器入口 |
| [herdr-web](./herdr-web/) | 共享 Named Tunnel 和 Magpie Web 反代 |
| [t3-nmem-sync](./t3-nmem-sync/) | T3 会话定时补偿同步与 Codex Hook 检查 |
| [mihomo](./mihomo/) | Mihomo TUN、订阅更新和 NetBird 共存策略 |
| [proxy](./proxy/) | 跨设备订阅聚合和分发 |
| [Cloudflare](./terraform/cloudflare/) | 公网域名、Tunnel 路由、Access 和部署验证 |
| [magpie](./magpie/) | 模型网关与本地插件 |
| [k3s](./k3s/) | 集群和示例清单 |
| [paseo](./paseo/) | Paseo 用户服务 |
| [incidents](./incidents/) | 故障复盘 |
| [runtime-readmes](./runtime-readmes/) | 运行目录说明模板 |
| [nmem-wiki.py](./nmem-wiki.py) | Nowledge Mem Wiki 工具 |
| [system-protection](./system-protection/) | 系统盘、日志、Swap 与管理通道 OOM 保护 |

原则：

- 默认用户：`debian`
- 目标状态写入 `PLAN.md`
- 已完成变更写入 `STATE.md`
- 不记录密码、token、setup key

## 从仓库根目录检查

- 用 `mise run agent:plan -- --projects "$PWD/dev/agent-runtime/registry/projects.gezi-dev.toml"` 预览技能变更。逐项核对删除和替换操作。
- 用 `mise run ovis:check` 检查本机认证和公网登录跳转。
- 用 `python3 dev/dev-machine/proxy/test_pipeline.py` 离线验证订阅规则。
- 用 `HOME=$(mktemp -d) bun test ./dev/dev-machine/magpie/plugins/kiro-local` 隔离测试登录态。
