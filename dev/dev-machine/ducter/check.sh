#!/usr/bin/env bash
# 检查 gezi-dev 的 Ducter，不生成配对码，不读取任务内容。
set -euo pipefail
base=https://ducter.gezi.fyi
fail() { printf '失败：%s\n' "$*" >&2; exit 1; }
for unit in ducter herdr-web-cloudflared-named; do
  systemctl --user is-enabled --quiet "$unit" && systemctl --user is-active --quiet "$unit" || fail "$unit 未启用或未运行"
done
[[ $(loginctl show-user "$(id -un)" -p Linger --value) == yes ]] || fail '未启用 linger'
[[ $(ss -H -lnt 'sport = :7777' | awk '{print $4}') == 127.0.0.1:7777 ]] || fail '检查 7777 监听范围'
[[ $(stat -c %a "$HOME/.ducter") == 700 ]] || fail '检查数据目录权限'
for file in home-key.pem devices.db ducter.db settings.json keys.env env; do
  path="$HOME/.ducter/$file"
  if [[ $file == env || $file == keys.env ]] && [[ ! -e $path ]]; then continue; fi
  [[ -f $path && -O $path && $(stat -c %a "$path") == 600 ]] || fail "检查 $file 是否存在、归当前用户且权限为 600"
done
printf '通过：服务、监听范围、文件权限\n'
timeout 45 ducter doctor --json | jq -e '.ok and .harnessReady' >/dev/null || fail '请执行 ducter doctor 查看详情'
timeout 30 ducter reach list --json | jq -e --arg base "$base" '.ok and (.ways | length == 1) and (.ways[0] | .url == $base and .kind == "domain" and .primary and .answers)' >/dev/null || fail '检查 ducter reach list'
printf '通过：本机 Agent 和唯一配对地址\n'
probe() { curl --noproxy '*' -sS --connect-timeout 5 --max-time 12 "$@"; }
for origin in http://127.0.0.1:7777 "$base"; do
  probe -f "$origin/health" | jq -e '.ok == true' >/dev/null || fail "$origin/health"
done
expect_http() {
  local expected=$1 path=$2 actual
  shift 2
  actual=$(probe -o /dev/null -w '%{http_code}' "$@" "$base$path") || fail "$path 请求失败"
  [[ $actual == "$expected" ]] || fail "$path 返回 $actual，预期 $expected"
}
expect_http 200 /app
expect_http 401 /me
expect_http 401 /ws --http1.1 -H 'Connection: Upgrade' -H 'Upgrade: websocket' \
  -H 'Sec-WebSocket-Version: 13' -H "Sec-WebSocket-Key: $(openssl rand -base64 16)" -H "Origin: $base"
printf '通过：本地和公网健康检查、配对页、匿名 HTTP 和 WebSocket 拒绝访问\n'
