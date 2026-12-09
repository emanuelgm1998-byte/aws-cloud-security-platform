resource "aws_securityhub_account" "this" {
  count                     = var.manage_securityhub ? 1 : 0
  enable_default_standards  = false
  auto_enable_controls      = false
  control_finding_generator = "SECURITY_CONTROL"
  lifecycle { prevent_destroy = true }
}
resource "aws_securityhub_standards_subscription" "selected" {
  for_each      = var.manage_securityhub ? var.standards_arns : toset([])
  standards_arn = each.value
  depends_on    = [aws_securityhub_account.this]
}
resource "aws_securityhub_finding_aggregator" "this" {
  count             = var.manage_securityhub && length(var.linked_regions) > 0 ? 1 : 0
  linking_mode      = "SPECIFIED_REGIONS"
  specified_regions = var.linked_regions
  depends_on        = [aws_securityhub_account.this]
}
resource "aws_guardduty_detector" "this" {
  count                        = var.manage_guardduty ? 1 : 0
  enable                       = true
  finding_publishing_frequency = "FIFTEEN_MINUTES"
  tags                         = var.tags
  lifecycle { prevent_destroy = true }
}
resource "aws_guardduty_detector_feature" "selected" {
  for_each    = var.manage_guardduty ? toset(["S3_DATA_EVENTS", "EKS_AUDIT_LOGS", "EBS_MALWARE_PROTECTION", "RDS_LOGIN_EVENTS", "LAMBDA_NETWORK_LOGS", "RUNTIME_MONITORING"]) : toset([])
  detector_id = aws_guardduty_detector.this[0].id
  name        = each.value
  status      = contains(var.guardduty_features, each.value) ? "ENABLED" : "DISABLED"
}
resource "aws_inspector2_enabler" "this" {
  count          = var.manage_inspector ? 1 : 0
  account_ids    = [var.account_id]
  resource_types = var.inspector_types
  lifecycle { prevent_destroy = true }
}
resource "aws_accessanalyzer_analyzer" "this" {
  count         = var.manage_access_analyzer ? 1 : 0
  analyzer_name = "${var.name}-access"
  type          = var.analyzer_type
  tags          = var.tags
  lifecycle { prevent_destroy = true }
}
resource "aws_macie2_account" "this" {
  count                        = var.manage_macie ? 1 : 0
  status                       = "ENABLED"
  finding_publishing_frequency = "FIFTEEN_MINUTES"
  lifecycle { prevent_destroy = true }
}
output "managed_services" {
  value = { securityhub = var.manage_securityhub, guardduty = var.manage_guardduty, inspector = var.manage_inspector, access_analyzer = var.manage_access_analyzer, macie = var.manage_macie }
}
