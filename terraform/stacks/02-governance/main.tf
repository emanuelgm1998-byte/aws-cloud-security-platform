module "platform" {
  source             = "../../modules/audit"
  name               = local.name
  account_id         = var.account_id
  region             = var.region
  tags               = local.tags
  kms_key_arn        = var.kms_key_arn
  manage_config      = var.manage_config
  manage_cloudtrail  = var.manage_cloudtrail
  organization_trail = var.organization_trail
}
output "audit_bucket_name" { value = module.platform.audit_bucket_name }
