# 订阅聚合服务（proxy.gezi.fyi）

在开发机聚合两个机场订阅，输出一份供 macOS / 手机 / 本机订阅的 clash 配置：日常浏览沿用第一订阅的完整规则，AI 流量单独锁定到第二订阅的干净住宅节点。

## 流水线

```
pipeline.py（systemd timer，每 6 小时）
  → fetch    抓取两个订阅（PRIMARY_SUB_URL + SECONDARY_SUB_URL）
  → select   从第二订阅按 config.yaml 的 ai_group.include 抽住宅节点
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
SECONDARY_SUB_URL='https://…'    # 第二订阅，只抽住宅节点（赔钱机场）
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

- AI 分组是 `select`，只列住宅节点，不定地区内自动择快；节点失效时 AI 会直接失败而不是漂到别的地区。
- 切换 AI 节点、增删地区，改 `config.yaml` 的 `ai_group.include`，跑一次 `systemctl --user start proxy-pipeline.service` 生效。
- IP 纯净度自动评分（住宅/机房判定、欺诈分）是后续阶段；当前用手动白名单 `include` 代替。
- iKuuu 的 `.qpon` 节点只经它自带的 `nameserver-policy`（`*.v51124-4.qpon → tcp://…9fe06a.fyi:8080`）才能解析出 A 记录，公共 DNS 查不到。这份 dns 随基底继承进了产物；导入到客户端时，确认没有开启会覆盖订阅 DNS 的「DNS 覆写」，否则 `.qpon` 会再次 `couldn't find ip`。非 mihomo 内核客户端可能不认 `nameserver-policy`。