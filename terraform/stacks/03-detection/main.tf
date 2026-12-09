module "platform" {
  source                 = "../../modules/detection"
  name                   = local.name
  account_id             = var.account_id
  region                 = var.region
  tags                   = local.tags
  manage_securityhub     = var.manage_securityhub
  manage_guardduty       = var.manage_guardduty
  manage_inspector       = var.manage_inspector
  manage_access_analyzer = var.manage_access_analyzer
  manage_macie           = var.manage_macie
  standards_arns         = var.standards_arns
  inspector_types        = var.inspector_types
  guardduty_features     = var.guardduty_features
  analyzer_type          = var.analyzer_type
  linked_regions         = var.linked_regions
}
output "managed_services" { value = module.platform.managed_services }
