# Mihomo

管理开发机的 Mihomo TUN、订阅更新和 NetBird 共存策略。

## gezi-dev 原生订阅

[模板](./airport-provider.yaml.tmpl)只从 `airport` 订阅取节点。TUN、DNS、私网排除、Cloudflare Tunnel 直连和 AI 分流规则由本机维护。外部流量默认走香港组，国内和内网直连。保持 `mihomo-subscription.timer` 禁用，旧更新器会覆盖本机配置。

- AI 组只允许手动选择已核验的台湾住宅节点。首次启动或选中节点被移除时，首项 `REJECT` 阻止自动切换。连接失败时不切换。
- 同名节点的出口也可能变化。换节点前核验出口地区、网络类型和风险。订阅刷新不做这项检查。
- 每 900 秒尝试更新。刷新失败时继续用 `/etc/mihomo/airport.yaml`。首次部署若订阅不可用，需从同源可信快照预置含 `proxies` 的缓存。缓存含凭证，保持 root 所有、权限 `0600`。

### 应用模板

1. 用 `sudoedit /etc/mihomo/airport.env` 维护单行 `AIRPORT_SUBSCRIPTION_URL='https://…'`，确认文件为 root 所有、权限 `0600`。修改 env 后要重新渲染，Mihomo 只读渲染后的配置。
2. 在仓库根目录生成候选配置。先用私有权限创建缓存文件，避免首次下载时其他用户能读取凭证。已有缓存保留原内容。

```bash
sudo /usr/bin/python3 -I - <<'PYTHON'
import json, os, pathlib, shlex
os.umask(0o077)
base = pathlib.Path('/etc/mihomo')
key, value = (base / 'airport.env').read_text().strip().split('=', 1)
url, = shlex.split(value)
assert key == 'AIRPORT_SUBSCRIPTION_URL' and url.startswith('https://')
cache = base / 'airport.yaml'
if not cache.exists():
    cache.touch(mode=0o600, exist_ok=False)
assert cache.stat().st_uid == 0 and cache.stat().st_mode & 0o777 == 0o600
template = pathlib.Path('dev/dev-machine/mihomo/airport-provider.yaml.tmpl').read_text()
with (base / 'config.yaml.next').open('x') as output:
    output.write(template.replace('"__AIRPORT_URL__"', json.dumps(url)))
PYTHON
```

3. 校验通过后，备份当前配置，替换并重启。验收失败时恢复该备份并重启。

```bash
sudo /usr/local/bin/mihomo -t -d /etc/mihomo -f /etc/mihomo/config.yaml.next &&
sudo cp -p /etc/mihomo/config.yaml "/etc/mihomo/config.yaml.before-$(date -u +%Y%m%dT%H%M%SZ)" &&
sudo mv /etc/mihomo/config.yaml.next /etc/mihomo/config.yaml &&
sudo systemctl restart mihomo
```

4. 检查当前选择、候选和缓存时间。`updatedAt` 可能来自预置缓存。

```bash
curl -fsS http://127.0.0.1:9090/proxies | jq '.proxies["🤖 AI"] | {now, all}'
curl -fsS http://127.0.0.1:9090/providers/proxies/airport | jq '{updatedAt, count: (.proxies | length)}'
```

5. 首次部署时手动选择已核验的节点。下例选择台湾 05。已有选择时跳过切换，直接检查 ChatGPT 出口地区为 `TW`。

```bash
curl -fsS -X PUT 'http://127.0.0.1:9090/proxies/%F0%9F%A4%96%20AI' -H 'Content-Type: application/json' -d '{"name":"🇨🇳 台湾 05 家宽"}'
curl -fsS https://chatgpt.com/cdn-cgi/trace | grep '^loc='
```

## 旧更新器（本机已停用）

以下安装、定时更新和回滚步骤仅供恢复旧模式时使用。

- Mihomo 监听 localhost，并通过 TUN 接管默认公网流量。
- 私网地址段保持排除，避免 NetBird overlay、容器网络和本机流量进入代理。
- 不注入 NetBird 专用规则；NetBird 的公网控制面、STUN/TURN 和 Relay 流量由订阅原有规则决定。
- 订阅中的代理节点声明按名称稳定排序，消除提供方随机排序造成的伪配置变化。
- 订阅渲染后的配置与当前配置完全一致时，不重启 Mihomo。
- 只有代理入口域名轮换时，默认每 `86400` 秒应用一次；节点、端口、凭证、规则等实质变化仍立即应用。

入口域名刷新间隔可在本机 env 中覆盖：

```bash
MIHOMO_SERVER_REFRESH_INTERVAL=86400
```

### 文件

- `update-mihomo-subscription`：下载订阅、注入本机策略、校验配置并按需重启。
- `install.sh`：安装更新器和 systemd system units。
- `systemd/`：Mihomo 服务及订阅更新 timer。

订阅 URL 只保存在本机：

```text
/etc/mihomo/subscription.env
```

文件格式：

```bash
MIHOMO_SUBSCRIPTION_URL='https://provider.example/subscription'
MIHOMO_BACKUP_URL='https://backup.example/subscription'
```

该文件必须由 root 拥有且权限为 `600`，不得提交仓库。已存在时不要用 `/dev/null` 初始化，直接用 `sudoedit` 修改。

### 本地聚合模式

仓库的 systemd 服务设置 `MIHOMO_AGGREGATE=1`。每 15 分钟以 debian 身份读取 `/home/debian/.local/state/proxy/clash.yaml`，不请求公网订阅，不再单独导入备用源。聚合服务每 6 小时刷新。日常组按付费、免费、DIRECT 兜底，AI 组不加入日常组。保留 TUN、私网排除和基础设施直连，把域名策略同时用于普通解析和节点解析。读取或校验失败保留运行配置。

