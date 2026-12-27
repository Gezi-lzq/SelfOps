#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_REF" == refs/heads/machine/gezi-dev ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

terraform plan -no-color -lock-timeout=60s -out="$tmp/plan"

# 限定为 Herdr 域名、Google 身份提供方、单用户 Access 和对应回源。
terraform show -json "$tmp/plan" | jq -e '
  def routes: .config.ingress | map([.hostname, .path, .service]);
  [
    ["ducter.gezi.fyi", null, "http://127.0.0.1:7777"],
    ["magpie.gezi.fyi", null, "http://127.0.0.1:8781"],
    ["mem.gezi.fyi", null, "http://127.0.0.1:14242"],
    [null, null, "http_status:404"]
  ] as $existing |
  .variables.access_allowed_email.value as $owner |
  [.resource_changes[] | select(.mode == "managed" and .change.actions != ["no-op"])] |
  length == 4 and
  any(.[]; .address == "cloudflare_zero_trust_tunnel_cloudflared_config.this" and
    (.change | .actions == ["update"] and
      (.before | routes) == $existing and
      (.after | routes) == ($existing[:1] + [["herdr.gezi.fyi", null, "http://127.0.0.1:23001"]] + $existing[1:]) and
      .after.config.ingress[1].origin_request.access.required == true and
      .after.config.ingress[1].origin_request.access.team_name == "gezi-lab")) and
  any(.[]; .address == "cloudflare_dns_record.service[\"herdr\"]" and
    .change.actions == ["create"] and
    (.change.after | .name == "herdr.gezi.fyi" and .type == "CNAME" and .proxied == true)) and
  any(.[]; .address == "cloudflare_zero_trust_access_identity_provider.google" and
    .change.actions == ["create"] and .change.after.type == "google") and
  any(.[]; .address == "cloudflare_zero_trust_access_application.herdr" and
    .change.actions == ["create"] and
    (.change.after | .domain == "herdr.gezi.fyi" and (.policies | length) == 1 and
      .policies[0].decision == "allow" and (.policies[0].include | length) == 1 and
      .policies[0].include[0].email.email == $owner))
' >/dev/null || { echo '计划与批准的迁移范围不符，停止部署。' >&2; exit 1; }

terraform apply -no-color -lock-timeout=60s "$tmp/plan"
