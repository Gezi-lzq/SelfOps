# 订阅聚合服务（proxy.gezi.fyi）

在开发机聚合两个机场订阅。日常浏览沿用第一订阅的规则，AI 组只接收通过出口检查的第二订阅节点。

## 流水线

```
pipeline.py（systemd timer，每 6 小时）
  → fetch    抓取两个订阅（PRIMARY_SUB_URL + SECONDARY_SUB_URL）
  → select   按 ai_group.include 初筛候选
  → quality  核实出口地区、网络类型和风险，优先保留上次合格节点
  → merge    注入基底 + 加「🤖 AI 节点」分组 + prepend AI 规则
  → write    输出 ~/.local/state/proxy/clash.yaml（权限 600）

serve.py（systemd user service，常驻）
  → 监听 127.0.0.1:8980，仅当 URL 路径携带 SERVE_TOKEN 才返回订阅
```

Cloudflare Named Tunnel 把 `proxy.gezi.fyi` 回源到 `127.0.0.1:8980`。

## 文件

- `config.yaml`：非敏感配置（节点前缀、AI 分组、include 关键字、AI 规则），随仓库提交。
- `pipeline.py`：抓取、抽取、合并、校验、输出。
- `serve.py`：token 鉴权的订阅静态服务。
- `install.sh`：安装 systemd 用户服务（`proxy-pipeline.timer` + `proxy-serve.service`）。
- `check.sh`：抓取校验 + 本地带 token 取订阅。
- `test_pipeline.py`：纯逻辑自测（模拟订阅，不访问网络）。

## 敏感配置

`~/.config/selfops/proxy/subscription.env`（权限 600，不提交仓库）：

```bash
PRIMARY_SUB_URL='https://…'      # 第一订阅，提供规则与分组（iKuuu）
SECONDARY_SUB_URL='https://…'    # 第二订阅，提供 AI 候选
SERVE_TOKEN='…'                  # 订阅访问 token，串进 URL
```

## 安装

```bash
# 先写 subscription.env，再安装
bash dev/dev-machine/proxy/install.sh
# 手动跑一次生成订阅
systemctl --user start proxy-pipeline.service
# 本地验收
bash dev/dev-machine/proxy/check.sh
```

## 订阅地址

```
https://proxy.gezi.fyi/<SERVE_TOKEN>/clash.yaml
```

macOS / 手机在 Clash Verge / 对应客户端里导入这个 URL 即可。token 在 URL 里，不要分享。

## 验收

1. `systemctl --user status proxy-serve.service proxy-pipeline.timer` 均 active。
2. `bash dev/dev-machine/proxy/check.sh` 全绿。
3. 浏览器/客户端访问 `https://proxy.gezi.fyi/<token>/clash.yaml` 返回 YAML，不带 token 返回 404。

## 约定与后续

- AI 分组是 `select`，只列通过准入检查的节点，不自动测速切换；节点失效时 AI 会直接失败而不是漂到别的地区。
- `ai_group.include` 只按名字初筛。`quality.allowed_countries` 是 [OpenAI 支持地区](https://help.openai.com/en/articles/7947663) 的人工维护子集，当前只允许 TW。变更前复核官方名单。这个策略不代表其他服务也支持相同地区。
- `quality.py` 使用临时的 Mihomo 和配置中的物理网卡，分别访问 Cloudflare、ChatGPT 的 `/cdn-cgi/trace`。两个站点均能看到出口 IP；把不同的出口 IP 提交给 ProxyCheck v3，同一轮查重。采样不是对所有网站、所有时刻或账号安全的保证。
- 两次 trace 前、之间和结束后分别新建到 `auth.openai.com:443` 的 TLS 连接并验证证书。只向本机代理发送 CONNECT，不向登录服务发送 HTTP 请求。任一握手失败即淘汰，报告记录 `auth-tls:轮次:错误类型`，不重试掩盖失败。trace 失败记录域名和 curl 错误码，同轮不重试。三次成功只代表采样期间 TLS 可用，不验证账号登录，也不测登录域名出口 IP。
- `clash.quality.history.json` 只保存每个候选节点的匿名出口指纹、时间戳和站点维度的变化统计。聚合每次刷新追加样本，保留 30 天；报告展示 7 天和 30 天窗口。样本不足时只显示未知，不把首次观测伪装成稳定结论。
- 两处 trace 的地区和 ProxyCheck 地区必须一致且在白名单内。接受 Residential 和 Business，排除 hosting、proxy、vpn、tor、compromised、scraper、anonymous 标记。评分为 100 减去较高的风险值，最低 80。上轮首选合格就不换，否则依次比较历史变化率、单出口和分数。客户端手动选择可能覆盖默认顺序。
- 查看 `~/.local/state/proxy/clash.quality.json` 中最近一次评估的地区、网络、分数和拒绝原因。探测或评分失败不入选。无合格节点则 AI 组仅含 REJECT，不转到日常节点；源订阅抓取或配置校验失败不覆盖旧文件。客户端需要更新订阅才能收到变化。
- 手动刷新：`systemctl --user start proxy-pipeline.service`。确认 `clash.yaml` 已更新，且 AI 组不是 REJECT。`--check` 不发布，空组时退出失败。
- iKuuu 的 `.qpon` 节点只经它自带的 `nameserver-policy`（`*.v51124-4.qpon → tcp://…9fe06a.fyi:8080`）才能解析出 A 记录，公共 DNS 查不到。这份 dns 随基底继承进了产物；导入到客户端时，确认没有开启会覆盖订阅 DNS 的「DNS 覆写」，否则 `.qpon` 会再次 `couldn't find ip`。非 mihomo 内核客户端可能不认 `nameserver-policy`。
