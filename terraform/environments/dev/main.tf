module "backup" {
  source = "../../modules/backup"

  compartment_ocid = var.compartment_ocid
  tenancy_ocid     = var.tenancy_ocid
  backup_hour      = var.backup_hour
}
