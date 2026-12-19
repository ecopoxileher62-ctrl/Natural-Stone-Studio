"""The density of a field comes from the picture, not from the stock.

The stock size is a variable: the user may work with a large or a small
block of stone. What must not change with it is how many stones the field
holds, because that number is what the registered original shows. A layout
whose piece count follows the stock area makes a small stock produce more
and smaller stones, and the five styles stop looking like their originals.

These checks pin the two rules that keep the density and the scale apart:

- the piece count of a style and an area is the frozen G0 one;
- the same style and area keep that piece count for every stock size.
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RECORDS = ROOT / "development" / "records"
for extra in (RECORDS / "G0-LIVE-REGION", RECORDS / "G0-FIVE-JUNCTIONS",
              RECORDS / "AB-VISUAL-RESTORE", RECORDS / "G0-BOUNDARY-PROTOTYPE"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from g0_execution_plan import _load_style_cases
from stock_scale import plan_scale, registered_density

AREA_MM2 = 120.0 * 1e6
# A spread of stock sizes a user may realistically work with.
STOCKS = [(1800.0, 1200.0), (1500.0, 1000.0), (2400.0, 1600.0), (900.0, 600.0)]


class DensityIsIndependentOfStockTests(unittest.TestCase):
    def setUp(self):
        self.cases = _load_style_cases()
        self.reference = json.loads((HERE / "stock_reference.json").read_bytes())

    def test_the_registered_density_is_the_frozen_g0_one(self):
        for style, (x, y, count) in self.cases.items():
            self.assertEqual(registered_density(style, AREA_MM2, (x, y, count)),
                             round(AREA_MM2 * count / (x * y)),
                             f"{style} density is not the frozen G0 one")

    def test_the_piece_count_does_not_follow_the_stock_size(self):
        for style, (x, y, count) in self.cases.items():
            density = registered_density(style, AREA_MM2, (x, y, count))
            for stock in STOCKS:
                plan = plan_scale(style, self.reference[style]["sha256"],
                                  AREA_MM2, stock, piece_count=density)
                self.assertEqual(plan["piece_count"], density,
                                 f"{style} at {stock} changed the piece count")

    def test_the_scale_still_follows_the_stock(self):
        """A smaller stock gives smaller stones, so a stone still fits."""
        for style, (x, y, count) in self.cases.items():
            density = registered_density(style, AREA_MM2, (x, y, count))
            units = []
            for stock in STOCKS:
                plan = plan_scale(style, self.reference[style]["sha256"],
                                  AREA_MM2, stock, piece_count=density)
                units.append(plan["unit_mm"])
                length, width = plan["stock_mm"]
                peak_long, peak_short = plan["reference_peak_mm"]
                self.assertLessEqual(peak_long, length + 1e-6,
                                     f"{style} peak is longer than the stock")
                self.assertLessEqual(peak_short, width + 1e-6,
                                     f"{style} peak is wider than the stock")
            self.assertGreater(units[0], units[-1],
                               "a larger stock must give larger stones")

    def test_a_call_without_a_count_keeps_the_old_behaviour(self):
        """A direct call still derives a count, so nothing depends on it."""
        for style in self.cases:
            plan = plan_scale(style, self.reference[style]["sha256"],
                              AREA_MM2, (1800.0, 1200.0))
            self.assertGreaterEqual(plan["piece_count"], 3)


if __name__ == "__main__":
    unittest.main()
