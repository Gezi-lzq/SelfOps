# gezi-dev 的 Cloudflare Named Tunnel

发布 Ducter、Mem Web、REST、MCP 和 Magpie Web。Named Tunnel 回源到各服务的本地边界。Nowledge Mem 使用本机端口，Magpie 使用专用 Caddy 反代端口，避免公网 Tunnel 直接触达 Magpie。ngrok 仅保留 Herdr。

| 公网入口 | 本机回源 | 应用认证 |
| --- | --- | --- |
| https://ducter.gezi.fyi/ | 127.0.0.1:7777 | Ducter 设备配对 |
| https://mem.gezi.fyi/app/ | 127.0.0.1:14242 | Mem API key |
| https://mem.gezi.fyi/mcp 和 /remote-api/mcp/ | 127.0.0.1:14242 | Bearer Token（Mem API key） |
| https://magpie.gezi.fyi/ | 127.0.0.1:8781 -> 127.0.0.1:3430 | Magpie Web key |

公网不叠加 Cloudflare Access。鉴权只靠各应用自身凭据：Mem 用 API key，Magpie 用 `MAGPIE_WEB_KEY` 写入的登录 Cookie。Mem CLI 使用域名根地址，MCP 使用 Streamable HTTP，密钥仅放在客户端凭据配置中。模型网关 3425 不接入新 Tunnel。

采用「去掉 Access」而非「给插件路径加 bypass」的原因：Magpie 插件页跑在 opaque-origin 沙箱 iframe 里，其 CORS 预检不带 cookie，会被 Cloudflare Access 拦成 403。Access 全站保护与插件页的 `Origin: null` 请求不兼容，去掉后由 Magpie 原生处理。

## GitHub Actions

在 Actions → Cloudflare Terraform → Run workflow 选择 `machine/gezi-dev` 分支。工作流需要同时存在于默认分支和机器分支。仅手动触发，使用 GitHub 托管的 Ubuntu runner，仅手动选择 apply 时创建或变更资源，不上传 plan 或 state。

1. 先选 `check`。需要仓库 Secrets `CLOUDFLARE_API_TOKEN`、`R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`。运行格式检查、验证和模拟测试，查询活动区域、DNS、Tunnel，列举私有桶的状态前缀。通过仅代表这些读操作成功，未验证写权限。
2. 选择 `plan` 重跑检查并生成计划。脚本从区域查询账户和区域 ID，设置 R2 endpoint。Terraform 使用私有桶 selfops-tfstate，初始化可能创建状态，计划期间会写入并释放锁。限制桶和工作流日志的访问权限。
3. 本次 apply 只允许新增 Ducter 的代理 CNAME 并原地更新 Tunnel 配置。脚本检查变更前后的域名、路径和回源地址。其他变更需重新审查并调整守卫。部署后 plan 应无变化。

本地验证使用 Terraform 1.13.3，在本目录依次运行 `terraform fmt -check`、`terraform init -backend=false -lockfile=readonly`、`terraform validate`、`terraform test` 和 `bash -n preflight.sh`。模拟测试不连接 Cloudflare。

## Ducter 配对地址

先确认 `https://ducter.gezi.fyi/app` 能显示配对页。使用现有 Named Tunnel，无需另外启动 cloudflared。

1. 运行 `ducter reach add https://ducter.gezi.fyi --kind domain`。
2. 运行 `ducter reach primary https://ducter.gezi.fyi`。
3. 运行 `ducter reach list`，核对配对链接地址。已迁移的实例不保留 ngrok 地址。
4. 在受信任终端运行 `ducter pair`，用新浏览器配对。确认 WebSocket 收到消息，未配对访问 `/ws` 返回 401。不要保存或转发配对链接。

## 验收和回退

启动 herdr-web-cloudflared-named.service。用无痕窗口确认匿名访问各应用自身登录页，再用对应凭据验证 Mem 读写、Magpie 管理页和沙箱插件。对两个 MCP 路径分别发送 initialize，确认匿名返回 401，携带有效 Bearer Token 返回 200 且能执行 tools/list。不要记录请求头或会话标识。

需单独关闭 MCP 时，在 Mem 回源规则前恢复匹配 `(?i)^/+(remote-api/+)?mcp(/|$)` 的 `http_status:404` 规则，更新测试和部署守卫，审查计划后应用。紧急停止 Named Tunnel 会同时影响三个域名。
