# gezi-dev 上的 T3 会话补偿同步

保留官方 Hook。用户级 timer 每小时的 00、10、20、30、40、50 分运行一次，关机错过的任务由 systemd 补跑。无需收尾。只读查询 T3 v2 SQLite 中用户创建、未删除、未归档且有原生 ID 的会话，跳过子任务。覆盖 Codex、Claude Code、Pi 和 Antigravity。

本机使用 ~/SelfOps、系统 Python 3、mise 的 codex、nmem CLI 和个人 Default 空间。首次运行处理过去 24 小时更新的会话，较早记录以手工补导为基线。之后比较 provider 更新时间和文件大小、修改时间。Codex 重开后可能有多个 rollout，由 state_5.sqlite 选择当前文件。Antigravity 同时检查 WAL。T3 或 provider 升级后需复核表结构和路径。

调用 `nmem t capture` 并查询 `capture-status`，确认原生 Thread ID 和写入结果后才推进进度。普通失败下一轮重试。历史分叉时根据 `nmem t recover` 只读预览标记冲突，保留已有历史，文件或 provider 状态改变后再检查。不要强制覆盖。进度、冲突 ID 和健康状态仅保存在本机用户私有目录，正文由 nmem 按其捕获策略处理。

## 操作

在仓库根目录执行以下命令。

~~~bash
/usr/bin/python3 -B dev/dev-machine/t3-nmem-sync/sync.py --dry-run
bash dev/dev-machine/t3-nmem-sync/install.sh
systemctl --user list-timers t3-nmem-sync.timer
systemctl --user start t3-nmem-sync.service
journalctl --user -u t3-nmem-sync.service -n 20
sqlite3 -readonly ~/.local/state/selfops/t3-nmem-sync/state.sqlite 'SELECT * FROM health; SELECT id FROM conflicts;'
~~~

检查 Codex 的 Nowledge Stop Hook 信任状态。异常和恢复写入用户 journal，未接入外部通知。出现 review-required 时在 Codex 的 /hooks 中审核插件。其他来源以实际捕获回执判断。停用时执行 `systemctl --user disable --now t3-nmem-sync.timer`，已启动的同步会自行结束。

## 验证

~~~bash
cd dev/dev-machine/t3-nmem-sync
bash -n install.sh
/usr/bin/python3 -B -m unittest -v
systemd-analyze --user verify ./t3-nmem-sync.{service,timer}
~~~
