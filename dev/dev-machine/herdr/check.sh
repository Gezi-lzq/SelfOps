#!/usr/bin/env bash
set -euo pipefail
for unit in herdr-core alma-server herdr-web-cloudflared-named; do
  systemctl --user is-active --quiet "$unit"
done
[[ $(ss -H -lnt 'sport = :23001' | awk '{print $4}') == 127.0.0.1:23001 ]]
local_url=http://127.0.0.1:23001
domain=herdr.gezi.fyi
curl -fsS --max-time 10 -H "Host: $domain" -H "Origin: https://$domain" "$local_url/api/herdr/info" |
  jq -e '.online and .herdr.core.id != null' >/dev/null
[[ $(curl -sS --max-time 10 -H 'Origin: https://example.org' -o /dev/null -w '%{http_code}' "$local_url/api/herdr/info") == 403 ]]
for path in / /api/herdr/info /ws; do
  result=$(curl --noproxy '*' -sS --max-time 12 -o /dev/null -w '%{http_code} %{redirect_url}' "https://$domain$path")
  [[ $result == "302 https://gezi-lab.cloudflareaccess.com/cdn-cgi/access/login/$domain"* ]]
done
echo 'Herdr Core、Alma 回环监听、来源检查与公网 Access 跳转正常'
