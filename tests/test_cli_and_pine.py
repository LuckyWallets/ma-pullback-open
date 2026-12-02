import csv
from io import StringIO
from pathlib import Path
import subprocess
import sys
import unittest

from ma_pullback.__main__ import scan
from ma_pullback.detector import Settings


ROOT = Path(__file__).resolve().parents[1]


class InterfaceTests(unittest.TestCase):
    def test_cli_example(self):
        result = subprocess.run(
            [sys.executable, "-m", "ma_pullback", "examples/synthetic_ohlcv.csv", "--length", "3"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        )
        rows = list(csv.DictReader(result.stdout.splitlines()))
        self.assertEqual([row["decision_code"] for row in rows], ["1", "1", "1", "0", "3", "4", "2"])
        self.assertEqual([row["timestamp"] for row in rows if row["signal"] == "1"],
                         ["2025-01-04T00:00:00+00:00"])

    def test_invalid_csv(self):
        for rows, error in [
            ("2025-01-01,10,11,9,10", "explicit timezone"),
            ("2025-01-01T00:00Z,nan,11,9,10", "finite"),
            ("2025-01-01T00:00Z,10,8,9,10", "high and low"),
            ("2025-01-01T00:00Z,10,11,9", "match the header"),
            ("2025-01-01T00:00Z,10,11,9,10\n2025-01-01T01:00+01:00,10,11,9,10", "strictly increasing"),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                scan(StringIO("timestamp,open,high,low,close\n" + rows), StringIO(), Settings())

    def test_pine_source_contract(self):
        pine = (ROOT / "pine" / "ma_pullback_open.pine").read_text(encoding="utf-8")
        self.assertTrue(pine.startswith("//@version=6"))
        self.assertIn("signal = barstate.isconfirmed and fromAbove and touched and reclaimed", pine)
        self.assertIn("close[1] > reference[1]", pine)
        self.assertIn("low <= reference", pine)
        self.assertIn("close > reference", pine)
        self.assertIn("alertcondition(signal,", pine)
        self.assertNotIn("request.", pine)
