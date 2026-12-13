# oci-backup-restore-drill

**Backup policy plus a restore drill plan** for OCI block volumes: a daily incremental and a weekly full schedule in Terraform, a private bucket for drill artifacts, and a dependency-free Python planner that checks whether a written restore plan can actually meet its RPO and RTO.

The backup schedule is the easy half. The drill is the half people skip, and it is the one that decides whether an incident is an outage or an inconvenience.

Code and local tests only. Nothing here is deployed.

## Deployment status

**Not deployed. No backup policy, bucket or backup in this repository exists in any tenancy.**

- The Terraform is formatted, initialized with `-backend=false`, validated, and exercised with `terraform test` against a **mocked provider** (`mock_provider "oci"`). Mocked applies prove wiring and assertions, not that a live tenancy accepts the policy.
- A backup policy attaches to volumes, which means real data. Nothing here has been attached to anything.
- Backups and Object Storage are billable beyond the free tier. A 30 day retention of a large volume is a real cost, and this repo has not priced it.
- The Python planner runs offline on hand-written JSON. `drill/sample_drill.json` is a **simulated** drill document, not a record of a real restore.
- CI runs the same offline checks. Green CI means the code formats, validates and passes its tests. It does not mean a restore has ever been tried.

## What it builds

```
terraform/
  modules/backup/         volume backup policy (daily incremental, weekly full) + private bucket
  environments/dev/       wires the module, tfvars example, terraform test
drill/
  rpo.py                  RPO/RTO and drill plan checker
  sample_drill.json       simulated sample document
tests/
  test_rpo.py
  test_hcl_hygiene.py
```

### The schedule

| Schedule | Type | Period | Retention | Why |
| --- | --- | --- | --- | --- |
| daily | INCREMENTAL | ONE_DAY | 7 days (604800s) | A day of change is the RPO in the sample |
| weekly | FULL | ONE_WEEK, Sunday | 30 days (2592000s) | A full to restore from without replaying a week of incrementals |

Drill artifacts go to a bucket with `NoPublicAccess`. A restore test that leaves copies of production data in a public bucket is worse than no drill.

### The planner

```bash
python3 drill/rpo.py < drill/sample_drill.json
```

It answers three questions:

1. **Does the schedule meet the RPO?** If backups run every 2880 minutes against a 1440 minute RPO, worst-case loss is twice the objective.
2. **Does the plan fit the RTO?** It sums the step minutes and fails if the total exceeds the RTO, because a plan that cannot finish is not a plan.
3. **Would anyone know it worked?** It requires a step whose name looks like verification (verify, check, validate, count, compare, smoke). A restore nobody checked is not a restore.

It also flags retention shorter than a full backup cycle (a full deleted before the next one exists), non-numeric sizes, missing step names, and a full-backup interval shorter than the incremental interval.

Note the relationship it does **not** flag: an RTO shorter than the RPO is normal and correct. You recover faster than you are allowed to lose data.

## Tests

```bash
python3 -m unittest discover -s tests -v          # 30 tests
terraform fmt -check -recursive terraform
terraform -chdir=terraform/environments/dev init -backend=false
terraform -chdir=terraform/environments/dev validate
terraform -chdir=terraform/environments/dev test    # 2 runs, 6 assertions
```

- `test_rpo.py` (19 tests): validation of objectives, backup and steps, the RTO arithmetic, the plan-exceeds-RTO case, and the CLI entry point.
- `test_hcl_hygiene.py` (11 tests): no real OCIDs or key material, no `terraform.tfvars`, module files present, policy and bucket both created, exactly two schedules with both types, the bucket is private, the environment wires the module, the workflow exists, the module's default retention keeps at least a week, and the sample drill passes the planner.
- `tests/architecture.tftest.hcl`: 2 runs, 6 assertions on the mocked provider.

## Running a real drill (not done here)

1. Attach the policy to a volume you can afford to back up, in a non-production compartment first.
2. Write the plan as steps with minutes. If you cannot estimate a step, that is the finding.
3. Run it. Time it. Fix the estimate, not the document.
4. Restore into an isolated network and compare row counts or checksums against the source.
5. Re-run the drill after any change to the backup policy, the volume layout, or the restore tooling.

## License

MIT.
