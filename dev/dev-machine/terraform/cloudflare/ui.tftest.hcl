mock_provider "cloudflare" {}

run "ui_only" {
  command = plan
  variables {
    account_id           = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    zone_id              = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    cloudflare_api_token = "mock"
    google_client_id     = "mock"
    google_client_secret = "mock"
  }
  assert {
    condition = (
      toset(keys(cloudflare_dns_record.service)) == toset(["magpie", "mem"]) &&
      toset(keys(cloudflare_zero_trust_access_application.service)) == toset(["magpie", "mem"]) &&
      alltrue([for name, app in cloudflare_zero_trust_access_application.service :
        app.domain == "${name}.gezi.fyi" && cloudflare_dns_record.service[name].name == app.domain &&
        cloudflare_dns_record.service[name].proxied && length(app.policies) == 1 &&
        app.policies[0].decision == "allow" && one(app.policies[0].include).email.email == var.access_allowed_email
      ])
    )
    error_message = "两个 UI 都必须经过代理且仅允许指定邮箱。"
  }
  assert {
    condition = (
      [for r in cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress : [r.hostname, r.service]] == [
        ["mem.gezi.fyi", "http_status:404"],
        ["magpie.gezi.fyi", "http://127.0.0.1:3430"],
        ["mem.gezi.fyi", "http://127.0.0.1:14242"],
        [tostring(null), "http_status:404"]
      ] &&
      alltrue([for path in ["/mcp", "/mcp/", "/remote-api/mcp/", "/remote-api/mcp/test"] :
        can(regex(cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress[0].path, path))
      ]) &&
      !can(regex(cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress[0].path, "/app/")) &&
      alltrue([for r in cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress :
        r.origin_request.access.required && r.origin_request.access.team_name == "gezi-lab"
        if r.service != "http_status:404"
      ])
    )
    error_message = "先拒绝 Mem MCP，再验证 Access 并回源，其他域名返回 404。"
  }
}
