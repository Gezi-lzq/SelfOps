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
variable "access_allowed_email" {
  type      = string
  sensitive = true
  validation {
    condition     = can(regex("^[^@ ]+@[^@ ]+$", var.access_allowed_email))
    error_message = "必须指定单个账号。"
  }
}
variable "google_client_id" {
  type      = string
  sensitive = true
  nullable  = false
  validation {
    condition     = length(trimspace(var.google_client_id)) > 0
    error_message = "Google OAuth 参数不能为空。"
  }
}
variable "google_client_secret" {
  type      = string
  sensitive = true
  nullable  = false
  validation {
    condition     = length(trimspace(var.google_client_secret)) > 0
    error_message = "Google OAuth 参数不能为空。"
  }
}
