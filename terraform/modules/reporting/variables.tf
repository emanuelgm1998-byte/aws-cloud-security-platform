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

variable "lambda_zip" {
  type = string
}

variable "allowed_accounts" {
  type = list(string)
}

variable "enable_pitr" {
  type    = bool
  default = false
}
