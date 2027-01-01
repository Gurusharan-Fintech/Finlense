"""Checks for the Phase 0 fixes. Run: python -m unittest discover tests"""

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import concept_ppt, metrics, ppt, video_script

INFO = {"shortName": "Test Co", "debtToEquity": 79.5, "revenueGrowth": 0.117, "profitMargins": 0.27, "beta": 1.2}


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Decks(unittest.TestCase):
    def test_debt_matches_dashboard(self):
        cards = metrics.build_at_a_glance(INFO, pd.DataFrame())
        for module in (ppt, concept_ppt):
            deck = Presentation(module.build_company_deck("TST", {"name": "Test Co", "info": INFO}, cards, {}))
            text = " ".join(s.text_frame.text for slide in deck.slides for s in slide.shapes if s.has_text_frame)
            self.assertIn("Debt to equity is 0.80x", text)
            self.assertNotIn("79.5", text)


class GrowthLabel(unittest.TestCase):
    def test_growth_is_called_quarterly(self):
        card = next(c for c in metrics.build_at_a_glance(INFO, pd.DataFrame()) if c["label"] == "Revenue growth")
        self.assertIn("latest quarter", card["hint"])
        summary = metrics.plain_company_summary(INFO, pd.DataFrame(), [])
        self.assertIn("Sales in the latest quarter grew 12% on a year earlier", summary)

    def test_video_captions_say_quarter(self):
        snapshot = {"ticker": "TST", "name": "Test Co", "sector": "Tech", "info": INFO}
        with patch.object(video_script, "_GEMINI_DISABLED", True), patch.object(
            video_script.market, "company_snapshot", return_value=snapshot
        ):
            for niche in ("roblox-brainrot", "car-edits", "perfume-ads"):
                beat = video_script.build_script("company", "TST", niche)["beats"][2]
                self.assertTrue(beat["caption"].endswith("in the latest quarter"), beat["caption"])
                self.assertIn("latest quarter", beat["finance_point"])


class Registry(unittest.TestCase):
    def test_partial_run_keeps_other_videos_and_youtube_ids(self):
        merge = load_script("generate_videos").merge_entries
        old = [{"id": "a", "youtube_id": "yt1", "title": "old"}, {"id": "b", "youtube_id": "yt2"}]
        result = merge(old, [{"id": "a", "youtube_id": "", "title": "new"}, {"id": "c", "youtube_id": ""}])
        self.assertEqual([v["id"] for v in result], ["a", "b", "c"])
        self.assertEqual((result[0]["title"], result[0]["youtube_id"]), ("new", "yt1"))
        self.assertEqual(result[1], old[1])


if __name__ == "__main__":
    unittest.main()
