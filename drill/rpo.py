"""Restore drill planner and RPO/RTO checker (dependency-free).

Takes a backup policy and a written restore plan and answers the questions that
matter before an incident: does the backup schedule actually meet the RPO, does
the sum of the plan's steps fit inside the RTO, and is there a verification
step that proves the restored data is usable.

Offline arithmetic only; it does not call OCI.

Input shape:

  {"objectives": {"rpo_minutes": 1440, "rto_minutes": 240},
   "backup": {"frequency_minutes": 1440, "retention_days": 30, "full_backup_days": 7},
   "steps": [{"name": "restore volume", "minutes": 90},
             {"name": "verify row counts", "minutes": 20}]}

NOTE: the bundled sample is simulated, hand-written data, not an OCI export.
"""

import json
import sys

VERIFY_HINTS = ("verify", "check", "validate", "count", "compare", "smoke")


def validate_objectives(objectives):
    """Return problems with the objectives block."""
    if not isinstance(objectives, dict):
        return ["objectives must be a JSON object"]
    problems = []
    for key in ("rpo_minutes", "rto_minutes"):
        value = objectives.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            problems.append("%s must be a positive whole number" % key)
    return problems


def validate_backup(backup, objectives):
    """Return problems with the backup block against the RPO."""
    if not isinstance(backup, dict):
        return ["backup must be a JSON object"]
    problems = []
    frequency = backup.get("frequency_minutes")
    retention = backup.get("retention_days")
    full_days = backup.get("full_backup_days")
    if isinstance(frequency, bool) or not isinstance(frequency, int) or frequency <= 0:
        problems.append("frequency_minutes must be a positive whole number")
    if isinstance(retention, bool) or not isinstance(retention, int) or retention <= 0:
        problems.append("retention_days must be a positive whole number")
    if isinstance(full_days, bool) or not isinstance(full_days, int) or full_days <= 0:
        problems.append("full_backup_days must be a positive whole number")
    rpo = objectives.get("rpo_minutes") if isinstance(objectives, dict) else None
    if isinstance(frequency, int) and isinstance(rpo, int) and frequency > rpo:
        problems.append(
            "backups run every %d minutes but the RPO is %d minutes: worst-case data loss exceeds the objective"
            % (frequency, rpo)
        )
    if isinstance(full_days, int) and isinstance(frequency, int):
        if full_days * 1440 < frequency:
            problems.append("full_backup_days is shorter than the incremental interval")
    if isinstance(retention, int) and isinstance(full_days, int) and retention < full_days:
        problems.append(
            "retention_days (%d) is shorter than full_backup_days (%d): a full backup is deleted before the next one exists"
            % (retention, full_days)
        )
    return problems


def validate_steps(steps):
    """Return problems with the restore plan steps."""
    if not isinstance(steps, list) or not steps:
        return ["steps must be a non-empty JSON array"]
    problems = []
    has_verify = False
    for step in steps:
        if not isinstance(step, dict):
            problems.append("every step must be a JSON object")
            continue
        name = step.get("name")
        if not isinstance(name, str) or not name.strip():
            problems.append("a step is missing a name")
            continue
        minutes = step.get("minutes")
        if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes <= 0:
            problems.append("step %r needs a positive whole number of minutes" % name)
        if any(hint in name.lower() for hint in VERIFY_HINTS):
            has_verify = True
    if not has_verify:
        problems.append("no verification step: a restore nobody checked is not a restore")
    return problems


def planned_rto(steps):
    """Total minutes the written plan would take."""
    total = 0
    for step in steps if isinstance(steps, list) else []:
        if isinstance(step, dict):
            minutes = step.get("minutes")
            if isinstance(minutes, int) and not isinstance(minutes, bool) and minutes > 0:
                total += minutes
    return total


def audit_document(doc):
    """Audit a parsed drill document and return a list of findings."""
    objectives = doc.get("objectives", {})
    findings = []
    findings.extend(validate_objectives(objectives))
    findings.extend(validate_backup(doc.get("backup", {}), objectives))
    findings.extend(validate_steps(doc.get("steps", [])))
    rto = objectives.get("rto_minutes") if isinstance(objectives, dict) else None
    total = planned_rto(doc.get("steps", []))
    if isinstance(rto, int) and not isinstance(rto, bool) and total > rto:
        findings.append(
            "the plan sums to %d minutes but the RTO is %d minutes: it cannot finish inside the objective"
            % (total, rto)
        )
    return findings


def handle(raw):
    """Entry point: raw JSON document -> result dict."""
    try:
        doc = json.loads(raw)
    except (TypeError, ValueError):
        return {"ok": False, "error": "invalid JSON"}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "document must be a JSON object"}
    findings = audit_document(doc)
    return {
        "ok": True,
        "verdict": "pass" if not findings else "fail",
        "findings": findings,
        "planned_rto_minutes": planned_rto(doc.get("steps", [])),
    }


if __name__ == "__main__":
    print(json.dumps(handle(sys.stdin.read()), indent=2, sort_keys=True))
