import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from engine import evaluate

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "examples"


def cli(fixture):
    return subprocess.run([sys.executable, str(ROOT / "check.py"), str(fixture)],
                          capture_output=True, text=True, timeout=10, check=False)


class EngineTests(unittest.TestCase):
    def test_pass_fixture(self):
        fixture = FIXTURES / "pass.json"
        self.assertEqual(evaluate(json.loads(fixture.read_text()), fixture), [])

    def test_finding_fixture(self):
        fixture = FIXTURES / "finding.json"
        codes = {item["code"] for item in evaluate(json.loads(fixture.read_text()), fixture)}
        self.assertIn("duplicate_execution", codes)

    def test_requires_both_timestamp_arrays(self):
        for field, value in (("expected", {}), ("observed", ""), ("observed", [1])):
            data = {"zone": "UTC", "expected": [], "observed": [], field: value}
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                evaluate(data, None)

    def test_out_of_range_utc_instant_is_a_validation_error(self):
        for stamp in ("0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00"):
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                evaluate({"zone": "UTC", "expected": [stamp], "observed": []}, None)

    def test_fold_occurrences_are_distinct_and_gap_is_rejected(self):
        data = json.loads((FIXTURES / "pass.json").read_text())
        data["observed"] = [data["expected"][0]] * 2
        self.assertEqual(evaluate(data, None), [
            {"code": "duplicate_execution", "instant": "2025-10-26T00:30:00+00:00", "count": 2},
            {"code": "missing_execution", "instant": "2025-10-26T01:30:00+00:00"},
        ])
        data["observed"] = ["2025-03-30T02:30:00+01:00"]
        with self.assertRaises(ValueError):
            evaluate(data, None)


class CliTests(unittest.TestCase):
    def test_reports_pass(self):
        result = cli(FIXTURES / "pass.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"status": "ok", "findings": []})

    def test_reports_findings(self):
        result = cli(FIXTURES / "finding.json")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "findings")
        self.assertIn("duplicate_execution", {item["code"] for item in report["findings"]})

    def test_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "invalid.json"
            fixture.write_text('{"duplicate": 1, "duplicate": 2}')
            result = cli(fixture)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"status": "invalid_input", "findings": []})

    def test_overflow_is_reported_as_invalid_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "overflow.json"
            path.write_text(json.dumps({"zone": "UTC", "expected": [],
                                        "observed": ["0001-01-01T00:00:00+01:00"]}))
            result = cli(path)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, "")
        self.assertEqual(json.loads(result.stdout), {"status": "invalid_input", "findings": []})
