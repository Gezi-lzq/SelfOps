#!/usr/bin/env bash
set -euo pipefail
port=23001
if [[ ${1:-} == --stage ]]; then
  port=7317
  systemctl --user is-active --quiet ovis-stage
else
  systemctl --user is-active --quiet ovis
fi
for unit in herdr-core herdr-web-cloudflared-named; do
  systemctl --user is-active --quiet "$unit"
done
[[ $(ss -H -lnt "sport = :$port" | awk '{print $4}') == 127.0.0.1:$port ]]
url=http://127.0.0.1:$port
domain=alma.gezi.fyi
key="$HOME/.config/selfops/ovis.env"
[[ $(stat -c %a "$key") == 600 ]]
local_request() {
  curl --noproxy '*' -sS --max-time 15 -H "Host: $domain" -H "Origin: https://$domain" -H 'X-Forwarded-Proto: https' "$@"
}
owner_request() {
  sed 's/^OVIS_TOKEN=/Authorization: Bearer /' "$key" | local_request -f -H @- "$url$1"
}
html=$(local_request -f "$url/")
[[ $html == *'<title>Ovis</title>'* ]]
asset=$(sed -n 's@.*src="\(/assets/index-[a-zA-Z0-9_-]*\.js\)".*@\1@p' <<<"$html")
[[ -n $asset ]]
local_request -f "$url$asset" -o /dev/null
owner_request /api/health | jq -e '.ok and .auth.authenticated and .herdr.runtime == "herdr-core"' >/dev/null
owner_request /api/session | jq -e '.snapshot != null' >/dev/null
for path in /api/session /ws; do
  [[ $(local_request -o /dev/null -w '%{http_code}' "$url$path") == 401 ]]
done
echo 'Ovis 页面、脚本、Herdr Core、回环监听和应用认证正常'
for path in / /api/session /ws; do
  result=$(curl --noproxy '*' -sS --max-time 12 -o /dev/null -w '%{http_code} %{redirect_url}' "https://$domain$path")
  [[ $result == "302 https://gezi-lab.cloudflareaccess.com/cdn-cgi/access/login/$domain"* ]]
done
echo '公网匿名访问均跳转到指定的 Cloudflare Access 登录页'
