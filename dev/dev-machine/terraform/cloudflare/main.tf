locals {
  services = {
    ducter = "http://127.0.0.1:7777"
    ovis   = "http://127.0.0.1:23001"
    mem    = "http://127.0.0.1:14242"
    magpie = "http://127.0.0.1:8781"
    proxy  = "http://127.0.0.1:8980"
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
      [for name, target in local.services : {
        hostname = "${name}.${var.domain}"
        service  = target
        origin_request = name == "ovis" ? {
          access = {
            required  = true
            team_name = "gezi-lab"
            aud_tag   = [cloudflare_zero_trust_access_application.ovis.aud]
          }
        } : null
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

resource "cloudflare_zero_trust_access_identity_provider" "google" {
  account_id = var.account_id
  name       = "Google"
  type       = "google"
  config = {
    client_id     = var.google_client_id
    client_secret = var.google_client_secret
  }
}

resource "cloudflare_zero_trust_access_application" "ovis" {
  account_id                = var.account_id
  name                      = "ovis.${var.domain}"
  domain                    = "ovis.${var.domain}"
  type                      = "self_hosted"
  session_duration          = "12h"
  auto_redirect_to_identity = true
  allowed_idps              = [cloudflare_zero_trust_access_identity_provider.google.id]
  policies = [{
    name     = "Allow owner"
    decision = "allow"
    include  = [{ email = { email = var.access_allowed_email } }]
  }]
}

moved {
  from = cloudflare_zero_trust_access_application.alma
  to   = cloudflare_zero_trust_access_application.ovis
}

moved {
  from = cloudflare_dns_record.service["alma"]
  to   = cloudflare_dns_record.service["ovis"]
}
