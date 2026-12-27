import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine import evaluate

ROOT = Path(__file__).resolve().parents[1]
BASE = json.loads((ROOT / 'examples/schedule.json').read_text())


class ScheduleTests(unittest.TestCase):
    def test_vectors(self):
        cases = json.loads((ROOT / 'tests/vectors.json').read_text())
        self.assertEqual(len(cases), 9)
        for v in cases:
            with self.subTest(v=v):
                data = {**BASE, **{k: v[k] for k in ('zone', 'through', 'gap', 'fold')},
                        'schedule': [v['wall']], 'observed': []}
                if v.get('invalid'):
                    with self.assertRaises(ValueError):
                        evaluate(data, None)
                else:
                    self.assertEqual(evaluate(data, None), [
                        {'code': 'missing_execution', 'instant': s.replace('Z', '+00:00')}
                        for s in v['expected']
                    ])

    def test_reject_ambiguous_input(self):
        for change in [{'expected': []}, {'version': True}, {'version': 2}, {'tzdb': 'system'},
                       {'gap': 'later'}, {'fold': 'first'}, {'zone': '../UTC'}, {'through': 'today'},
                       {'schedule': BASE['schedule'] * 2}, {'schedule': ['2025-01-01T00:00:00Z']},
                       {'schedule': []}, {'schedule': [None]}, {'schedule': ['2025-01-01T00:00:00'] * 4097},
                       {'observed': ['2025-10-26T02:31:00+01:00']},
                       {'observed': ['2025-03-30T02:30:00+01:00']}]:
            with self.subTest(change=list(change)), self.assertRaises(ValueError):
                evaluate({**BASE, **change}, None)

    def test_corrupt_pin(self):
        with patch.object(Path, 'read_bytes', return_value=b'{}'), self.assertRaises(ValueError):
            evaluate(BASE, None)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "test.json"
            for change, code in [({}, 0), ({"gap": "reject"}, 2), ({"fold": "earlier"}, 1)]:
                fixture.write_text(json.dumps({**BASE, **change}))
                result = subprocess.run([sys.executable, str(ROOT / 'check.py'), str(fixture)],
                                        cwd=tmp, capture_output=True, text=True, timeout=10)
                self.assertEqual((result.returncode, result.stderr), (code, ''))
                rows = json.loads(result.stdout)['findings']
                self.assertEqual(rows, [] if code != 1 else [
                    {'code': 'unexpected_execution', 'instant': '2025-10-26T01:30:00+00:00'}])
