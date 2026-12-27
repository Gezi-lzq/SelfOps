# 用浏览器操作 Herdr

从 https://herdr.gezi.fyi/ 使用授权的 Google 账号登录，在 Alma 侧栏选择 Agents。Cloudflare Access 会话有效期 12 小时。无需安装客户端或连接 VPN。此账号有本机用户的终端权限。

## 安装和验证

在 Linux x86_64 上运行 `mise run herdr:install`。脚本从官方渠道安装 Herdr Core 和 Alma Server，应用数据留在用户目录。使用 systemd 用户服务和 linger。已有 hc 会复用，升级 Alma 后运行 `systemctl --user restart alma-server`。单独重启 Alma 不结束 Core 终端。

通过 [Terraform](../terraform/cloudflare/) 配置域名。Alma 只监听本机 23001，必须保留 Access 的单账号策略和 Tunnel 的 JWT 校验。本机能访问此端口的进程可操作终端。工具审批设为 ask，Alma 自动更新关闭，更新时同步修改安装脚本中的版本和摘要。

运行 `mise run herdr:check` 验证服务、Core 连接和匿名访问。再用本人账号登录确认网页交互。

## 在指定目录启动会话

```sh
hc run --bg --name selfops --label herdr.space=selfops --cwd "$HOME/SelfOps" codex --no-daemon
```

给每个项目设置稳定的 `herdr.space`，否则纯命令行启动的终端可能不出现在 Alma 工作区。使用 `hc ls` 查看会话，使用 `hc attach selfops` 接管。终端可跨 SSH 退出保留，重启机器后需重新启动任务。

关闭公网访问时先撤下 Herdr 专属回源和 DNS，再移除对应的 Access 应用。不要停止共享 Tunnel。
