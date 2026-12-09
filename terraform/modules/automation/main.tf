resource "aws_cloudwatch_event_bus" "security" {
  name = "${var.name}-findings"
  tags = var.tags
}
resource "aws_cloudwatch_event_bus_policy" "accounts" {
  event_bus_name = aws_cloudwatch_event_bus.security.name
  policy         = jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ApprovedAccounts", Effect = "Allow", Principal = { AWS = [for account in var.allowed_accounts : "arn:aws:iam::${account}:root"] }, Action = "events:PutEvents", Resource = aws_cloudwatch_event_bus.security.arn }] })
}
resource "aws_iam_role" "forward" {
  name               = "${var.name}-forward-${var.region}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "events.amazonaws.com" }, Action = "sts:AssumeRole", Condition = { StringEquals = { "aws:SourceAccount" = var.account_id } } }] })
}
resource "aws_iam_role_policy" "forward" {
  role   = aws_iam_role.forward.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "events:PutEvents", Resource = aws_cloudwatch_event_bus.security.arn }] })
}
resource "aws_cloudwatch_event_rule" "source" {
  name          = "${var.name}-source"
  event_pattern = jsonencode({ source = var.source_services })
}
resource "aws_cloudwatch_event_target" "forward" {
  rule     = aws_cloudwatch_event_rule.source.name
  arn      = aws_cloudwatch_event_bus.security.arn
  role_arn = aws_iam_role.forward.arn
  retry_policy {
    maximum_event_age_in_seconds = 86400
    maximum_retry_attempts       = 185
  }
  dead_letter_config { arn = aws_sqs_queue.delivery_dead.arn }
  depends_on = [aws_sqs_queue_policy.delivery_dead]
}
resource "aws_sqs_queue" "dead" {
  name                      = "${var.name}-processing-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
  tags                      = var.tags
}
resource "aws_sqs_queue" "delivery_dead" {
  name                      = "${var.name}-delivery-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
  tags                      = var.tags
}
resource "aws_sqs_queue" "processing" {
  name                       = "${var.name}-processing"
  visibility_timeout_seconds = 180
  message_retention_seconds  = 345600
  receive_wait_time_seconds  = 20
  sqs_managed_sse_enabled    = true
  redrive_policy             = jsonencode({ deadLetterTargetArn = aws_sqs_queue.dead.arn, maxReceiveCount = 5 })
  tags                       = var.tags
}
resource "aws_sqs_queue_redrive_allow_policy" "dead" {
  queue_url            = aws_sqs_queue.dead.id
  redrive_allow_policy = jsonencode({ redrivePermission = "byQueue", sourceQueueArns = [aws_sqs_queue.processing.arn] })
}
resource "aws_cloudwatch_event_rule" "process" {
  name           = "${var.name}-process"
  event_bus_name = aws_cloudwatch_event_bus.security.name
  event_pattern  = jsonencode({ source = var.source_services })
}
resource "aws_cloudwatch_event_target" "queue" {
  rule           = aws_cloudwatch_event_rule.process.name
  event_bus_name = aws_cloudwatch_event_bus.security.name
  arn            = aws_sqs_queue.processing.arn
  retry_policy {
    maximum_event_age_in_seconds = 86400
    maximum_retry_attempts       = 185
  }
  dead_letter_config { arn = aws_sqs_queue.delivery_dead.arn }
  depends_on = [aws_sqs_queue_policy.processing, aws_sqs_queue_policy.delivery_dead]
}
resource "aws_sqs_queue_policy" "processing" {
  queue_url = aws_sqs_queue.processing.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Principal = { Service = "events.amazonaws.com" }, Action = "sqs:SendMessage", Resource = aws_sqs_queue.processing.arn, Condition = { ArnEquals = { "aws:SourceArn" = aws_cloudwatch_event_rule.process.arn } } },
    { Effect = "Deny", Principal = "*", Action = "sqs:*", Resource = aws_sqs_queue.processing.arn, Condition = { Bool = { "aws:SecureTransport" = "false" } } }
  ] })
}
resource "aws_sqs_queue_policy" "delivery_dead" {
  queue_url = aws_sqs_queue.delivery_dead.id
  policy    = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "events.amazonaws.com" }, Action = "sqs:SendMessage", Resource = aws_sqs_queue.delivery_dead.arn, Condition = { ArnEquals = { "aws:SourceArn" = [aws_cloudwatch_event_rule.process.arn, aws_cloudwatch_event_rule.source.arn] } } }] })
}
resource "aws_iam_role" "processor" {
  name               = "${var.name}-processor-${var.region}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }] })
  tags               = var.tags
}
resource "aws_iam_role_policy" "processor" {
  role = aws_iam_role.processor.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"], Resource = aws_sqs_queue.processing.arn },
    { Effect = "Allow", Action = ["dynamodb:GetItem", "dynamodb:PutItem"], Resource = var.table_arn },
    { Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = var.kms_key_arn },
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.processor.arn}:*" }
  ] })
}
resource "aws_cloudwatch_log_group" "processor" {
  name              = "/aws/lambda/${var.name}-processor"
  retention_in_days = 90
  kms_key_id        = var.kms_key_arn
  tags              = var.tags
}
resource "aws_lambda_function" "processor" {
  function_name                  = "${var.name}-processor"
  role                           = aws_iam_role.processor.arn
  handler                        = "security_platform.lambda_handlers.processor"
  runtime                        = "python3.12"
  filename                       = var.lambda_zip
  source_code_hash               = filebase64sha256(var.lambda_zip)
  publish                        = true
  timeout                        = 30
  memory_size                    = 512
  reserved_concurrent_executions = 5
  environment {
    variables = { FINDINGS_TABLE = var.table_name, ALLOWED_ACCOUNTS = join(",", var.allowed_accounts), ALLOWED_REGIONS = var.region }
  }
  depends_on = [aws_iam_role_policy.processor]
  tags       = var.tags
}
resource "aws_lambda_alias" "processor" {
  name             = "live"
  function_name    = aws_lambda_function.processor.function_name
  function_version = aws_lambda_function.processor.version
}
resource "aws_lambda_event_source_mapping" "processing" {
  event_source_arn        = aws_sqs_queue.processing.arn
  function_name           = aws_lambda_alias.processor.arn
  batch_size              = 10
  function_response_types = ["ReportBatchItemFailures"]
  scaling_config { maximum_concurrency = 2 }
}
resource "aws_cloudwatch_metric_alarm" "queue" {
  for_each            = { processing = aws_sqs_queue.processing.name, dead = aws_sqs_queue.dead.name, delivery = aws_sqs_queue.delivery_dead.name }
  alarm_name          = "${var.name}-${each.key}-backlog"
  namespace           = "AWS/SQS"
  metric_name         = each.key == "processing" ? "ApproximateAgeOfOldestMessage" : "ApproximateNumberOfMessagesVisible"
  dimensions          = { QueueName = each.value }
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  threshold           = each.key == "processing" ? 300 : 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = var.alert_topic_arn == null ? [] : [var.alert_topic_arn]
}
resource "aws_cloudwatch_metric_alarm" "errors" {
  alarm_name          = "${var.name}-processor-errors"
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = aws_lambda_function.processor.function_name }
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = var.alert_topic_arn == null ? [] : [var.alert_topic_arn]
}
output "event_bus_arn" { value = aws_cloudwatch_event_bus.security.arn }
output "processor_alias_arn" { value = aws_lambda_alias.processor.arn }
