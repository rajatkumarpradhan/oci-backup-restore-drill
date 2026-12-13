variable "compartment_ocid" {
  type = string
}

variable "tenancy_ocid" {
  type = string
}

variable "incremental_retention_seconds" {
  type    = number
  default = 604800
}

variable "full_retention_seconds" {
  type    = number
  default = 2592000
}

variable "backup_hour" {
  type    = number
  default = 2
}
