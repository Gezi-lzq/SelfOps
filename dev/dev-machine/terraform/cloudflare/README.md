# gezi-dev 的 Cloudflare Named Tunnel

共享入口包括 Ovis、Ducter、Mem、Magpie Web 和订阅聚合服务。Named Tunnel 回源到各服务的本地边界。Nowledge Mem 使用本机端口，Magpie 使用专用 Caddy 反代端口，避免公网 Tunnel 直接触达 Magpie。Ovis 使用 `ovis.gezi.fyi` 域名和 Access 应用，回源后还需设备配对或令牌。

| 公网入口 | 本机回源 | 应用认证 |
| --- | --- | --- |
| https://ovis.gezi.fyi/ | 127.0.0.1:23001 | Google 单账号 Access，Tunnel 校验 JWT，Ovis 设备认证 |
| https://ducter.gezi.fyi/ | 127.0.0.1:7777 | Ducter 设备配对 |
| https://mem.gezi.fyi/app/ | 127.0.0.1:14242 | Mem API key |
| https://mem.gezi.fyi/mcp 和 /remote-api/mcp/ | 127.0.0.1:14242 | Bearer Token（Mem API key） |
| https://magpie.gezi.fyi/ | 127.0.0.1:8781 -> 127.0.0.1:3430 | Magpie Web key |
| https://proxy.gezi.fyi/ | 127.0.0.1:8980 | 订阅聚合服务，URL 路径 token |

除 Ovis 外不叠加 Cloudflare Access。鉴权只靠各应用自身凭据：Mem 用 API key，Magpie 用 `MAGPIE_WEB_KEY` 写入的登录 Cookie。Mem CLI 使用域名根地址，MCP 使用 Streamable HTTP，密钥仅放在客户端凭据配置中。模型网关 3425 不接入新 Tunnel。

采用「去掉 Access」而非「给插件路径加 bypass」的原因：Magpie 插件页跑在 opaque-origin 沙箱 iframe 里，其 CORS 预检不带 cookie，会被 Cloudflare Access 拦成 403。Access 全站保护与插件页的 `Origin: null` 请求不兼容，去掉后由 Magpie 原生处理。

## Terraform 管理范围

`main.tf` 管理 9 个资源。一个远程管理的 `gezi-dev` Tunnel、一份 ingress 配置、Google 身份提供方、Ovis Access 应用、五条指向同一 `<tunnel-id>.cfargotunnel.com` 的代理 CNAME。按域名转发所有路径，最后一条规则对未匹配的域名返回 404。状态保存在 R2，服务进程和配对地址由开发机管理。

按 [Cloudflare Tunnel 的 DNS 文档](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/dns/) 保留 `proxied = true`。[Ducter 安装文档](https://github.com/wey-gu/ducter/blob/v0.1.297/docs/install.md#L296-L327) 的 DNS only 要求适用于 A 记录直指服务器、由 Caddy 终止 TLS 的方案。本机复用现有 Tunnel，由 Cloudflare 终止 TLS 并[转发 WebSocket](https://developers.cloudflare.com/network/websockets/)。保持 7777 只监听回环地址，无需运行 `ducter domain` 或另建 Tunnel。

## GitHub Actions

在 Actions → Cloudflare Terraform → Run workflow 选择 `machine/gezi-dev` 分支。工作流需要同时存在于默认分支和机器分支。仅手动触发，使用 GitHub 托管的 Ubuntu runner，仅手动选择 apply 时创建或变更资源，不上传 plan 或 state。

1. 先选 `check`。需要仓库 Secrets `CLOUDFLARE_API_TOKEN`、`R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`。运行格式检查、验证和模拟测试，查询活动区域、DNS、Tunnel，列举私有桶的状态前缀。通过仅代表这些读操作成功，未验证写权限。
2. 配置 `GOOGLE_OAUTH_CLIENT_ID`、`GOOGLE_OAUTH_CLIENT_SECRET` 和 `OVIS_ACCESS_EMAIL` 后选择 `plan` 重跑检查并生成计划。脚本从区域查询账户和区域 ID，设置 R2 endpoint。Terraform 使用私有桶 selfops-tfstate，初始化可能创建状态，计划期间会写入并释放锁。限制桶和工作流日志的访问权限。
3. plan 显示 `No changes` 时结束，不重复 apply。先在 `plan` 模式人工确认计划只含预期变更，核对分支提交未变后再选 `apply`。`terraform apply -auto-approve` 会重新计算计划并立即执行。两次运行之间的代码或远端状态变化可能改变实际操作。部署后 plan 应无变化。

本地验证使用 Terraform 1.13.3，在本目录依次运行 `terraform fmt -check`、`terraform init -backend=false -lockfile=readonly`、`terraform validate`、`terraform test` 和 `bash -n preflight.sh`。模拟测试不连接 Cloudflare。

## Ducter 配对地址

先确认 `https://ducter.gezi.fyi/app` 能显示配对页。使用现有 Named Tunnel，无需另外启动 cloudflared。

1. 运行 `ducter reach add https://ducter.gezi.fyi --kind domain`。
2. 运行 `ducter reach primary https://ducter.gezi.fyi`。
3. 运行 `ducter reach list`，核对配对链接地址。已迁移的实例不保留 ngrok 地址。
4. 在受信任终端运行 `ducter pair`，用新浏览器配对。确认 WebSocket 收到消息，未配对访问 `/ws` 返回 401。不要保存或转发配对链接。

## 新域名连接失败时

1. 用 `ducter reach list` 核对域名和实例身份。探测结果只代表本机当前出口。
2. 对比本机 `http://127.0.0.1:7777/app` 和公网 `https://ducter.gezi.fyi/app`。如果公网在 TLS 握手时断开，分别检查 DNS、直连和代理出口。
3. 若解析器仍缓存 NXDOMAIN，查看 SOA 剩余 TTL 并在过期后复测。Terraform plan 只能确认资源配置，不能验证客户端连接。

## 验收和回退

启动 herdr-web-cloudflared-named.service。用无痕窗口确认 Ovis 跳转 Access，确认订阅入口缺少 token 时返回 404，其他应用使用各自的认证机制，再用对应凭据验证 Mem 读写、Magpie 管理页和沙箱插件。对两个 MCP 路径分别发送 initialize，确认匿名返回 401，携带有效 Bearer Token 返回 200 且能执行 tools/list。不要记录请求头或会话标识。

需单独关闭 MCP 时，在 Mem 回源规则前恢复匹配 `(?i)^/+(remote-api/+)?mcp(/|$)` 的 `http_status:404` 规则，更新测试，审查计划后应用。紧急停止 Named Tunnel 会同时影响五个域名。
