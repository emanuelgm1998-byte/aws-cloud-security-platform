variable "name" {
  type    = string
  default = "cloud-security"
}

variable "account_id" {
  type = string
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "development"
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
  type    = string
  default = "../../../build/lambda.zip"
}

variable "allowed_accounts" {
  type = list(string)
}

variable "alert_topic_arn" {
  type    = string
  default = null
}
