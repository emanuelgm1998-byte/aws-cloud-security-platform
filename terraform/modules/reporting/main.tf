resource "aws_dynamodb_table" "findings" {
  name                        = "${var.name}-findings"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "pk"
  range_key                   = "sk"
  deletion_protection_enabled = true
  attribute {
    name = "pk"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }
  server_side_encryption {
    enabled     = true
    kms_key_arn = var.kms_key_arn
  }
  point_in_time_recovery { enabled = var.enable_pitr }
  tags = var.tags
  lifecycle { prevent_destroy = true }
}
module "reports" {
  source      = "../storage"
  name        = "${var.name}-reports-${var.account_id}-${var.region}"
  kms_key_arn = var.kms_key_arn
  tags        = var.tags
}
resource "aws_s3_bucket_policy" "reports" {
  bucket = module.reports.name
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Deny", Principal = "*", Action = "s3:*", Resource = [module.reports.arn, "${module.reports.arn}/*"], Condition = { Bool = { "aws:SecureTransport" = "false" } } }] })
}
resource "aws_sns_topic" "alerts" {
  name              = "${var.name}-alerts"
  kms_master_key_id = var.kms_key_arn
  tags              = var.tags
}
resource "aws_sns_topic_policy" "alerts" {
  arn = aws_sns_topic.alerts.arn
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Principal = { AWS = "arn:aws:iam::${var.account_id}:root" }, Action = "SNS:*", Resource = aws_sns_topic.alerts.arn },
    { Effect = "Allow", Principal = { Service = "cloudwatch.amazonaws.com" }, Action = "sns:Publish", Resource = aws_sns_topic.alerts.arn, Condition = { StringEquals = { "aws:SourceAccount" = var.account_id } } }
  ] })
}
resource "aws_s3_bucket" "frontend" {
  bucket        = "${var.name}-frontend-${var.account_id}-${var.region}"
  force_destroy = false
  tags          = var.tags
}
resource "aws_s3_bucket_public_access_block" "frontend" {
  bucket                  = aws_s3_bucket.frontend.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_server_side_encryption_configuration" "frontend" {
  bucket = aws_s3_bucket.frontend.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}
resource "aws_s3_bucket_versioning" "frontend" {
  bucket = aws_s3_bucket.frontend.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_cloudfront_origin_access_control" "frontend" {
  name                              = "${var.name}-${var.region}"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}
resource "aws_cloudfront_response_headers_policy" "security" {
  name = "${var.name}-${var.region}-headers"
  security_headers_config {
    content_type_options { override = true }
    frame_options {
      frame_option = "DENY"
      override     = true
    }
    referrer_policy {
      referrer_policy = "no-referrer"
      override        = true
    }
    strict_transport_security {
      access_control_max_age_sec = 31536000
      include_subdomains         = true
      override                   = true
    }
    content_security_policy {
      content_security_policy = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self' https://*.execute-api.${var.region}.amazonaws.com https://cognito-idp.${var.region}.amazonaws.com https://*.auth.${var.region}.amazoncognito.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
      override                = true
    }
  }
}
resource "aws_cloudfront_distribution" "frontend" {
  enabled             = true
  is_ipv6_enabled     = true
  default_root_object = "index.html"
  price_class         = "PriceClass_100"
  origin {
    domain_name              = aws_s3_bucket.frontend.bucket_regional_domain_name
    origin_id                = "frontend"
    origin_access_control_id = aws_cloudfront_origin_access_control.frontend.id
  }
  default_cache_behavior {
    target_origin_id           = "frontend"
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD", "OPTIONS"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    min_ttl                    = 0
    default_ttl                = 0
    max_ttl                    = 86400
    response_headers_policy_id = aws_cloudfront_response_headers_policy.security.id
    forwarded_values {
      query_string = false
      cookies { forward = "none" }
    }
  }
  restrictions {
    geo_restriction { restriction_type = "none" }
  }
  viewer_certificate { cloudfront_default_certificate = true }
  tags = var.tags
}
resource "aws_s3_bucket_policy" "frontend" {
  bucket = aws_s3_bucket.frontend.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Principal = { Service = "cloudfront.amazonaws.com" }, Action = "s3:GetObject", Resource = "${aws_s3_bucket.frontend.arn}/*", Condition = { StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.frontend.arn } } },
    { Effect = "Deny", Principal = "*", Action = "s3:*", Resource = [aws_s3_bucket.frontend.arn, "${aws_s3_bucket.frontend.arn}/*"], Condition = { Bool = { "aws:SecureTransport" = "false" } } }
  ] })
}
resource "aws_cognito_user_pool" "dashboard" {
  name                = "${var.name}-dashboard"
  deletion_protection = "ACTIVE"
  mfa_configuration   = "ON"
  software_token_mfa_configuration { enabled = true }
  admin_create_user_config { allow_admin_create_user_only = true }
  auto_verified_attributes = ["email"]
  password_policy {
    minimum_length                   = 14
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = true
    temporary_password_validity_days = 3
  }
  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }
  tags = var.tags
  lifecycle { prevent_destroy = true }
}
resource "aws_cognito_user_pool_domain" "dashboard" {
  domain       = "${var.name}-${var.account_id}-${var.region}"
  user_pool_id = aws_cognito_user_pool.dashboard.id
}
resource "aws_cognito_resource_server" "dashboard" {
  identifier   = "cspm"
  name         = "Security dashboard"
  user_pool_id = aws_cognito_user_pool.dashboard.id
  scope {
    scope_name        = "read"
    scope_description = "Read authorized security findings"
  }
}
resource "aws_cognito_user_pool_client" "dashboard" {
  name                                 = "${var.name}-browser"
  user_pool_id                         = aws_cognito_user_pool.dashboard.id
  generate_secret                      = false
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "email", "cspm/read"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = ["https://${aws_cloudfront_distribution.frontend.domain_name}/"]
  logout_urls                          = ["https://${aws_cloudfront_distribution.frontend.domain_name}/"]
  prevent_user_existence_errors        = "ENABLED"
  enable_token_revocation              = true
  access_token_validity                = 15
  id_token_validity                    = 15
  refresh_token_validity               = 1
  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "days"
  }
  depends_on = [aws_cognito_resource_server.dashboard]
}
resource "aws_cognito_user_group" "readers" {
  for_each     = toset(["security-readers", "security-reviewers", "security-admins"])
  name         = each.value
  user_pool_id = aws_cognito_user_pool.dashboard.id
}
resource "aws_iam_role" "reader" {
  name               = "${var.name}-reader-${var.region}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }] })
  tags               = var.tags
}
resource "aws_cloudwatch_log_group" "reader" {
  name              = "/aws/lambda/${var.name}-reader"
  retention_in_days = 90
  kms_key_id        = var.kms_key_arn
  tags              = var.tags
}
resource "aws_iam_role_policy" "reader" {
  role = aws_iam_role.reader.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["dynamodb:GetItem", "dynamodb:Query"], Resource = aws_dynamodb_table.findings.arn },
    { Effect = "Allow", Action = "kms:Decrypt", Resource = var.kms_key_arn },
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.reader.arn}:*" }
  ] })
}
resource "aws_lambda_function" "reader" {
  function_name                  = "${var.name}-reader"
  role                           = aws_iam_role.reader.arn
  runtime                        = "python3.12"
  handler                        = "security_platform.lambda_handlers.api"
  filename                       = var.lambda_zip
  source_code_hash               = filebase64sha256(var.lambda_zip)
  publish                        = true
  timeout                        = 15
  memory_size                    = 256
  reserved_concurrent_executions = 5
  environment {
    variables = { FINDINGS_TABLE = aws_dynamodb_table.findings.name, ALLOWED_ACCOUNTS = join(",", var.allowed_accounts), ALLOWED_REGIONS = var.region, EXPECTED_ISSUER = "https://cognito-idp.${var.region}.amazonaws.com/${aws_cognito_user_pool.dashboard.id}", CLIENT_ID = aws_cognito_user_pool_client.dashboard.id }
  }
  depends_on = [aws_iam_role_policy.reader]
  tags       = var.tags
}
resource "aws_lambda_alias" "reader" {
  name             = "live"
  function_name    = aws_lambda_function.reader.function_name
  function_version = aws_lambda_function.reader.version
}
resource "aws_apigatewayv2_api" "read" {
  name          = "${var.name}-read"
  protocol_type = "HTTP"
  cors_configuration {
    allow_origins = ["https://${aws_cloudfront_distribution.frontend.domain_name}"]
    allow_methods = ["GET", "OPTIONS"]
    allow_headers = ["Authorization", "Content-Type"]
    max_age       = 300
  }
  tags = var.tags
}
resource "aws_apigatewayv2_authorizer" "reader" {
  api_id           = aws_apigatewayv2_api.read.id
  authorizer_type  = "JWT"
  name             = "cognito-access"
  identity_sources = ["$request.header.Authorization"]
  jwt_configuration {
    audience = [aws_cognito_user_pool_client.dashboard.id]
    issuer   = "https://cognito-idp.${var.region}.amazonaws.com/${aws_cognito_user_pool.dashboard.id}"
  }
}
resource "aws_apigatewayv2_integration" "reader" {
  api_id                 = aws_apigatewayv2_api.read.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_alias.reader.invoke_arn
  payload_format_version = "2.0"
}
resource "aws_apigatewayv2_route" "reader" {
  for_each             = toset(["GET /api/findings", "GET /api/config"])
  api_id               = aws_apigatewayv2_api.read.id
  route_key            = each.value
  target               = "integrations/${aws_apigatewayv2_integration.reader.id}"
  authorization_type   = "JWT"
  authorizer_id        = aws_apigatewayv2_authorizer.reader.id
  authorization_scopes = ["cspm/read"]
}
resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${var.name}-api-access"
  retention_in_days = 90
  kms_key_id        = var.kms_key_arn
}
resource "aws_apigatewayv2_stage" "live" {
  api_id      = aws_apigatewayv2_api.read.id
  name        = "$default"
  auto_deploy = true
  default_route_settings {
    throttling_burst_limit = 20
    throttling_rate_limit  = 10
  }
  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.api.arn
    format          = jsonencode({ requestId = "$context.requestId", status = "$context.status", routeKey = "$context.routeKey", responseLatency = "$context.responseLatency" })
  }
}
resource "aws_lambda_permission" "api" {
  statement_id  = "ApiGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.reader.function_name
  qualifier     = aws_lambda_alias.reader.name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.read.execution_arn}/*/*"
}
output "table_name" { value = aws_dynamodb_table.findings.name }
output "table_arn" { value = aws_dynamodb_table.findings.arn }
output "alert_topic_arn" { value = aws_sns_topic.alerts.arn }
output "frontend_bucket" { value = aws_s3_bucket.frontend.id }
output "runtime" {
  value = { mode = "cloud", apiBase = aws_apigatewayv2_api.read.api_endpoint, authority = "https://cognito-idp.${var.region}.amazonaws.com/${aws_cognito_user_pool.dashboard.id}", clientId = aws_cognito_user_pool_client.dashboard.id, redirectUri = "https://${aws_cloudfront_distribution.frontend.domain_name}/", domain = "https://${aws_cognito_user_pool_domain.dashboard.domain}.auth.${var.region}.amazoncognito.com" }
}
