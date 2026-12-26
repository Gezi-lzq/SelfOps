variable "cloudflare_api_token" {
  type      = string
  sensitive = true
}
variable "account_id" {
  type      = string
  sensitive = true
}
variable "zone_id" {
  type      = string
  sensitive = true
}
variable "domain" {
  type    = string
  default = "gezi.fyi"
}
variable "tunnel_name" {
  type    = string
  default = "gezi-dev"
}