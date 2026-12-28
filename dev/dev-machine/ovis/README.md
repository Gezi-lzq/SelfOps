# Ovis 浏览器入口

打开 https://ovis.gezi.fyi/，使用获准的 Google 账号通过 Cloudflare Access。首次访问时在开发机受信任终端运行 `mise run ovis:pair`，在网页输入短期配对码。配对设备能操作本机终端，请勿分享配对码。Access 会话有效期 12 小时。

## 安装和验证

1. 在 Linux x86_64 运行 `mise run ovis:install`。安装脚本校验官方 Ovis 服务端、网页和 PTY 组件的 SHA-256，复用现有 Herdr Core。保留 systemd 用户服务和 linger。
2. 运行 `mise run ovis:check`，检查网页和脚本、Core 连接、认证及公网跳转。登录后核对工作区和终端。
3. 用 `hc ls` 查看会话。需要新建时运行 `hc run --bg --name selfops --label herdr.space=selfops --cwd "$HOME/SelfOps" codex --no-daemon`。模型由 Agent 自己配置。

沿用 [Named Tunnel](../terraform/cloudflare/) 的 `ovis.gezi.fyi` 域名、单账号限制和 JWT 校验。Ovis 仅监听回环 23001，令牌保存在 `~/.config/selfops/ovis.env`，权限 0600。不启用 Ovis Relay。升级时同步调整安装脚本和 unit 的版本，重新安装后重启 `ovis` 并验证。

## 本机回退

原 Alma 服务已禁用，数据保留。旧 unit 的 `ALMA_ALLOWED_ORIGINS` 仍指向已下线域名。回退前先核对允许来源、回环监听、Tunnel 回源、Access 和应用认证。两者共用 23001 端口，确认配置后先停 Ovis 再启动 Alma。验证匿名访问受限、登录和终端连接正常后再切换自启。验证失败时停止 Alma 并恢复 Ovis。保留 Herdr Core 和共享 Tunnel 运行。
