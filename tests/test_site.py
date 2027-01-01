"""Checks for the website build. Run: python -m unittest discover tests"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.metrics import _first_sentence
from scripts import build_site


class Site(unittest.TestCase):
    def test_build_covers_everything_with_clean_text(self):
        with tempfile.TemporaryDirectory() as folder:
            firms, terms = build_site.build(Path(folder), decks=False)
            pages = json.loads((Path(folder) / "data" / "companies.json").read_text(encoding="utf-8"))
        self.assertGreater(firms, 490)
        self.assertEqual(terms, 210)
        for symbol, page in pages.items():
            self.assertGreater(len(page["about"]), 30, symbol)
            self.assertTrue(page["risk"] and page["cards"] and page["as_of"], symbol)

    def test_risk_names_the_most_pressing_number(self):
        self.assertIn("more than it earns", build_site.risk_line({"profitMargins": -0.1, "revenueGrowth": -0.2}))
        self.assertIn("$1,000", build_site.risk_line({"profitMargins": 0.2, "trailingPE": 1000, "revenueGrowth": -0.01}))
        self.assertIn("$3.00 for every $1", build_site.risk_line({"profitMargins": 0.2, "trailingPE": 20, "debtToEquity": 300}))
        self.assertIn("slower growth", build_site.risk_line({"profitMargins": 0.2, "trailingPE": 12}))

    def test_initials_do_not_end_a_sentence(self):
        self.assertEqual(_first_sentence("D.R. Horton, Inc. builds homes. It sells them."), "D.R. Horton, Inc. builds homes.")


if __name__ == "__main__":
    unittest.main()
