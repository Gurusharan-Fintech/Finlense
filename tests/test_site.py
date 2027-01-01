"""Checks for the website build. Run: python -m unittest discover tests"""

import json
import sys
import tempfile
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.metrics import _first_sentence
from core.terms import load_terms
from scripts import build_site
from scripts import refresh_fundamentals as rf
from scripts import refresh_profiles as rp


class Site(unittest.TestCase):
    def test_build_covers_everything_with_clean_text(self):
        with tempfile.TemporaryDirectory() as folder:
            firms, terms = build_site.build(Path(folder), decks=False)
            pages = json.loads((Path(folder) / "data" / "companies.json").read_text(encoding="utf-8"))
            page_html = (Path(folder) / "index.html").read_text(encoding="utf-8")
            for name in re.findall(r'(?:src|href)="([^"#:]+)"', page_html):
                self.assertTrue((Path(folder) / name).exists(), name)
            # The home page names these directly
            for item in re.findall(r'"([A-Z]{2,5}|[a-z]+-[a-z0-9-]+)"', " ".join(re.findall(r'(?:clips = )[^;]*?\]', (Path(folder) / "app.js").read_text(encoding="utf-8")))):
                self.assertTrue(item in pages or item in {t["id"] for t in load_terms()}, item)
        self.assertGreater(firms, 490)
        self.assertEqual(terms, 210)
        for symbol, page in pages.items():
            self.assertGreater(len(page["about"]), 30, symbol)
            self.assertTrue(page["risk"] and page["cards"] and page["as_of"], symbol)

    def test_risk_names_the_most_pressing_number(self):
        calm = {"margin": 0.2, "growth": 0.1, "debt_ratio": 0.5}
        self.assertIn("more than it earns", build_site.risk_line({**calm, "margin": -0.1, "growth": -0.2}))
        self.assertIn("shrank 3.0%", build_site.risk_line({**calm, "growth": -0.03}))
        self.assertIn("$3.00 in long-term debt", build_site.risk_line({**calm, "debt_ratio": 3}))
        self.assertIn("too few figures", build_site.risk_line(dict.fromkeys(calm)))

    def test_missing_quarter_is_not_used_for_growth_or_margin(self):
        row = lambda end, sales: {"end": end, "revenue": sales, "net_income": 10}
        rows = [row("2025-06-30", 100), row("2025-09-30", 100), row("2026-06-30", 120), row("2026-09-30", 150)]
        k = build_site.key_figures({"quarters": rows, "annual": [], "balance": {"equity": None, "long_term_debt": 5}})
        self.assertAlmostEqual(k["growth"], 0.5)
        self.assertEqual(k["period"], "the latest quarter")
        self.assertIsNone(k["debt_ratio"])

    def test_every_concept_is_sorted_once(self):
        groups = json.loads((ROOT / "data" / "concept_groups.json").read_text(encoding="utf-8"))
        terms, kinds = {t["id"]: t for t in load_terms()}, groups["kinds"]
        names = [job["name"] for job in groups["jobs"]]
        for listed in [*kinds.values(), *(job["terms"] for job in groups["jobs"])]:
            self.assertEqual(len(listed), len(set(listed)))
            self.assertEqual(set(listed) - set(terms), set())
        main = kinds["must"] + kinds["everyday"] + kinds["niche"]
        self.assertEqual(len(main), len(set(main)))
        for term in terms.values():
            home = groups["home_job"][term["category"]]
            self.assertIn(term["id"], groups["jobs"][names.index(home)]["terms"])

    def test_initials_do_not_end_a_sentence(self):
        self.assertEqual(_first_sentence("D.R. Horton, Inc. builds homes. It sells them."), "D.R. Horton, Inc. builds homes.")


def fact(start, end, value, form="10-K", filed="2026-02-01", accn="a"):
    return {"start": start, "end": end, "val": value, "form": form, "filed": filed, "accn": accn}


def usd(*facts):
    return {"units": {"USD": list(facts)}}


class Filings(unittest.TestCase):
    YEAR, NINE, QUARTER = ("2025-01-01", "2025-12-31"), ("2025-01-01", "2025-09-30"), ("2025-07-01", "2025-09-30")

    def test_restated_year_wins_and_other_forms_are_ignored(self):
        gaap = {"NetIncomeLoss": usd(
            fact(*self.YEAR, 5), fact(*self.YEAR, 8, "10-K/A", "2026-03-01"), fact(*self.YEAR, 7, "DEF 14A", "2026-04-01"),
        )}
        self.assertEqual(list(rf.pick(gaap, ("NetIncomeLoss",), "USD", rf.ANNUAL, 350, 380)[1].values()), [8])

    def test_old_label_does_not_hide_the_current_one(self):
        gaap = {
            "NetIncomeLoss": usd(fact("2014-01-01", "2014-12-31", 1)),
            "NetIncomeLossAvailableToCommonStockholdersBasic": usd(fact(*self.YEAR, 9)),
        }
        self.assertEqual(rf.pick(gaap, rf.FLOWS["net_income"], "USD", rf.ANNUAL, 350, 380)[1], {self.YEAR: 9})

    def test_fourth_quarter_is_the_year_minus_nine_months(self):
        gaap = {"Revenues": usd(fact(*self.YEAR, 100), fact(*self.NINE, 70, "10-Q"), fact(*self.QUARTER, 25, "10-Q"))}
        self.assertEqual(rf.quarters(gaap, ("Revenues",)), {"2025-09-30": 25, "2025-12-31": 30})

    def test_bank_sales_are_interest_plus_fees(self):
        contract = "RevenueFromContractWithCustomerExcludingAssessedTax"
        gaap = {"InterestIncomeExpenseNet": usd(fact(*self.YEAR, 60)), "NoninterestIncome": usd(fact(*self.YEAR, 20)), contract: usd(fact(*self.YEAR, 15))}
        rf.add_revenue_totals(gaap)
        self.assertEqual(rf.pick(gaap, rf.FLOWS["revenue"], "USD", rf.ANNUAL, 350, 380)[1], {self.YEAR: 80})

    def test_investor_link_is_found_on_a_homepage(self):
        page = '<a href="/about">About</a><a class="x" href="https://ir.example.com/home"><span>Investors</span></a>'
        self.assertEqual(rp.investor_link("https://example.com/", page), "https://ir.example.com/home")
        self.assertIsNone(rp.investor_link("https://example.com/", '<a href="javascript:x()">Investors</a>'))
        deep = '<a href="https://investors.example.com/board">Our board</a>'
        self.assertEqual(rp.investor_link("https://example.com/", deep), "https://investors.example.com/")

    def test_pronunciation_brackets_are_dropped_but_others_stay(self):
        self.assertEqual(rp.clean("Fiserv, Inc. ( fy-SURV) is"), "Fiserv, Inc. is")
        self.assertEqual(rp.clean("Berkshire () is (founded 1839) old"), "Berkshire is (founded 1839) old")


if __name__ == "__main__":
    unittest.main()
