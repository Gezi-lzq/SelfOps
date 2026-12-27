mock_provider "cloudflare" {}

run "public_services" {
  command = plan
  variables {
    account_id           = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    zone_id              = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    cloudflare_api_token = "mock"
    google_client_id     = "mock"
    google_client_secret = "mock"
    access_allowed_email = "owner@example.org"
  }
  assert {
    condition = (
      toset(keys(cloudflare_dns_record.service)) == toset(["ducter", "herdr", "magpie", "mem"]) &&
      alltrue([for name, r in cloudflare_dns_record.service :
        r.name == "${name}.gezi.fyi" && r.proxied
      ])
    )
    error_message = "四个服务都必须通过代理并使用独立域名。"
  }
  assert {
    condition = (
      [for r in cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress : [r.hostname, r.service]] == [
        ["ducter.gezi.fyi", "http://127.0.0.1:7777"],
        ["herdr.gezi.fyi", "http://127.0.0.1:23001"],
        ["magpie.gezi.fyi", "http://127.0.0.1:8781"],
        ["mem.gezi.fyi", "http://127.0.0.1:14242"],
        [tostring(null), "http_status:404"]
      ] &&
      alltrue([for r in cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress : r.path == null])
    )
    error_message = "Herdr、Ducter、Mem 与 Magpie 必须按域名回源，包含 Mem MCP，其他域名返回 404。"
  }
  assert {
    condition = (
      cloudflare_zero_trust_access_application.herdr.domain == "herdr.gezi.fyi" &&
      length(cloudflare_zero_trust_access_application.herdr.policies) == 1 &&
      cloudflare_zero_trust_access_application.herdr.policies[0].decision == "allow" &&
      one(cloudflare_zero_trust_access_application.herdr.policies[0].include).email.email == var.access_allowed_email &&
      alltrue([for r in cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress :
        r.hostname == "herdr.gezi.fyi" ? r.origin_request.access.required && r.origin_request.access.team_name == "gezi-lab" : try(r.origin_request.access, null) == null
      ])
    )
    error_message = "只有 Herdr 使用 Access，限指定账号。"
  }
}
