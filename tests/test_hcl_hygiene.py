import os
import re
import unittest

from drill import rpo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = os.path.join(ROOT, "terraform", "modules", "backup")
ENV = os.path.join(ROOT, "terraform", "environments", "dev")

OCID_RE = re.compile(r"ocid1\.[a-z0-9]+\.oc1\.[a-z0-9-]+\.[a-z0-9]{20,}", re.I)
KEY_RE = re.compile(r"BEGIN (RSA |EC )?PRIVATE KEY-----\n[A-Za-z0-9+/=]{40,}")


def tf_files():
    for base in (MODULE, ENV):
        for dirpath, _dirs, files in os.walk(base):
            for name in files:
                if name.endswith(".tf"):
                    yield os.path.join(dirpath, name)


class TestNoSecrets(unittest.TestCase):
    def test_no_real_ocids(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertEqual(OCID_RE.findall(fh.read()), [], path)

    def test_no_key_material(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertIsNone(KEY_RE.search(fh.read()), path)

    def test_tfvars_not_committed(self):
        self.assertFalse(os.path.exists(os.path.join(ENV, "terraform.tfvars")))


class TestStructure(unittest.TestCase):
    def test_module_files(self):
        for name in ("versions.tf", "variables.tf", "main.tf", "outputs.tf"):
            self.assertTrue(os.path.exists(os.path.join(MODULE, name)), name)

    def test_policy_and_bucket(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertIn("oci_core_volume_backup_policy", body)
        self.assertIn("oci_objectstorage_bucket", body)

    def test_two_schedules(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertEqual(body.count("schedules {"), 2)
        self.assertIn('"FULL"', body)
        self.assertIn('"INCREMENTAL"', body)

    def test_bucket_is_private(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertIn("NoPublicAccess", body)
        self.assertNotIn('access_type    = "ObjectRead"', body)

    def test_environment_wires_module(self):
        with open(os.path.join(ENV, "main.tf")) as fh:
            self.assertIn('source = "../../modules/backup"', fh.read())

    def test_workflow_exists(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, ".github", "workflows", "ci.yml")))


class TestModuleScheduleMeetsTheSampleRpo(unittest.TestCase):
    """The module's own retention defaults are checked against the sample drill."""

    def test_default_retention_keeps_a_week(self):
        with open(os.path.join(MODULE, "variables.tf")) as fh:
            body = fh.read()
        incremental = re.search(r'incremental_retention_seconds[\s\S]*?default\s*=\s*(\d+)', body)
        self.assertIsNotNone(incremental)
        self.assertGreaterEqual(int(incremental.group(1)), 7 * 86400)

    def test_sample_document_passes(self):
        import json
        with open(os.path.join(ROOT, "drill", "sample_drill.json")) as fh:
            doc = json.load(fh)
        self.assertEqual(rpo.audit_document(doc), [])
