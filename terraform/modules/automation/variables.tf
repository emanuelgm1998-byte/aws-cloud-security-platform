variable "name" {
  type = string
}

variable "account_id" {
  type = string
}

variable "region" {
  type = string
}

variable "tags" {
  type    = map(string)
  default = {}
}

variable "kms_key_arn" {
  type = string
}

variable "table_name" {
  type = string
}

variable "table_arn" {
  type = string
}

variable "lambda_zip" {
  type = string
}

variable "allowed_accounts" {
  type = list(string)
}

variable "alert_topic_arn" {
  type    = string
  default = null
}

variable "source_services" {
  type    = set(string)
  default = ["aws.securityhub"]
}
