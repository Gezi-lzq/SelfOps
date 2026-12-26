mock_provider "cloudflare" {}

run "ui_only" {
  command = plan
  variables {
    account_id           = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    zone_id              = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    cloudflare_api_token = "mock"
  }
  assert {
    condition = (
      toset(keys(cloudflare_dns_record.service)) == toset(["magpie", "mem"]) &&
      alltrue([for name, r in cloudflare_dns_record.service :
        r.name == "${name}.gezi.fyi" && r.proxied
      ])
    )
    error_message = "两个 UI 都必须通过代理并使用独立域名。"
  }
  assert {
    condition = (
      [for r in cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress : [r.hostname, r.service]] == [
        ["mem.gezi.fyi", "http_status:404"],
        ["magpie.gezi.fyi", "http://127.0.0.1:8781"],
        ["mem.gezi.fyi", "http://127.0.0.1:14242"],
        [tostring(null), "http_status:404"]
      ] &&
      alltrue([for path in ["/mcp", "/mcp/", "/remote-api/mcp/", "/remote-api/mcp/test"] :
        can(regex(cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress[0].path, path))
      ]) &&
      !can(regex(cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress[0].path, "/app/"))
    )
    error_message = "先拒绝 Mem MCP，再回源，其他域名返回 404。"
  }
}