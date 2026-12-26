#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_REF" == refs/heads/machine/gezi-dev ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

terraform plan -no-color -lock-timeout=60s -out="$tmp/plan"

# 本次迁移（移除 Cloudflare Access）批准的动作：删除两个 Access 应用、删除 Google
# IdP、原地更新 Tunnel 配置（去掉 origin_request.access）。DNS 记录与 Tunnel 本体
# 若出现在计划中只允许 no-op。任何其他 managed 变更都视为超出范围，中止应用。
terraform show -json "$tmp/plan" | jq -e '
  def ok:
    ((.address == "cloudflare_zero_trust_access_application.service[\"magpie\"]") and (.change.actions == ["delete"])) or
    ((.address == "cloudflare_zero_trust_access_application.service[\"mem\"]")    and (.change.actions == ["delete"])) or
    ((.address == "cloudflare_zero_trust_access_identity_provider.google")        and (.change.actions == ["delete"])) or
    ((.address == "cloudflare_zero_trust_tunnel_cloudflared_config.this")         and (.change.actions == ["update"])) or
    ((.address == "cloudflare_dns_record.service[\"magpie\"]")                    and (.change.actions == ["no-op"])) or
    ((.address == "cloudflare_dns_record.service[\"mem\"]")                       and (.change.actions == ["no-op"])) or
    ((.address == "cloudflare_zero_trust_tunnel_cloudflared.this")                and (.change.actions == ["no-op"]));
  [.resource_changes[] | select(.mode == "managed")] as $r |
    ($r | all(ok)) and
    (($r | map(select(.change.actions == ["delete"])) | length) == 3) and
    (($r | map(select(.change.actions == ["update"])) | length) == 1)
' >/dev/null || { echo '计划与批准的迁移范围不符，停止部署。' >&2; exit 1; }

terraform apply -no-color -lock-timeout=60s "$tmp/plan"