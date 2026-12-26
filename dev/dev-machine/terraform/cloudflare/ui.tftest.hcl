mock_provider "cloudflare" {}

run "public_services" {
  command = plan
  variables {
    account_id           = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    zone_id              = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    cloudflare_api_token = "mock"
  }
  assert {
    condition = (
      toset(keys(cloudflare_dns_record.service)) == toset(["ducter", "magpie", "mem"]) &&
      alltrue([for name, r in cloudflare_dns_record.service :
        r.name == "${name}.gezi.fyi" && r.proxied
      ])
    )
    error_message = "三个服务 都必须通过代理并使用独立域名。"
  }
  assert {
    condition = (
      [for r in cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress : [r.hostname, r.service]] == [
        ["ducter.gezi.fyi", "http://127.0.0.1:7777"],
        ["magpie.gezi.fyi", "http://127.0.0.1:8781"],
        ["mem.gezi.fyi", "http://127.0.0.1:14242"],
        [tostring(null), "http_status:404"]
      ] &&
      alltrue([for r in cloudflare_zero_trust_tunnel_cloudflared_config.this.config.ingress : r.path == null])
    )
    error_message = "Ducter、Mem 与 Magpie 必须按域名回源，包含 Mem MCP，其他域名返回 404。"
  }
}
