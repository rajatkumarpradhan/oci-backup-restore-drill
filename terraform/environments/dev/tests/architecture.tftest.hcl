mock_provider "oci" {}

variables {
  tenancy_ocid     = "ocid1.tenancy.oc1..tftestplaceholder"
  compartment_ocid = "ocid1.compartment.oc1..tftestplaceholder"
}

run "policy_covers_daily_and_weekly" {
  command = apply

  assert {
    condition     = output.backup_surface.schedule_count == 2
    error_message = "Expected one daily incremental and one weekly full schedule."
  }

  assert {
    condition     = join(",", output.backup_surface.backup_types) == "FULL,INCREMENTAL"
    error_message = "Both a full and an incremental schedule are needed."
  }

  assert {
    condition     = contains(output.backup_surface.periods, "ONE_DAY")
    error_message = "The incremental schedule must run daily."
  }

  assert {
    condition     = output.backup_surface.min_retention >= 604800
    error_message = "The shortest retention must keep a week of backups."
  }

  assert {
    condition     = output.backup_surface.bucket_is_private
    error_message = "Drill artifacts must never be public."
  }
}

run "hour_is_configurable" {
  command = apply

  variables {
    backup_hour = 5
  }

  assert {
    condition     = output.backup_surface.schedule_count == 2
    error_message = "Changing the hour must not change the schedule count."
  }
}
