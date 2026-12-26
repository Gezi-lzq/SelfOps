#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_REF" == refs/heads/machine/gezi-dev ]]
tmp=$(mktemp -d)
trap 'rm -f "$tmp/plan" "$tmp/pub"; rmdir "$tmp"' EXIT
printf '%s' "$RECIPIENT" | base64 -d > "$tmp/pub"
# Accept only a fresh RSA public key for this one-time handoff. The matching
# private key stays with the operator and is never sent to GitHub.
openssl pkey -pubin -in "$tmp/pub" -text_pub -noout > "$tmp/pub.info"
rg -q '^Public-Key: \(2048 bit\|3072 bit\|4096 bit\)$' "$tmp/pub.info" || {
  echo 'RECIPIENT must be an RSA public key of 2048, 3072, or 4096 bits.' >&2
  exit 1
}
encrypt() {
  openssl pkeyutl -encrypt -pubin -inkey "$tmp/pub" -pkeyopt rsa_padding_mode:oaep -pkeyopt rsa_oaep_md:sha256
}
printf test | encrypt >/dev/null

# 保存并应用同一份计划。允许中断后继续创建，拒绝更新、替换和删除。
terraform plan -no-color -lock-timeout=60s -out="$tmp/plan"
terraform show -json "$tmp/plan" | jq -e '
  [.resource_changes[] | select(.mode == "managed")] as $r |
  ($r | map(.address) | sort) == ([
    "cloudflare_dns_record.service[\"magpie\"]",
    "cloudflare_dns_record.service[\"mem\"]",
    "cloudflare_zero_trust_access_application.service[\"magpie\"]",
    "cloudflare_zero_trust_access_application.service[\"mem\"]",
    "cloudflare_zero_trust_access_identity_provider.google",
    "cloudflare_zero_trust_tunnel_cloudflared.this",
    "cloudflare_zero_trust_tunnel_cloudflared_config.this"
  ] | sort) and all($r[]; .change.actions == ["create"] or .change.actions == ["no-op"])
' >/dev/null || { echo '计划超出首期范围，停止部署。' >&2; exit 1; }
terraform apply -no-color -lock-timeout=60s "$tmp/plan"

id=$(terraform output -raw tunnel_id)
[[ $id =~ ^[a-f0-9-]{36}$ ]]
printf 'Authorization: Bearer %s\n' "$TF_VAR_cloudflare_api_token" |
  curl --fail --silent --show-error --max-time 30 --header @- \
    "https://api.cloudflare.com/client/v4/accounts/$TF_VAR_account_id/cfd_tunnel/$id/token" |
  jq -jer 'select(.success == true) | .result | strings | select(length > 0)' |
  encrypt > "$RUNNER_TEMP/connector.enc"
