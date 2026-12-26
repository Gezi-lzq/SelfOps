# magpie

本机 magpie CLI 安装在 `/home/debian/.local/bin/magpie`，作为 systemd user service
`magpie.service` 运行 headless Web 管理页和本地网关。

- API：`127.0.0.1:3425`
- Web：`127.0.0.1:3430`（仅供本机专用 Caddy 反代，公网入口不直接触达 Magpie）
- unit 模板：`systemd/magpie.service`
- 当前用户配置：`/home/debian/.config/systemd/user/magpie.service`
- secret：`/home/debian/.config/selfops/magpie.env`，权限 `600`，不提交仓库
- 管理页登录凭证：`/home/debian/.config/selfops/magpie-web-login`，权限 `600`，不加载进服务环境
- 公网管理页：`https://magpie.gezi.fyi/`，Cloudflare Access + Magpie Web key
- 公网 API：不由本次 UI Tunnel 暴露，仍使用本机网关端口和独立 Magpie Gateway Key
- 验证：`systemctl --user is-active magpie.service`、`curl -fsS http://127.0.0.1:3425/v1/models`

应用模板：

```bash
mkdir -p ~/.config/systemd/user
cp magpie.env.example ~/.config/selfops/magpie.env
cp systemd/magpie.service ~/.config/systemd/user/magpie.service
systemctl --user daemon-reload
systemctl --user enable --now magpie.service
```

公网管理页由 Cloudflare Tunnel 回源到本机专用 Caddy `127.0.0.1:8781`，再转发到 Magpie `127.0.0.1:3430`。Caddy 不注入管理 Cookie，也不绕过插件路径。Magpie 通过固定 `MAGPIE_WEB_KEY` 生成长期 Web 会话，首次登录使用 Magpie 输出的 `/?k=<MAGPIE_WEB_KEY>` 链接，凭证只保存在本机 `~/.config/selfops/magpie.env`，不入 Git。`MAGPIE_WEB_URL=https://magpie.gezi.fyi` 用于让 Magpie 生成正确的公网链接。
`MAGPIE_PUBLIC_API_KEY` 使用
`magpie gateway-key add <name>` 生成，保护对外模型端点。三者不要复用。

## 本地 Kiro 插件

`plugins/kiro-local` 是 `magpie-community/plugins` 的 `packages/kiro` 本地副本，
基于 commit `8d6ae180766d653bd7d378432a00060c49a4584e`。本机定制删除
`generateAssistantResponse` 请求中 `userInputMessage.modelId`，避免 Kiro 返回
`INVALID_MODEL_ID`；登录后仍保留虚拟 `Auto` 模型，供 Kiro 自动选模。

Magpie 直接加载该目录，不依赖 GitHub fork 或 npm 发布：

```bash
magpie plugin add /home/debian/SelfOps/dev/dev-machine/magpie/plugins/kiro-local
magpie plugin move kiro
```

更新上游副本时重新同步 `packages/kiro`，保留上述两处定制和
`builderid.test.mjs` 中对应断言，然后先运行插件测试再迁移。
