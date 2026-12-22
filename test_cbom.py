"""Offline coverage tests using the synthetic CycloneDX example."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from migration_review import cbom_coverage, load


ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"


class CBOMTests(unittest.TestCase):
    def setUp(self):
        self.inventory = load(EXAMPLES / "cbom-inventory.json")
        self.document = json.loads((EXAMPLES / "cbom.json").read_text(encoding="utf-8"))
        self.edge, self.worker = self.document["components"]

    def review(self):
        return cbom_coverage(self.inventory, self.document)

    def test_nested_asset_and_metadata(self):
        self.document["specVersion"] = "1.7"
        self.document["metadata"] = {"component": self.document["components"].pop()}
        result = self.review()
        self.assertEqual(result["algorithm_count"], 2)
        self.assertEqual(result["unmapped"], [{"bom-ref": "worker-kex", "name": "X25519"}])
        self.assertEqual(result["stale_mappings"], [])

    def test_nonalgorithm_and_unknown_fields_ignored(self):
        self.worker["components"][0]["cryptoProperties"]["assetType"] = "protocol"
        self.edge["description"] = "private-marker"
        result = self.review()
        self.assertTrue(result["complete"])
        self.assertNotIn("private-marker", json.dumps(result))

    def test_invalid_cbom(self):
        for patch in [{"specVersion": "1.5"}, {"bomFormat": "unknown"}, {"components": []},
                      {"components": {}}, {"metadata": None}, {"components": [None]},
                      {"components": [self.edge, dict(self.worker, **{"bom-ref": "edge-kex"})]}]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                cbom_coverage(self.inventory, dict(self.document, **patch))
        for key in ("bom-ref", "name", "cryptoProperties"):
            with self.subTest(missing=key), self.assertRaises(ValueError):
                doc = copy.deepcopy(self.document)
                del doc["components"][0][key]
                cbom_coverage(self.inventory, doc)

    def test_invalid_mapping(self):
        for value in (None, {}, [None], [{"name": "X25519"}]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.inventory[0]["cbom_algorithms"] = value
                self.review()

    def test_cli_exit_status(self):
        cmd = [sys.executable, str(ROOT / "migration_review.py"), str(EXAMPLES / "cbom-inventory.json"),
               str(EXAMPLES / "evidence.json"), str(EXAMPLES / "artifacts"), "--stage", "plan",
               "--max-days", "30", "--as-of", "2026-12-08"]
        baseline = json.loads(subprocess.check_output(cmd))
        self.assertNotIn("cbom", baseline)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cbom.json"
            for components, status in [([self.edge], 0), ([self.edge, self.worker], 1), ([], 2)]:
                with self.subTest(status=status):
                    path.write_text(json.dumps(dict(self.document, components=components)), encoding="utf-8")
                    run = subprocess.run(cmd + ["--cbom", str(path)], capture_output=True)
                    self.assertEqual(run.returncode, status)
                    if status == 2:
                        self.assertEqual(run.stdout, b"")
                    else:
                        report = json.loads(run.stdout)
                        self.assertEqual(report["results"], baseline["results"])
                        self.assertEqual(report["cbom"]["complete"], status == 0)

    def test_name_only_comparison(self):
        # Both methods see all the same algorithm records, including nested ones.
        worker = self.worker["components"][0]
        renamed = dict(self.edge, name="X448")
        cases = [
            ("same", [self.edge], True),
            ("second component, same name", [self.edge, worker], False),
            ("replaced reference", [worker], False),
            ("renamed algorithm", [renamed], False),
        ]
        errors = [0, 0]
        for label, assets, expected in cases:
            with self.subTest(case=label):
                self.document["components"] = assets
                observed_names = {asset["name"] for asset in assets}
                mapped_names = {m["name"] for m in self.inventory[0]["cbom_algorithms"]}
                errors[0] += (observed_names == mapped_names) != expected
                errors[1] += self.review()["complete"] != expected
        self.assertEqual(errors, [2, 0])
