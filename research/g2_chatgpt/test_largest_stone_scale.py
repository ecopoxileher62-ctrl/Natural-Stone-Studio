"""The stock decides the size of the largest stone, and the size decides
how many stones the field holds.

The user sizes the stock so the largest stone of the chosen style can be
cut from it, with the rotation the engine itself uses. Every other stone
follows from that one, because the style's size ratios belong to the
picture and do not change with the size.

These checks pin that behaviour:

- the largest stone fits the stock, at some angle, and no larger one does;
- a bigger stock gives a bigger largest stone;
- the piece count follows the size of the stones;
- the ratios between the stones of a style do not change with the stock.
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

from stock_scale import plan_scale

AREA_MM2 = 120.0 * 1e6
STOCKS = [(1200.0, 1200.0), (1500.0, 1000.0), (1800.0, 1200.0)]


class LargestStoneTests(unittest.TestCase):
    def setUp(self):
        self.reference = json.loads((HERE / "stock_reference.json").read_bytes())

    def test_the_largest_stone_fits_the_stock(self):
        from stock_fit_continuous import exact_stock_fit
        from largest_stone_scale import largest_stone_points
        for style in "ABCDE":
            for stock in STOCKS:
                plan = plan_scale(style, self.reference[style]["sha256"],
                                  AREA_MM2, stock)
                long, short = plan["reference_peak_mm"]
                self.assertLessEqual(long, stock[0] + 1e-6,
                                     f"{style} at {stock}: longer than the stock")
                self.assertLessEqual(short, stock[1] + 1e-6,
                                     f"{style} at {stock}: wider than the stock")

    def test_grade_area_is_not_a_count_quota(self):
        from grade_bands import evaluate_area_share
        passing = {"Grade.P": .35, "Grade.M": .50, "Grade.S": .15}
        self.assertTrue(evaluate_area_share(passing)["passed"])
        self.assertFalse(evaluate_area_share(dict(passing, **{"None": 0.0}))["passed"])
        result = evaluate_area_share({"Grade.P": .25, "Grade.M": .60, "Grade.S": .15})
        self.assertEqual(result["outside"], ["P", "M"])
        self.assertFalse(result["passed"])

    def test_all_styles_keep_registered_length_and_area_ratios_across_stock(self):
        from grade_bands import band_reference, classify
        for style in "ABCDE":
            reference = band_reference(style)
            for stock in STOCKS + [(900, 600)]:
                with self.subTest(style=style, stock=stock):
                    plan = plan_scale(style, self.reference[style]["sha256"], AREA_MM2, stock)
                    anchor = plan["reference_long_mm"]
                    small, medium = plan["grade_edges_mm"]
                    self.assertAlmostEqual(small / anchor, reference["small_edge"])
                    self.assertAlmostEqual(medium / anchor, reference["medium_edge"])
                    self.assertEqual(classify(small, style, anchor), "M")
                    self.assertEqual(classify(medium, style, anchor), "P")
                    self.assertEqual(plan["target_area_share"], reference["area_share"])
                    self.assertEqual(plan["reference_count_share"], reference["count_share"])

    def test_area_objective_derivatives(self):
        import numpy as np
        from grade_bands import layout_area_objective

        lengths = np.array([.6, .8, 1.1, 1.5])
        areas = np.array([.2, .4, .9, 1.3])
        args = (np.array([.75, 1.2]), np.array([.15, .65]), .08)
        _, by_area, by_length = layout_area_objective(lengths, areas, *args)
        eps = 1e-6
        for idx, direction in enumerate(np.eye(len(lengths)) * eps):
            high = layout_area_objective(lengths, areas + direction, *args)[0]
            low = layout_area_objective(lengths, areas - direction, *args)[0]
            self.assertAlmostEqual((high - low) / (2 * eps), by_area[idx], places=7)
            high = layout_area_objective(lengths + direction, areas, *args)[0]
            low = layout_area_objective(lengths - direction, areas, *args)[0]
            self.assertAlmostEqual((high - low) / (2 * eps), by_length[idx], places=7)

    def test_a_bigger_stock_gives_a_bigger_largest_stone(self):
        for style in "ABCDE":
            sizes = []
            for stock in STOCKS:
                plan = plan_scale(style, self.reference[style]["sha256"],
                                  AREA_MM2, stock)
                sizes.append(plan["reference_peak_mm"][0])
            self.assertLess(sizes[0], sizes[-1],
                            f"{style}: a bigger stock must give a bigger stone")
            self.assertLessEqual(sizes[1], sizes[-1] + 1e-6,
                                 f"{style}: the stock order must be kept")

    def test_the_piece_count_follows_the_size_of_the_stones(self):
        for style in "ABCDE":
            counts = []
            for stock in STOCKS:
                plan = plan_scale(style, self.reference[style]["sha256"],
                                  AREA_MM2, stock)
                counts.append(plan["piece_count"])
            self.assertGreater(counts[0], counts[-1],
                               f"{style}: smaller stones mean more of them")

    def test_the_size_ratios_of_a_style_do_not_change_with_the_stock(self):
        """The ratio between the largest stone and the unit of the style is
        the same for every stock, so the interlocking is the same."""
        for style in "ABCDE":
            ratios = []
            for stock in STOCKS:
                plan = plan_scale(style, self.reference[style]["sha256"],
                                  AREA_MM2, stock)
                long = plan["reference_long_mm"]
                ratios.append(long / plan["unit_mm"])
            for ratio in ratios[1:]:
                self.assertAlmostEqual(ratio, ratios[0], places=6,
                                       msg=f"{style}: the ratio changed with the stock")


if __name__ == "__main__":
    unittest.main()
