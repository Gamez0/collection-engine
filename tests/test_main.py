import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from main import parse_csv, run

TODAY = dt.date(2026, 12, 3)
NOW = dt.datetime(2026, 12, 3, 1, tzinfo=dt.timezone.utc)
# Synthetic fixtures, not live market observations.
CSV = 'observation_date,DGS10\n2026-12-01,4.12\n2026-12-02,.\n2026-11-30,4.10\n'

class Tests(unittest.TestCase):
    def test_latest_valid(self):
        record = parse_csv(CSV, TODAY)
        self.assertEqual(record['observation_date'], '2026-12-01')
        self.assertEqual(record['value'], 4.12)
    def test_old_header(self):
        self.assertEqual(parse_csv(CSV.replace('observation_date', 'DATE'), TODAY)['value'], 4.12)
    def test_invalid(self):
        for payload in ['<html>error</html>', 'DATE,DGS10\n2026-12-01,NaN', 'DATE,DGS10\n2026-12-04,4', 'DATE,DGS10\n2026-11-01,4', 'DATE,DGS10\n2026-12-01,.']:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                parse_csv(payload, TODAY)
    def test_success(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            self.assertEqual(run(p, lambda: CSV, NOW, lambda _: None), 0)
            self.assertEqual(json.loads((p/'status.json').read_text())['status'], 'success')
            self.assertEqual(json.loads((p/'latest.json').read_text())['value'], 4.12)
    def test_failure_preserves_last_good(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'latest.json').write_text('last good')
            self.assertEqual(run(p, lambda: 'bad', NOW, lambda _: None), 1)
            self.assertEqual((p/'latest.json').read_text(), 'last good')
            status = json.loads((p/'status.json').read_text())
            self.assertEqual(status['status'], 'failed')
            self.assertEqual(len(status['attempts']), 3)
    def test_retry_then_success(self):
        samples = iter(['bad', CSV])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            self.assertEqual(run(p, lambda: next(samples), NOW, lambda _: None), 0)
            self.assertEqual(len(json.loads((p/'status.json').read_text())['attempts']), 2)
