import json
import unittest

from drill import rpo

GOOD = {
    "objectives": {"rpo_minutes": 1440, "rto_minutes": 240},
    "backup": {"frequency_minutes": 1440, "retention_days": 30, "full_backup_days": 7},
    "steps": [
        {"name": "restore volume", "minutes": 90},
        {"name": "verify row counts", "minutes": 20},
    ],
}


def good():
    return json.loads(json.dumps(GOOD))


class TestHandle(unittest.TestCase):
    def test_invalid_json(self):
        self.assertEqual(rpo.handle("{")["error"], "invalid JSON")

    def test_non_object(self):
        self.assertEqual(rpo.handle("null")["error"], "document must be a JSON object")

    def test_good_passes(self):
        out = rpo.handle(json.dumps(GOOD))
        self.assertTrue(out["ok"])
        self.assertEqual(out["verdict"], "pass")
        self.assertEqual(out["planned_rto_minutes"], 110)


class TestObjectives(unittest.TestCase):
    def test_rto_shorter_than_rpo_is_normal(self):
        # A 4 hour RTO against a 24 hour RPO is the common shape: you recover
        # faster than you are allowed to lose data.
        doc = good()
        doc["objectives"] = {"rpo_minutes": 1440, "rto_minutes": 240}
        self.assertEqual(rpo.audit_document(doc), [])

    def test_negative_rto(self):
        doc = good()
        doc["objectives"]["rto_minutes"] = -5
        self.assertTrue(any("rto_minutes" in f for f in rpo.audit_document(doc)))

    def test_objectives_not_object(self):
        doc = good()
        doc["objectives"] = []
        self.assertIn("objectives must be a JSON object", rpo.audit_document(doc))


class TestBackup(unittest.TestCase):
    def test_frequency_exceeds_rpo(self):
        doc = good()
        doc["backup"]["frequency_minutes"] = 2880
        self.assertTrue(any("worst-case data loss" in f for f in rpo.audit_document(doc)))

    def test_frequency_equals_rpo_is_fine(self):
        doc = good()
        doc["backup"]["frequency_minutes"] = 1440
        self.assertEqual(rpo.audit_document(doc), [])

    def test_full_backup_shorter_than_incremental(self):
        doc = good()
        doc["backup"]["full_backup_days"] = 0
        self.assertTrue(any("full_backup_days" in f for f in rpo.audit_document(doc)))

    def test_retention_shorter_than_full_cycle(self):
        doc = good()
        doc["backup"]["retention_days"] = 3
        self.assertTrue(any("deleted before the next one exists" in f for f in rpo.audit_document(doc)))

    def test_retention_not_positive(self):
        doc = good()
        doc["backup"]["retention_days"] = 0
        self.assertTrue(any("retention_days" in f for f in rpo.audit_document(doc)))


class TestSteps(unittest.TestCase):
    def test_no_steps(self):
        doc = good()
        doc["steps"] = []
        self.assertIn("steps must be a non-empty JSON array", rpo.audit_document(doc))

    def test_no_verification_step(self):
        doc = good()
        doc["steps"] = [{"name": "restore volume", "minutes": 90}]
        self.assertTrue(any("no verification step" in f for f in rpo.audit_document(doc)))

    def test_step_without_minutes(self):
        doc = good()
        doc["steps"][0] = {"name": "restore volume"}
        self.assertTrue(any("positive whole number of minutes" in f for f in rpo.audit_document(doc)))

    def test_step_without_name(self):
        doc = good()
        doc["steps"][0] = {"minutes": 10}
        self.assertTrue(any("missing a name" in f for f in rpo.audit_document(doc)))

    def test_plan_exceeds_rto(self):
        doc = good()
        doc["steps"] = [{"name": "restore", "minutes": 200}, {"name": "verify", "minutes": 100}]
        self.assertTrue(any("cannot finish inside the objective" in f for f in rpo.audit_document(doc)))

    def test_plan_just_inside_rto(self):
        doc = good()
        doc["steps"] = [{"name": "restore", "minutes": 200}, {"name": "verify", "minutes": 40}]
        self.assertEqual(rpo.audit_document(doc), [])


class TestArithmetic(unittest.TestCase):
    def test_planned_rto_ignores_bad_steps(self):
        self.assertEqual(rpo.planned_rto([{"minutes": 10}, {"minutes": "x"}, "nope", {"minutes": 5}]), 15)

    def test_planned_rto_empty(self):
        self.assertEqual(rpo.planned_rto([]), 0)


if __name__ == "__main__":
    unittest.main()
