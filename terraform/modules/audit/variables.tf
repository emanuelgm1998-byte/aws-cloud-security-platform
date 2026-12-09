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

variable "manage_config" {
  type    = bool
  default = false
}

variable "manage_cloudtrail" {
  type    = bool
  default = false
}

variable "organization_trail" {
  type    = bool
  default = false
}

variable "log_retention_days" {
  type    = number
  default = 365
}
