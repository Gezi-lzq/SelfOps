# Dim 与 Magpie

## 安装 Dim

Rust alpha 的官方 npm 包是 `dimcode-alpha`，当前命令名为 `dima`，需要 Node.js `^22.19.0 || >=23.11.0`：

```bash
npm install -g dimcode-alpha@alpha
dima --version
```

安装属于全局依赖变更。执行前应确认当前机器仍使用 Node.js 22.19+，并在安装后把实际版本回写到 `STATE.md`。

## 使用 Magpie 原生目录

Magpie 维护 Pi 和 T3 的两个独立实例。T3 的 `magpie` 使用 Claude Code，`magpie-codex` 使用 Codex。原生 Codex 保留自己的模型配置。仅在首次接入或恢复时执行以下命令，避免重复设置默认模型。

```bash
magpie t3code provider magpie
```

```bash
magpie pi auto/deepseek-v4.1-flash
```

```bash
magpie dim auto/deepseek-v4.1-flash
```

T3 的 Dim 使用独立数据目录。给该目录单独接入内置 Magpie Provider。

```bash
DIMCODE_HOME="$HOME/.local/share/dim-t3" magpie dim auto/deepseek-v4.1-flash
```

在 T3 的 Local ACP command 中使用 `dima` 的绝对路径。参数为 `acp --home /home/debian/.local/share/dim-t3`。保留原实例 ID `acpRegistry_dimcode`。移除旧的 `--model-config` 及对应路径，清除原先从网关复制的 `customModels`。Dim 在 ACP 会话初始化时通过 `configOptions` 提供目录和当前模型。

## 刷新独立 Dim 目录

Magpie 的原生同步按当前 Dim 数据目录执行。用户级路径单元监听 Magpie 生成的 T3 Codex 和 Pi 目录，变化时调用 [refresh-models](./refresh-models) 刷新 T3 Dim。用户服务启动时也刷新一次。脚本不写 T3 设置，不重设默认值，不重启客户端。

在本目录执行以下命令。

```bash
systemd-analyze --user verify ./magpie-dim.{path,service}
```

```bash
systemctl --user enable --now "$PWD"/magpie-dim.{path,service}
```

检查路径单元和最近一次刷新结果。预期分别为 `active` 和 `success`。

```bash
systemctl --user is-active magpie-dim.path
```

```bash
systemctl --user show magpie-dim.service -p Result
```

网关离线时刷新可能失败。恢复后可手动执行以下命令，核对结果与网关目录。

```bash
./refresh-models
```

```bash
curl -fsS http://127.0.0.1:3425/v1/models | jq -r '.data[].id'
```

模型变更后用新会话验证。T3 的 Claude Code 入口可能为长上下文模型附加 `[1m]`。保留现有会话和隐藏偏好。不要将密钥、认证状态或应用备份提交到仓库。

## 参考

- [Magpie 目录同步](https://github.com/yetone/magpie/blob/v0.1.7906/internal/agent/sync.go)
- [T3 Code 集成](https://github.com/yetone/magpie/blob/v0.1.7906/internal/agent/t3code.go)
- [Dim 集成](https://github.com/yetone/magpie/blob/v0.1.7906/internal/agent/dim.go)
- [Dim ACP 协议](https://github.com/arcships/dim/blob/main/docs/design/acp-gateway-implementation.md)
