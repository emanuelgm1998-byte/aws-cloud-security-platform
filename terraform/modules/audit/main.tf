module "archive" {
  source         = "../storage"
  count          = var.manage_config || var.manage_cloudtrail ? 1 : 0
  name           = "${var.name}-audit-${var.account_id}-${var.region}"
  kms_key_arn    = var.kms_key_arn
  retention_days = var.log_retention_days
  tags           = var.tags
}
resource "aws_s3_bucket_policy" "delivery" {
  count  = var.manage_config || var.manage_cloudtrail ? 1 : 0
  bucket = module.archive[0].name
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Sid = "TLSOnly", Effect = "Deny", Principal = "*", Action = "s3:*", Resource = [module.archive[0].arn, "${module.archive[0].arn}/*"], Condition = { Bool = { "aws:SecureTransport" = "false" } } },
    { Sid = "TrailAcl", Effect = "Allow", Principal = { Service = "cloudtrail.amazonaws.com" }, Action = "s3:GetBucketAcl", Resource = module.archive[0].arn, Condition = { StringEquals = { "aws:SourceArn" = "arn:aws:cloudtrail:${var.region}:${var.account_id}:trail/${var.name}-audit" } } },
    { Sid = "TrailWrite", Effect = "Allow", Principal = { Service = "cloudtrail.amazonaws.com" }, Action = "s3:PutObject", Resource = "${module.archive[0].arn}/AWSLogs/*", Condition = { StringEquals = { "aws:SourceArn" = "arn:aws:cloudtrail:${var.region}:${var.account_id}:trail/${var.name}-audit", "s3:x-amz-acl" = "bucket-owner-full-control" } } },
    { Sid = "ConfigAcl", Effect = "Allow", Principal = { Service = "config.amazonaws.com" }, Action = ["s3:GetBucketAcl", "s3:ListBucket"], Resource = module.archive[0].arn, Condition = { StringEquals = { "aws:SourceAccount" = var.account_id } } },
    { Sid = "ConfigWrite", Effect = "Allow", Principal = { Service = "config.amazonaws.com" }, Action = "s3:PutObject", Resource = "${module.archive[0].arn}/AWSLogs/${var.account_id}/Config/*", Condition = { StringEquals = { "aws:SourceAccount" = var.account_id, "s3:x-amz-acl" = "bucket-owner-full-control" } } }
  ] })
}
resource "aws_cloudtrail" "audit" {
  count                         = var.manage_cloudtrail ? 1 : 0
  name                          = "${var.name}-audit"
  s3_bucket_name                = module.archive[0].name
  kms_key_id                    = var.kms_key_arn
  enable_log_file_validation    = true
  is_multi_region_trail         = true
  include_global_service_events = true
  is_organization_trail         = var.organization_trail
  enable_logging                = true
  event_selector {
    read_write_type           = "All"
    include_management_events = true
  }
  depends_on = [aws_s3_bucket_policy.delivery]
  tags       = var.tags
  lifecycle { prevent_destroy = true }
}
resource "aws_iam_role" "config" {
  count              = var.manage_config ? 1 : 0
  name               = "${var.name}-config-${var.region}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "config.amazonaws.com" }, Action = "sts:AssumeRole", Condition = { StringEquals = { "aws:SourceAccount" = var.account_id } } }] })
  tags               = var.tags
}
resource "aws_iam_role_policy_attachment" "config" {
  count      = var.manage_config ? 1 : 0
  role       = aws_iam_role.config[0].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWS_ConfigRole"
}
resource "aws_iam_role_policy" "config_delivery" {
  count = var.manage_config ? 1 : 0
  role  = aws_iam_role.config[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["s3:GetBucketAcl", "s3:ListBucket"], Resource = module.archive[0].arn },
    { Effect = "Allow", Action = "s3:PutObject", Resource = "${module.archive[0].arn}/AWSLogs/${var.account_id}/Config/*" },
    { Effect = "Allow", Action = ["kms:GenerateDataKey", "kms:Decrypt"], Resource = var.kms_key_arn }
  ] })
}
resource "aws_config_configuration_recorder" "this" {
  count    = var.manage_config ? 1 : 0
  name     = "${var.name}-recorder"
  role_arn = aws_iam_role.config[0].arn
  recording_group {
    all_supported                 = true
    include_global_resource_types = var.region == "us-east-1"
  }
  lifecycle { prevent_destroy = true }
}
resource "aws_config_delivery_channel" "this" {
  count          = var.manage_config ? 1 : 0
  name           = "${var.name}-delivery"
  s3_bucket_name = module.archive[0].name
  s3_kms_key_arn = var.kms_key_arn
  depends_on     = [aws_config_configuration_recorder.this, aws_iam_role_policy.config_delivery, aws_s3_bucket_policy.delivery]
}
resource "aws_config_configuration_recorder_status" "this" {
  count      = var.manage_config ? 1 : 0
  name       = aws_config_configuration_recorder.this[0].name
  is_enabled = true
  depends_on = [aws_config_delivery_channel.this]
}
output "audit_bucket_name" { value = try(module.archive[0].name, null) }
