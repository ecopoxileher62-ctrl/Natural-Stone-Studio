"""The size spread the style profile asks for must survive the partition.

The capacity solve of the layout answers with one area per stone. A
layout that throws the solve away comes out with stones of one size, and
the five styles look alike. These checks measure the spread that came
out against the spread that was asked for, on a field where the answer
is known, so the loss cannot come back unnoticed.
"""
import json
import sys
import time
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RECORDS = ROOT / "development/records"
for extra in (RECORDS / "G0-LIVE-REGION", RECORDS / "G0-FIVE-JUNCTIONS",
              RECORDS / "AB-VISUAL-RESTORE", RECORDS / "G0-BOUNDARY-PROTOTYPE"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

PROFILES = RECORDS / "G0-FIVE-JUNCTIONS" / "profiles.json"
# The registered G0 A-E visual samples and the spread they carry.
ACCEPTED_CV = {"A": 0.423, "B": 0.543, "C": 0.308, "D": 0.336, "E": 0.392}


def spread(values) -> float:
    array = np.asarray(values, dtype=float)
    return float(array.std() / array.mean())


def asked(profile, n, unit) -> float:
    """The spread the profile asks for, after the minimum width floor."""
    floor = min(1.0, 2.0 * 200.0 ** 2 / unit ** 2)
    quantiles = np.array(profile["area_quantiles"])
    target = np.interp(np.linspace(.065, .955, n),
                       np.linspace(0, 1, len(quantiles)), quantiles)
    target = np.maximum(target, floor)
    target *= n / target.sum()
    return float(target.std() / target.mean())


def field(width_mm: float, height_mm: float):
    from shapely.geometry import box
    return box(0.0, 0.0, width_mm, height_mm)


class SizeDistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.profiles = json.loads(PROFILES.read_text(encoding="utf8"))

    def _scaffold(self, style: str, n: int, seed: int, width=3750.0, height=1600.0):
        from prototype import scaffold
        domain = field(width, height)
        profile = self.profiles[style]
        cells, unit = scaffold(domain, n, seed, profile, time.monotonic() + 120)
        areas = np.array([cell.area for cell in cells]) / unit ** 2
        return areas, unit

    def test_the_partition_keeps_the_requested_spread(self) -> None:
        # The registered A sample is 3750x1600 with 38 stones.
        for style in "ABCDE":
            cases = {"A": 38, "B": 26, "C": 43, "D": 30, "E": 35}[style]
            for seed in (43, 44, 45, 46, 42, 999):
                areas, unit = self._scaffold(style, cases, seed)
                kept = spread(areas)
                target = asked(self.profiles[style], cases, unit)
                self.assertGreaterEqual(
                    kept, 0.9 * target,
                    f"style {style} seed {seed}: kept spread {kept:.4f} "
                    f"against the requested {target:.4f}")

    def test_the_styles_differ_in_their_size_spread(self) -> None:
        kept = {}
        for style in "ABCDE":
            cases = {"A": 38, "B": 26, "C": 43, "D": 30, "E": 35}[style]
            areas, unit = self._scaffold(style, cases, 999)
            kept[style] = spread(areas)
        self.assertGreater(kept["B"], kept["A"] * 1.15,
                           "the B profile asks for the widest spread of the five")
        self.assertLess(kept["C"], kept["B"] * 0.9,
                        "the C profile asks for a narrower spread than B")
        for style, value in kept.items():
            self.assertGreater(value, 0.5 * ACCEPTED_CV[style],
                               f"style {style}: spread {value:.4f} against the "
                               f"accepted sample {ACCEPTED_CV[style]}")

    def test_the_desktop_path_keeps_the_same_spread(self) -> None:
        import planar_speed
        from shapely.geometry import box
        from shapely.affinity import scale, translate

        profile = self.profiles["A"]
        n = 38
        domain = box(0.0, 0.0, 3750.0, 1600.0)
        cells, unit = planar_speed.scaffold(domain, n, 999, profile,
                                           time.monotonic() + 120,
                                           reference_layout=True)
        areas = np.array([cell.area for cell in cells]) / unit ** 2
        kept = spread(areas)
        target = asked(profile, n, unit)
        self.assertGreaterEqual(kept, 0.9 * target,
                                f"desktop path kept {kept:.4f} against "
                                f"{target:.4f}")


if __name__ == "__main__":
    unittest.main()
