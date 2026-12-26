locals {
  services = {
    mem    = "http://127.0.0.1:14242"
    magpie = "http://127.0.0.1:8781"
  }
}

resource "cloudflare_zero_trust_tunnel_cloudflared" "this" {
  account_id = var.account_id
  name       = var.tunnel_name
  config_src = "cloudflare"
}

resource "cloudflare_zero_trust_tunnel_cloudflared_config" "this" {
  account_id = var.account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.this.id
  config = {
    ingress = concat(
      [{
        hostname = "mem.${var.domain}"
        path     = "(?i)^/+(remote-api/+)?mcp(/|$)"
        service  = "http_status:404"
      }],
      [for name, target in local.services : {
        hostname = "${name}.${var.domain}"
        service  = target
      }],
      [{ service = "http_status:404" }]
    )
  }
}

resource "cloudflare_dns_record" "service" {
  for_each   = local.services
  depends_on = [cloudflare_zero_trust_tunnel_cloudflared_config.this]
  zone_id    = var.zone_id
  name       = "${each.key}.${var.domain}"
  type       = "CNAME"
  ttl        = 1
  content    = "${cloudflare_zero_trust_tunnel_cloudflared.this.id}.cfargotunnel.com"
  proxied    = true
}