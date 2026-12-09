module "platform" {
  source            = "../../modules/foundation"
  name              = local.name
  account_id        = var.account_id
  region            = var.region
  tags              = local.tags
  oidc_provider_arn = var.oidc_provider_arn
  oidc_subjects     = var.oidc_subjects
  role_policy_json  = var.role_policy_json
  enable_budget     = var.enable_budget
  budget_usd        = var.budget_usd
  budget_emails     = var.budget_emails
}
output "kms_key_arn" { value = module.platform.kms_key_arn }
output "delivery_roles" { value = module.platform.delivery_roles }
