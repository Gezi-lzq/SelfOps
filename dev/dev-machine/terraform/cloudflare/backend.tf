terraform {
  backend "s3" {
    bucket                      = "selfops-tfstate"
    key                         = "dev/gezi-dev/cloudflare.tfstate"
    region                      = "auto"
    use_path_style              = true
    use_lockfile                = true
    skip_metadata_api_check     = true
    skip_credentials_validation = true
    skip_region_validation      = true
    skip_requesting_account_id  = true
    skip_s3_checksum            = true
  }
}
