import copy
from datetime import date
from pathlib import Path
import tempfile
import unittest

from migration_review import STAGES, assess, load

ROOT = Path(__file__).parent / "examples"


class MigrationChecks(unittest.TestCase):
    def setUp(self):
        self.inv = load(ROOT / "inventory.json")
        self.ev = load(ROOT / "evidence.json")

    def run_check(self, stage="plan", days=30, artifacts=ROOT / "artifacts"):
        return assess(self.inv, self.ev, artifacts, stage, date(2026,12,8), days)

    def test_example_and_phase_boundary(self):
        result=self.run_check()
        self.assertEqual([r["ready"] for r in result], [True, False])
        self.assertFalse(self.run_check("rollout")[0]["ready"])

    def test_wrong_scope_and_duplicate(self):
        record=copy.copy(self.ev[0])
        self.ev.append(record)
        with self.assertRaises(ValueError): self.run_check()
        self.ev.pop()
        self.ev[0]["environment"]="production"
        with self.assertRaises(ValueError): self.run_check()

    def test_changed_and_missing_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)
            (dest/self.ev[0]["sha256"]).write_text("altered")
            states=set(self.run_check(artifacts=dest)[0]["checks"].values())
            self.assertEqual(states, {"missing_artifact","digest_mismatch"})

    def test_stale_future_and_failure(self):
        self.assertFalse(self.run_check(days=6)[0]["ready"])
        self.ev[0]["outcome"]="fail"
        self.assertIn("fail",self.run_check()[0]["checks"].values())
        self.ev[0]["date"]="2027-01-01"
        with self.assertRaises(ValueError): self.run_check()

    def test_complete_retirement_and_missing_recovery(self):
        self.inv = self.inv[:1]
        template = self.ev[0]
        self.ev = [dict(template, check=kind) for kind in STAGES["retire"]]
        self.assertTrue(self.run_check("retire")[0]["ready"])
        self.ev = [row for row in self.ev if row["check"] != "recovery_test"]
        self.assertFalse(self.run_check("retire")[0]["ready"])
