output "policy_id" {
  value = oci_core_volume_backup_policy.dr.id
}

output "bucket_name" {
  value = oci_objectstorage_bucket.drill_artifacts.name
}

output "test_surface" {
  value = {
    schedule_count    = length(oci_core_volume_backup_policy.dr.schedules)
    backup_types      = sort([for s in oci_core_volume_backup_policy.dr.schedules : s.backup_type])
    periods           = sort([for s in oci_core_volume_backup_policy.dr.schedules : s.period])
    min_retention     = min([for s in oci_core_volume_backup_policy.dr.schedules : s.retention_seconds]...)
    bucket_is_private = oci_objectstorage_bucket.drill_artifacts.access_type == "NoPublicAccess"
  }
}
