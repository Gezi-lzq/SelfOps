# Dim

## 目标链路

本机建议使用下面的调用链：

```text
T3 Code → dima acp → Dim Aimux → Magpie http://127.0.0.1:3425/v1 → 具体模型 provider
```

Dim Rust alpha 通过 `openai-compatible` provider 支持兼容 OpenAI Chat Completions 的服务。Magpie 当前本机网关已经监听 `127.0.0.1:3425`，`GET /v1/models` 可读到模型目录，因此不需要为 Dim 编写 Magpie 插件。

## 安装 Dim

Rust alpha 的官方 npm 包是 `dimcode-alpha`，当前命令名为 `dima`，需要 Node.js `^22.19.0 || >=23.11.0`：

```bash
npm install -g dimcode-alpha@alpha
dima --version
```

安装属于全局依赖变更。执行前应确认当前机器仍使用 Node.js 22.19+，并在安装后把实际版本回写到 `STATE.md`。

## Dim 使用 Magpie

在本机配置目录创建一个不含 secret 的 model config，例如 `/home/debian/.config/selfops/dim/model-magpie.json`：

```json
{
  "defaultModel": {
    "providerId": "magpie",
    "modelId": "auto/deepseek-v4.1-flash"
  },
  "providers": [
    {
      "id": "magpie",
      "kind": "openai-compatible",
      "baseUrl": "http://127.0.0.1:3425/v1",
      "models": [
        {
          "id": "auto/deepseek-v4.1-flash",
          "contextWindow": 1000000,
          "maxOutputTokens": 384000,
          "config": {
            "maxTokens": 32768
          }
        }
      ]
    }
  ]
}
```

`modelId` 必须使用 Magpie `/v1/models` 返回的 `id`，不能使用展示名。当前默认模型是 `auto/deepseek-v4.1-flash`。Magpie 的本机回环端点当前可直接读取模型列表。如果后续把 Dim 指向 Caddy 公网 `/magpie`，再增加 Magpie Gateway Key，并把 `apiKeyEnv` 配置为本地 secret 环境变量，不能把 key 写进这个文件。

同步当前 Magpie 模型目录：

```bash
/home/debian/SelfOps/dev/dev-machine/dim/refresh-models
systemctl --user restart t3code.service
```

脚本从 `GET /v1/models` 读取实时模型 ID，同时更新 Pi 的 `~/.pi/agent/models.json`、Pi 默认模型、Dim 的 `model-magpie.json` 和 T3Code 的 `~/.t3/userdata/settings.json`。T3Code 的 Pi provider 会读取 Pi 配置，Dim provider 还维护一份自己的 `customModels` 集合，因此配置文件变化后需要重启 T3Code 让 ACP provider 重新注册。

启动交互式 Dim：

```bash
dima \
  --model-config /home/debian/.config/selfops/dim/model-magpie.json \
  --permission read-only
```

先用 `read-only` 验证链路，再按需要切换权限。Dim alpha 默认使用 `~/.dimcode-alpha` 保存状态，与旧 TypeScript CLI 的 `~/.dimcode` 分开。

## 验证 Dim → Magpie

```bash
curl -fsS http://127.0.0.1:3425/v1/models | jq '.data[] | select(.id == "auto/deepseek-v4.1-flash") | {id,context_window,max_output_tokens}'
dima --model-config /home/debian/.config/selfops/dim/model-magpie.json --permission read-only --prompt '只回复 DIM_MAGPIE_OK'
```

如果模型组被移除或改名，应先从 `/v1/models` 选择一个仍存在的 `id`，再更新本机配置。不要把 Magpie 的 provider token、Gateway Key 或 Dim 登录态提交到 SelfOps。

## T3 Code → Dim

T3 Code 的设置路径是 **Settings → Providers → Add provider → Show more → Local ACP command**。选择运行 T3 server 的本机环境，填写：

- Executable：`/home/debian/.local/share/mise/installs/node/26.13.0/bin/dima`
- Arguments：`acp`、`--model-config`、`/home/debian/.config/selfops/dim/model-magpie.json`
- 追加 arguments：`--home`、`/home/debian/.local/share/dim-t3`
- Display name：`Dim via Magpie`

在同一个 provider 的 **Models → Add custom model** 中加入以下 Magpie model ID，T3 的模型选择器就能在同一个 Dim provider 内切换：

```text
auto/gpt-6.2-sol
auto/gpt-6.3-astra
auto/deepseek-v4-pro-0813
auto/deepseek-v4.1-flash
group/glm-5.4
group/kimi-k3.1-pro
group/qwen4-max
openrouter/openrouter/free
```

这些自定义模型必须同时存在于 `model-magpie.json` 的 `providers[0].models` 中，并同步写入 T3 的 `providerInstances.acpRegistry_dimcode.config.customModels`。同步脚本会把当前 Magpie `/v1/models` 的全部 ID 写入这两处。T3 的 `Default` 对应 Dim ACP 的默认模型，当前是 `auto/deepseek-v4.1-flash`。

T3 会直接启动该命令，不经过 shell 展开。Dim 的 ACP 首版提供 ACP v1，T3 Code 支持 ACP v1，因此可以先按本地命令接入。T3 的 provider 环境必须能找到 `dima`，并且能读取 model config 指向的回环 Magpie。

T3 中首次对话建议使用只读项目，确认模型列表、文本响应和权限询问都正常，再启用写入或命令执行权限。T3 的权限模式只控制 T3 如何处理 ACP 请求，Dim 自身的 `--permission` 仍是另一层控制，应保持两边意图一致。

## 当前不做的事情

- 不把 Dim 做成 Magpie OpenCode plugin。Dim 是 ACP agent，Magpie 是其模型网关。
- 不让 T3 直接调用 Magpie。T3 需要 ACP agent 的会话、权限和工具语义，这些由 Dim 提供。
- 不为 Dim 建立常驻 systemd 服务。T3 负责按 provider 实例启动 `dima acp`，独立调试时直接运行 `dima` 即可。

## 主要来源

- Dim 官方仓库与安装说明：<https://github.com/arcships/dim>
- Dim model config 示例：<https://github.com/arcships/dim/blob/main/crates/dim-agent-aimux/examples/openai.json>
- Dim ACP CLI 合同：<https://github.com/arcships/dim/blob/main/docs/design/acp-gateway-implementation.md>
- T3 Code ACP provider 文档：<https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-acp.md>
- T3 Code 当前 Magpie 本机说明：[`magpie/README.md`](../magpie/README.md)
