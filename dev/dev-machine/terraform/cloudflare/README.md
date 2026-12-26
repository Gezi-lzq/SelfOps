# gezi-dev 的 Cloudflare Named Tunnel

首期只发布两个浏览器入口。Named Tunnel 回源到各服务的本地边界。Nowledge Mem 使用本机端口，Magpie 使用专用 Caddy 反代端口，避免公网 Tunnel 直接触达 Magpie。现有 ngrok 和旧 Caddy 路由继续承载旧客户端及其他服务。

| 浏览器入口 | 本机回源 | 应用认证 |
| --- | --- | --- |
| https://mem.gezi.fyi/app/ | 127.0.0.1:14242 | Mem API key |
| https://magpie.gezi.fyi/ | 127.0.0.1:8781 -> 127.0.0.1:3430 | Magpie Web key |

公网不叠加 Cloudflare Access。鉴权只靠各应用自身凭据：Mem 用 API key，Magpie 用 `MAGPIE_WEB_KEY` 写入的登录 Cookie。Mem 的 /mcp 和 /remote-api/mcp 路径及其子路径返回 404。模型网关 3425 不接入新 Tunnel。

采用「去掉 Access」而非「给插件路径加 bypass」的原因：Magpie 插件页跑在 opaque-origin 沙箱 iframe 里，其 CORS 预检不带 cookie，会被 Cloudflare Access 拦成 403。Access 全站保护与插件页的 `Origin: null` 请求不兼容，去掉后由 Magpie 原生处理。

## GitHub Actions

在 Actions → Cloudflare Terraform → Run workflow 选择 `machine/gezi-dev` 分支。工作流需要同时存在于默认分支和机器分支。仅手动触发，使用 GitHub 托管的 Ubuntu runner，仅手动选择 apply 时创建或变更资源，不上传 plan 或 state。

1. 先选 `check`。需要仓库 Secrets `CLOUDFLARE_API_TOKEN`、`R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`。运行格式检查、验证和模拟测试，查询活动区域、DNS、Tunnel，列举私有桶的状态前缀。通过仅代表这些读操作成功，未验证写权限。
2. 选择 `plan` 重跑检查并生成计划。脚本从区域查询账户和区域 ID，设置 R2 endpoint。Terraform 使用私有桶 selfops-tfstate，初始化可能创建状态，计划期间会写入并释放锁。限制桶和工作流日志的访问权限。
3. 审查变更范围。当前空态预期新增一个 Tunnel、一份配置、两个 DNS 记录。若出现删除、替换、更新或已有资源冲突，先排查。apply 时 bootstrap.sh 会校验计划动作，超出批准范围即中止。创建 Tunnel 后，连接令牌需通过安全方式存入 `~/.config/selfops/cloudflare-tunnel-token`，权限 600。用 herdr-web/install.sh 渲染 unit 时也会更新旧入口的 unit，启动前核对差异。

本地验证使用 Terraform 1.13.3，在本目录依次运行 `terraform fmt -check`、`terraform init -backend=false -lockfile=readonly`、`terraform validate`、`terraform test` 和 `bash -n preflight.sh`。模拟测试不连接 Cloudflare。

## 验收和回退

启动 herdr-web-cloudflared-named.service。用无痕窗口确认匿名访问各应用自身登录页，再用对应凭据验证 Mem 读写、Magpie 管理页和沙箱插件。登录后确认两条 MCP 路径均返回 404。核查其他网卡、NetBird ACL 和旧 ngrok 路径。

异常时停止 Named Tunnel。旧入口仍有客户端依赖，单独迁移并验收后再停用 ngrok，保留其配置一周。