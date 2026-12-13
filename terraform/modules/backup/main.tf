data "oci_objectstorage_namespace" "this" {
  compartment_id = var.tenancy_ocid
}

resource "oci_core_volume_backup_policy" "dr" {
  compartment_id = var.compartment_ocid
  display_name   = "dr-backup-policy"

  schedules {
    backup_type       = "INCREMENTAL"
    period            = "ONE_DAY"
    hour_of_day       = var.backup_hour
    retention_seconds = var.incremental_retention_seconds
  }

  schedules {
    backup_type       = "FULL"
    period            = "ONE_WEEK"
    day_of_week       = "SUNDAY"
    hour_of_day       = var.backup_hour
    retention_seconds = var.full_retention_seconds
  }

  freeform_tags = {
    project = "oci-backup-restore-drill"
  }
}

resource "oci_objectstorage_bucket" "drill_artifacts" {
  compartment_id = var.compartment_ocid
  namespace      = data.oci_objectstorage_namespace.this.namespace
  name           = "drill-artifacts"
  access_type    = "NoPublicAccess"
  storage_tier   = "Standard"

  freeform_tags = {
    project = "oci-backup-restore-drill"
  }
}
