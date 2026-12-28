# SelfOps

用 Git 管理开发环境、Agent 技能分发和服务部署。`main` 维护公共入口与模板，`machine/<name>` 记录机器配置和运行事实。先用 `git status --short --branch` 确认分支，再按 [AGENTS.md](./AGENTS.md) 和对应目录的规则操作。

## 从哪里开始

| 任务 | 入口 |
| --- | --- |
| 初始化机器、维护全局工具 | [开发环境](./dev/environment/README.md) |
| 查看机器目标、服务和验证方式 | [开发机索引](./dev/dev-machine/README.md) · [目标](./dev/dev-machine/PLAN.md) · [现状](./dev/dev-machine/STATE.md) |
| 管理技能来源、分组与项目映射 | [Agent Runtime](./dev/agent-runtime/README.md) · [自有技能](./skills/) |
| 部署和备份 Bub | [Bub](./agents/bub/README.md) |
| 管理 GitHub Actions runner | [Runners](./infra/runners/README.md) |
| 运行 Prometheus 和 Grafana | [可观测性](./infra/observability/README.md) |

## 初始化与检查

安装 `mise` 后，在仓库根目录审阅并信任项目配置，运行 `mise install` 和 `mise run doctor`。需要接管全局配置时，按[初始化说明](./dev/environment/README.md)选择 shell 并检查已有配置。

## 检查技能分发

在机器分支选择对应的项目清单，把 `<name>` 替换为机器名。清单中的路径必须适用于当前机器。

```bash
PROJECTS="$PWD/dev/agent-runtime/registry/projects.<name>.toml"
mise run agent:scan -- --projects "$PROJECTS"
mise run agent:plan -- --projects "$PROJECTS"
```

确认计划后才运行 `mise run agent:apply -- --projects "$PROJECTS"`。`--force` 会允许删除和覆盖。更新公共缓存用 `mise run agent:update`，更新后重新检查计划。运行时链接和本地凭据不入库。
