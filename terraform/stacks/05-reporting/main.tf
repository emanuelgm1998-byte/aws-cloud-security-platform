module "platform" {
  source           = "../../modules/reporting"
  name             = local.name
  account_id       = var.account_id
  region           = var.region
  tags             = local.tags
  kms_key_arn      = var.kms_key_arn
  lambda_zip       = var.lambda_zip
  allowed_accounts = var.allowed_accounts
  enable_pitr      = var.enable_pitr
}
output "table_name" { value = module.platform.table_name }
output "table_arn" { value = module.platform.table_arn }
output "alert_topic_arn" { value = module.platform.alert_topic_arn }
output "frontend_bucket" { value = module.platform.frontend_bucket }
output "runtime" { value = module.platform.runtime }
