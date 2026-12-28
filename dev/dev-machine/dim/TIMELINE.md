# Dim Timeline 研究

## 结论

Dim 的 Timeline 是每个 agent branch 的事实日志和时间总线。事件写入后由 Timeline 分配单调递增的 branch-local sequence，订阅该分支的状态机按 sequence 消费事件。它同时承担三件事：保存会影响后续决策的事实、驱动插件状态机、在重启或分支继承时重建状态。

Timeline 的核心不是“聊天记录”。模型消息、工具调用、审批、输入消费、压缩结果、分支创建和协作结果只有在会影响后续行为时才成为事件。瞬时内存状态和副作用本身不写入总线，副作用完成后由所有者写入结果事实。

## 关键不变量

### 顺序由 sequence 决定

执行完成先后、插件调度先后和网络返回先后都不定义业务顺序。状态机只依赖 Timeline sequence。事件已经写入也不代表所有订阅者已经处理，控制事件在所属 Dispatcher 消费后才生效。

### 状态有唯一所有者

每份业务状态由一个状态机拥有。其他状态机可以消费相同事件并构造自己的视图，但不能读取拥有者的内存状态来做决定。状态机应能用“自己消费过的 Timeline 历史 + 重新读取外部状态”恢复到等价状态。

### 重放不重新执行副作用

模型请求、工具执行、文件写入和网络调用发生在 Timeline 外。Timeline 只记录它们影响后续行为的结果。重启、插件重载、Timeline 重建和分支继承都只重放事实，不再次执行已经发生的副作用。重载时仍在途的工作由原所有者结算为终态，不恢复为一个新的执行尝试。

### 写入前由产生方复核

状态机做出决定后到提交事件前可能发生新的事件。产生方在写入前根据自己已消费的历史复核待写内容，Timeline 不替它做业务判断。`before` 变形钩子可以改变待提交字段，消费方以最终提交事件为准。

## Branch 与 TimelineTree

每个 branch 有自己的 Timeline 和本地 sequence，同时通过父 branch、`branch_point`、`create_anchor` 组成 Timeline tree。子 branch 继承父 branch 在固定位置以前的历史前缀，之后拥有自己的事件流。

Dim 的 branch 创建不是复制当前内存上下文。`branch/create` 事件先固定继承位置，再由 `TimelineTree` 异步构建子 Timeline。子 branch 只有完成 `branch/start` 和首条 `input/message` 后才对外发布。创建未完成时会写 `branch/create-failed`，已完成的 branch 不会因调用方断线而回滚。

模型触发的默认分支截点位于当前 request 的 `model-start` 之前，避免切开未完成的模型输出或工具批次。显式 sequence 截点必须是合法因果位置，越界不会静默移动到别的位置。

## 插件如何参与

插件以 Timeline 订阅者或拥有者身份接入。典型流程是：

1. 入口状态机登记自己的资源和在途工作。
2. 通过 Dispatcher 提交一份带类型契约的事件。
3. handler 快速返回，把异步工作交给自己的 owner 状态机。
4. owner 在成功、失败、取消和关闭路径写入明确终态。
5. 重启时由事件历史恢复 owner 状态，不依赖上一次进程的内存句柄。

审批、压缩、分支创建、Session 广播和后台执行都遵循这条边界。Dim 不使用一个全局后台任务账本，后台工作的身份和结果由 Collaboration、BackgroundExec 等具体能力拥有。

## Timeline 与模型上下文

Timeline 是事实源，模型上下文是由事实投影出的视图。`input/consumed` 标记输入被 Loop 消费的位置，模型历史据此放置用户输入。压缩提交 `context/compaction` 事实，后续上下文准备从最终 cursor 和 summary 重建请求。恢复快照只是加速材料，缺失时仍可回退到事实重放，不能替代事实。

## 导出和排查

Dim 提供 `dimcode export SESSION_ID` 导出完整 Timeline。输出是版本化 JSONL，包含 header、branch directory、每个 branch 从 sequence 1 到 head 的全部事件和 end 记录。导出使用同版本 App Server 的只读 Timeline reader，在一个 SQLite read transaction 中读取，适合评估和故障排查。

```bash
dima export SESSION_ID --output /tmp/session-timeline.jsonl
```

导出包含 prompt、代码、工具输入输出和模型调用事实，属于敏感数据。它不读取 provider、credential 或 settings 表，但用户写进 Timeline 的 secret 仍可能出现在导出中。输出文件使用私有权限并拒绝覆盖已有文件。

CLI 交互界面还提供 `/timeline`、`/lines`、`/branch` 和 `/fork`，分别用于查看事件链、跟踪分支线、创建分支和从既有位置派生调查线。

## 对当前 T3 / Magpie 集成的意义

- T3 通过 ACP 连接的是 Dim 的 Session 投影，不直接读取 Timeline 数据库。
- Magpie 只负责 Dim 的模型请求，模型 provider 不拥有 Timeline、branch 或审批状态。
- Dim 的 ACP gateway 负责把 Session、turn、approval、question 和 branch 能力投影到 ACP。重连时它根据公开 RPC 和 Timeline 所有者恢复状态，不应在 T3 侧另建一份会话账本。
- 排查 T3 → Dim → Magpie 的问题时，应先区分 ACP 传输失败、Dim Timeline/owner 状态和 Magpie 模型请求失败。三者的事实来源不同。

## 来源

- [Timeline 总纲](https://github.com/arcships/dim/blob/main/docs/architecture/rust-agent/time-bus.md)
- [事件驱动约定](https://github.com/arcships/dim/blob/main/docs/architecture/rust-agent/event-driven-flows.md)
- [Timeline 分支设计](https://github.com/arcships/dim/blob/main/docs/design/timeline-branches.md)
- [Timeline 导出设计](https://github.com/arcships/dim/blob/main/docs/design/appserver/timeline-export.md)
- [Dim 官方 README](https://github.com/arcships/dim/blob/main/README.md)