安装前预检：`sudo env MIHOMO_AGGREGATE=1 bash dev/dev-machine/mihomo/update-mihomo-subscription --check`。确认候选数量和备用池变化后再安装。回退时用 systemd override 把 `MIHOMO_AGGREGATE` 设为 `0`，恢复 6 小时定时器，再从原有 root env 更新。直接运行脚本不带该变量时仍走旧模式。

### 原主备模式

- 每 6 小时尝试更新两条 HTTPS 订阅。主源提供规则和节点；备用源用 `clash.meta` 请求 YAML，只接收 VLESS、Hysteria2、SS 节点，过滤流量和到期提示。`[备用] ` 是保留前缀。
- 两源分别校验，使用同一个 `config.yaml.last-known-good` 分区回退。下载或校验失败时，日志出现 `using last-known-good`；另一源仍可刷新。首次没有该源缓存时停止更新，不覆盖当前配置。合并后再校验，重启后验收失败则回滚整份配置。
- 取消备用时移除 `MIHOMO_BACKUP_URL` 再运行更新服务。更换订阅地址时检查日志，若复用缓存，旧节点仍在使用。
- `--check` 只预检，不安装。使用缓存也可能通过，注意检查警告。`--status` 显示当前选择与各级探测结果；超过 180 秒的记录算未知。

```bash
sudo /usr/local/sbin/update-mihomo-subscription --check
sudo /usr/local/sbin/update-mihomo-subscription --status
```

在本机运行隔离测试，使用模拟订阅和 loopback 代理验证缓存及切换、切回，不更改生产出口：

```bash
/usr/bin/python3 -I dev/dev-machine/mihomo/test-subscription.py
```

### 安装

```bash
sudo install -d -m 0755 /etc/mihomo
sudo install -m 0600 /dev/null /etc/mihomo/subscription.env
sudoedit /etc/mihomo/subscription.env
sudo ./dev/dev-machine/mihomo/install.sh
```

已有 timer 保持原来的 enabled 状态。首次安装后手动执行更新：

```bash
sudo systemctl start mihomo-subscription.service
```

### 验证

```bash
sudo bash -n /usr/local/sbin/update-mihomo-subscription
sudo /usr/local/bin/mihomo -t -d /etc/mihomo -f /etc/mihomo/config.yaml
systemctl status mihomo mihomo-subscription.timer
netbird status --detail
```

NetBird 建立 P2P 时会显示：

```text
Connection type: P2P
```

回退到 Relay 时，应结合 Mihomo 日志确认公网 Relay 实际命中的策略；不要仅凭 `netbird status` 推断是否使用代理节点。

### DNS 与更新验收（2026-10-18）

- 订阅更新器显式注入 `dns.enable: true`、loopback DNS listener 和 `redir-host`，避免只有 TUN DNS 劫持、没有可用解析器。
- 当前机器 DNS 上游为局域网网关 `10.0.0.1` 和 `1.1.1.1`；代理入口域名使用相同上游。迁移机器前应核对网关。
- NetBird 私有域名继续由 systemd-resolved 的 wt0 专用路由处理；不把私有域名转移到 Meta。
- 更新器用 flock 防止并发，临时订阅和配置使用私有权限。
- 每次应用配置后验证系统域名解析、TUN HTTPS 和显式 HTTP 代理 HTTPS；有界重试失败后恢复旧配置并再次检查。
- 成功配置保留在 `/etc/mihomo/config.yaml.last-known-good`，不纳入 Git。旧配置自身不健康时，回滚仍可能失败，更新器会明确报错。
- 这些检查验证更新时的可用性，不保证未来节点或上游始终可用。

### 主节点组自动切换

- `🔰 选择节点` 使用 `fallback`：主源付费（优先香港 Z02、Z11）→ 备用 → 主源免费 → `DIRECT`。按名称中的 `免费` 或 `free`（忽略大小写）识别免费节点，其余主源候选按付费处理，不判断账号余额。其他业务组仍按主源策略分流。
- 优先使用排序靠前且探测正常的节点；全部代理候选探测失败时尝试 DIRECT。优先节点恢复后可能自动切回。
- 每 60 秒主动检测，单次超时 5000ms，`lazy: false`。使用直连可达的 `https://www.apple.com/library/test/success.html`，期望 HTTP 200。
- 探测只代表检测地址可达，不能证明节点能访问每个业务目的地；DIRECT 也不能保证原本无法直连的服务恢复。
- 2026-10-18 已验证实际订阅更新、服务重启后组类型及 DIRECT 末位保留；隔离实例使用不可达模拟节点验证自动选择 DIRECT 并完成 HTTPS 请求。未停用正式订阅节点，也未模拟整套外网故障。

### 独立复核补充（2026-10-18）

- 修正 DIRECT 兜底与 Google-only 更新验收冲突：正常状态检查 Google；只有 controller 确认主组已选择 DIRECT、所有代理在同一 Apple 探测下失败、DIRECT 成功且各项记录在 180 秒内时，才可改用 Apple 验证系统 DNS/TUN/HTTP 代理并接受降级，明确输出 DEGRADED 警告。
- 等待探测收敛采用 90 秒窗口，每轮网络调用独立超时，最后一轮可能令总时长超过窗口。controller 设置 secret 时从本机配置读取 Bearer，不输出凭证。
- 隔离测试通过：两个不可达节点自动回退 DIRECT、完整降级验收、controller 认证、拒绝存活节点矛盾状态与过期记录。独立 subagent 完成代码及安全只读复核。
- 未注入生产回滚故障、未停用正式节点、未验证整机重启或异地网络；降级警告目前在 journal，没有额外告警通知。
