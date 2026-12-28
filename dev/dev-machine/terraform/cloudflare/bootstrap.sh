#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_REF" == refs/heads/machine/gezi-dev ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

terraform plan -no-color -lock-timeout=60s -out="$tmp/plan"

# 只允许新增 proxy.gezi.fyi 入口：ingress 追加一条回源，DNS 新建一条 CNAME。
terraform show -json "$tmp/plan" | jq -e '
  def routes: .config.ingress | map([.hostname, .path, .service]);
  [
    .resource_changes[]
    | select(.mode == "managed" and .change.actions != ["no-op"])
  ] as $changes |
  ($changes | length) == 2 and
  any($changes[]; .address == "cloudflare_zero_trust_tunnel_cloudflared_config.this" and
    (.change | .actions == ["update"] and
      (.before | routes) == [
        ["ducter.gezi.fyi", null, "http://127.0.0.1:7777"],
        ["magpie.gezi.fyi", null, "http://127.0.0.1:8781"],
        ["mem.gezi.fyi", null, "http://127.0.0.1:14242"],
        ["ovis.gezi.fyi", null, "http://127.0.0.1:23001"],
        [null, null, "http_status:404"]
      ] and
      (.after | routes) == [
        ["ducter.gezi.fyi", null, "http://127.0.0.1:7777"],
        ["magpie.gezi.fyi", null, "http://127.0.0.1:8781"],
        ["mem.gezi.fyi", null, "http://127.0.0.1:14242"],
        ["ovis.gezi.fyi", null, "http://127.0.0.1:23001"],
        ["proxy.gezi.fyi", null, "http://127.0.0.1:8980"],
        [null, null, "http_status:404"]
      ])) and
  any($changes[]; .address == "cloudflare_dns_record.service[\"proxy\"]" and
    (.change.actions == ["create"] and
      (.change.after | .name == "proxy.gezi.fyi" and .type == "CNAME" and .proxied == true)))
' >/dev/null || { echo '计划与批准的最小变更（新增 proxy.gezi.fyi 入口）不符，停止部署。' >&2; exit 1; }

terraform apply -no-color -lock-timeout=60s "$tmp/plan"