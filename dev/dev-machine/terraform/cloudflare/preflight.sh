#!/usr/bin/env bash
set -euo pipefail
: "${GITHUB_ENV:?Run in GitHub Actions}"
: "${CLOUDFLARE_API_TOKEN:?缺少 CLOUDFLARE_API_TOKEN}"
: "${AWS_ACCESS_KEY_ID:?缺少 R2_ACCESS_KEY_ID}"
: "${AWS_SECRET_ACCESS_KEY:?缺少 R2_SECRET_ACCESS_KEY}"

# 不将 token 放入命令行，不打印 API 正文。
cloudflare_get() {
  printf 'Authorization: Bearer %s\n' "$CLOUDFLARE_API_TOKEN" |
    curl --silent --show-error --fail --max-time 20 --header @- "https://api.cloudflare.com/client/v4/$1" |
    jq -e 'select(.success == true) | .result'
}

zone=$(cloudflare_get 'zones?name=gezi.fyi&status=active' |
  jq -e 'select(length == 1 and .[0].name == "gezi.fyi") | .[0]')
account=$(jq -er '.account.id' <<<"$zone")
zone_id=$(jq -er '.id' <<<"$zone")
[[ $account =~ ^[0-9a-f]{32}$ && $zone_id =~ ^[0-9a-f]{32}$ ]] || exit 1
echo "::add-mask::$account"
echo "::add-mask::$zone_id"
echo '已确认 gezi.fyi 为活动区域。'

for resource in "zones/$zone_id/dns_records?per_page=5" \
  "accounts/$account/cfd_tunnel?is_deleted=false" \
  "accounts/$account/access/apps" \
  "accounts/$account/access/identity_providers"; do
  echo "检查 ${resource##*/}"
  cloudflare_get "$resource" | jq -e 'type == "array"' >/dev/null
done
cloudflare_get "accounts/$account/access/organizations" |
  jq -e '.auth_domain == "gezi-lab.cloudflareaccess.com"' >/dev/null || {
    echo '无法确认 gezi-lab Access 团队。' >&2
    exit 1
  }

endpoint="https://$account.r2.cloudflarestorage.com"
aws --endpoint-url "$endpoint" --region auto s3api list-objects-v2 \
  --bucket selfops-tfstate --prefix dev/gezi-dev/cloudflare.tfstate \
  --max-keys 1 --no-paginate --no-cli-pager >/dev/null
echo 'R2 状态前缀可列举，未读写对象内容。'
{
  echo "TF_VAR_account_id=$account"
  echo "TF_VAR_zone_id=$zone_id"
  echo "AWS_ENDPOINT_URL_S3=$endpoint"
} >> "$GITHUB_ENV"
