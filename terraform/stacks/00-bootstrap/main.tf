resource "aws_kms_key" "state" {
  enable_key_rotation     = true
  deletion_window_in_days = 30
  description             = "Terraform state encryption"
  tags                    = local.tags
  lifecycle { prevent_destroy = true }
}
module "state" {
  source      = "../../modules/storage"
  name        = "${local.name}-state-${var.account_id}-${var.region}"
  kms_key_arn = aws_kms_key.state.arn
  tags        = local.tags
}
resource "aws_s3_bucket_policy" "state" {
  bucket = module.state.name
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Deny", Principal = "*", Action = "s3:*", Resource = [module.state.arn, "${module.state.arn}/*"], Condition = { Bool = { "aws:SecureTransport" = "false" } } }] })
}
output "backend" {
  value = { bucket = module.state.name, region = var.region, encrypt = true, kms_key_id = aws_kms_key.state.arn, use_lockfile = true }
}
