# 共享公网服务

保留原有的两个用户服务名，避免影响已有的监控与重启流程。

- `herdr-web-proxy.service` 只负责 Magpie Web。Caddy 在回环端口 8781 代理 3430。
- `herdr-web-cloudflared-named.service` 使用本地 `~/.config/selfops/cloudflare-tunnel-token` 启动共享 Tunnel。停止它会中断[路由清单](../terraform/cloudflare/)中的所有公网入口。

运行 `bash dev/dev-machine/herdr-web/install.sh` 渲染并启用服务。重启代理会短暂影响 Magpie Web。通过 `curl -I http://127.0.0.1:8781/` 确认匿名请求返回 401。

[Ovis 浏览器访问](../ovis/) 经 [Cloudflare Access](../terraform/cloudflare/) 直达 Ovis，不通过 Caddy。
