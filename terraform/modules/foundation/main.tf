resource "aws_kms_key" "platform" {
  description             = "Cloud security platform data and audit encryption"
  enable_key_rotation     = true
  deletion_window_in_days = 30
  tags                    = var.tags
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Sid = "AccountAdministration", Effect = "Allow", Principal = { AWS = "arn:aws:iam::${var.account_id}:root" }, Action = "kms:*", Resource = "*" },
      { Sid = "TrailEncryption", Effect = "Allow", Principal = { Service = "cloudtrail.amazonaws.com" }, Action = ["kms:GenerateDataKey*", "kms:DescribeKey"], Resource = "*", Condition = { StringEquals = { "aws:SourceArn" = "arn:aws:cloudtrail:${var.region}:${var.account_id}:trail/${var.name}-audit" } } },
      { Sid = "AlarmEncryption", Effect = "Allow", Principal = { Service = "cloudwatch.amazonaws.com" }, Action = ["kms:GenerateDataKey*", "kms:Decrypt"], Resource = "*", Condition = { StringEquals = { "aws:SourceAccount" = var.account_id }, ArnLike = { "aws:SourceArn" = "arn:aws:cloudwatch:${var.region}:${var.account_id}:alarm:${var.name}-*" } } },
      { Sid = "LogEncryption", Effect = "Allow", Principal = { Service = "logs.${var.region}.amazonaws.com" }, Action = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"], Resource = "*", Condition = { ArnLike = { "kms:EncryptionContext:aws:logs:arn" = ["arn:aws:logs:${var.region}:${var.account_id}:log-group:/aws/lambda/${var.name}-*", "arn:aws:logs:${var.region}:${var.account_id}:log-group:/aws/apigateway/${var.name}-*"] } } }
    ]
  })
  lifecycle { prevent_destroy = true }
}
resource "aws_kms_alias" "platform" {
  name          = "alias/${var.name}"
  target_key_id = aws_kms_key.platform.key_id
}
resource "aws_iam_role" "delivery" {
  for_each           = var.oidc_subjects
  name               = "${var.name}-${each.key}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Federated = var.oidc_provider_arn }, Action = "sts:AssumeRoleWithWebIdentity", Condition = { StringEquals = { "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com", "token.actions.githubusercontent.com:sub" = each.value } } }] })
  tags               = var.tags
  lifecycle {
    precondition {
      condition     = var.oidc_provider_arn != null && contains(keys(var.role_policy_json), each.key) && !strcontains(each.value, "*")
      error_message = "An existing provider, exact subject and buyer-reviewed policy are required for every delivery role."
    }
  }
}
resource "aws_iam_role_policy" "delivery" {
  for_each = var.oidc_subjects
  role     = aws_iam_role.delivery[each.key].id
  policy   = var.role_policy_json[each.key]
}
resource "aws_budgets_budget" "platform" {
  count        = var.enable_budget ? 1 : 0
  name         = "${var.name}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(var.budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = var.budget_emails
  }
}
output "kms_key_arn" { value = aws_kms_key.platform.arn }
output "delivery_roles" { value = { for k, v in aws_iam_role.delivery : k => v.arn } }
