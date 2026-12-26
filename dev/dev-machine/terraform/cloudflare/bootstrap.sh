#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_REF" == refs/heads/machine/gezi-dev ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

terraform plan -no-color -lock-timeout=60s -out="$tmp/plan"

# 只新增 Ducter 的代理记录与回源路由。
terraform show -json "$tmp/plan" | jq -e '
  def routes: .config.ingress | map([.hostname, .path, .service]);
  [
    ["magpie.gezi.fyi", null, "http://127.0.0.1:8781"],
    ["mem.gezi.fyi", null, "http://127.0.0.1:14242"],
    [null, null, "http_status:404"]
  ] as $existing |
  [.resource_changes[] | select(.mode == "managed" and .change.actions != ["no-op"])] |
  length == 2 and
  any(.[]; .address == "cloudflare_zero_trust_tunnel_cloudflared_config.this" and
    (.change | .actions == ["update"] and
      (.before | routes) == $existing and
      (.after | routes) == ([["ducter.gezi.fyi", null, "http://127.0.0.1:7777"]] + $existing))) and
  any(.[]; .address == "cloudflare_dns_record.service[\"ducter\"]" and
    .change.actions == ["create"] and
    (.change.after | .name == "ducter.gezi.fyi" and .type == "CNAME" and .proxied == true))
' >/dev/null || { echo '计划与批准的迁移范围不符，停止部署。' >&2; exit 1; }

terraform apply -no-color -lock-timeout=60s "$tmp/plan"