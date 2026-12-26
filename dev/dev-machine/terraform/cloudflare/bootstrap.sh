#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_REF" == refs/heads/machine/gezi-dev ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

terraform plan -no-color -lock-timeout=60s -out="$tmp/plan"

# 只允许移除 Mem MCP 的 404 规则，保留其余路由及兜底。
terraform show -json "$tmp/plan" | jq -e '
  def routes: .config.ingress | map([.hostname, .path, .service]);
  [
    ["magpie.gezi.fyi", null, "http://127.0.0.1:8781"],
    ["mem.gezi.fyi", null, "http://127.0.0.1:14242"],
    [null, null, "http_status:404"]
  ] as $target |
  [.resource_changes[] | select(.mode == "managed" and .change.actions != ["no-op"])] |
  length == 1 and
  .[0].address == "cloudflare_zero_trust_tunnel_cloudflared_config.this" and
  (.[0].change |
    .actions == ["update"] and
    (.before | routes) == ([["mem.gezi.fyi", "(?i)^/+(remote-api/+)?mcp(/|$)", "http_status:404"]] + $target) and
    (.after | routes) == $target)
' >/dev/null || { echo '计划与批准的迁移范围不符，停止部署。' >&2; exit 1; }

terraform apply -no-color -lock-timeout=60s "$tmp/plan"