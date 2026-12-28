#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_REF" == refs/heads/machine/gezi-dev ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

terraform plan -no-color -lock-timeout=60s -out="$tmp/plan"

# 仅允许原地更名，保留单账号策略与 Tunnel 校验。
terraform show -json "$tmp/plan" | jq -e '
  def routes: .config.ingress | map([.hostname, .path, .service]);
  .variables.access_allowed_email.value as $owner |
  [
    .resource_changes[]
    | select(.mode == "managed" and .change.actions != ["no-op"])
  ] as $changes |
  ($changes | length) == 3 and
  any($changes[]; .address == "cloudflare_zero_trust_tunnel_cloudflared_config.this" and
    (.change | .actions == ["update"] and
      (.before | routes) == ([
        ["alma.gezi.fyi", null, "http://127.0.0.1:23001"],
        ["ducter.gezi.fyi", null, "http://127.0.0.1:7777"],
        ["magpie.gezi.fyi", null, "http://127.0.0.1:8781"],
        ["mem.gezi.fyi", null, "http://127.0.0.1:14242"],
        [null, null, "http_status:404"]
      ]) and
      (.after | routes) == ([
        ["ducter.gezi.fyi", null, "http://127.0.0.1:7777"],
        ["magpie.gezi.fyi", null, "http://127.0.0.1:8781"],
        ["mem.gezi.fyi", null, "http://127.0.0.1:14242"],
        ["ovis.gezi.fyi", null, "http://127.0.0.1:23001"],
        [null, null, "http_status:404"]
      ]) and
      any(.after.config.ingress[]; .hostname == "ovis.gezi.fyi" and
        .origin_request.access.required == true and
        .origin_request.access.team_name == "gezi-lab"))) and
  any($changes[]; .address == "cloudflare_dns_record.service[\"ovis\"]" and
    .change.actions == ["update"] and .change.before.name == "alma.gezi.fyi" and
    (.change.after | .name == "ovis.gezi.fyi" and .type == "CNAME" and .proxied == true)) and
  any($changes[]; .address == "cloudflare_zero_trust_access_application.ovis" and
    .change.actions == ["update"] and .change.before.domain == "alma.gezi.fyi" and
    (.change.after | .domain == "ovis.gezi.fyi" and (.policies | length) == 1 and
      .policies[0].decision == "allow" and (.policies[0].include | length) == 1 and
      .policies[0].include[0].email.email == $owner))
' >/dev/null || { echo '计划与批准的迁移范围不符，停止部署。' >&2; exit 1; }

terraform apply -no-color -lock-timeout=60s "$tmp/plan"
