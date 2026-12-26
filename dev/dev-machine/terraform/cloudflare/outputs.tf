output "tunnel_id" {
  value = cloudflare_zero_trust_tunnel_cloudflared.this.id
}
output "service_urls" {
  value = { for name in keys(local.services) : name => "https://${name}.${var.domain}/${name == "mem" ? "app/" : ""}" }
}
