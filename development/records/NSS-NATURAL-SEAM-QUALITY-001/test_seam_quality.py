"""Automated tests for the public shared-seam curvature rule.

Task NSS-NATURAL-SEAM-QUALITY-001.  Run with:

    python -m unittest test_seam_quality

The tests cover the measurement of one seam, the public gate, the calibration
thresholds and the shared-seam coordination repair.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))

import seam_quality as sq  # noqa: E402


def straight(a, b, count=2):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    return [tuple(a + (b - a) * i / (count - 1)) for i in range(count)]


def arc(a, b, depth=20.0, count=25):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    chord = b - a
    length = float(np.linalg.norm(chord))
    normal = np.array([-chord[1], chord[0]]) / length
    t = np.linspace(0.0, 1.0, count)
    points = a + np.outer(t, chord) + np.outer(depth * np.sin(np.pi * t), normal)
    return [tuple(p) for p in points]


class SeamMeasurementTests(unittest.TestCase):
    def test_two_point_seam_is_a_pure_straight_seam(self):
        metrics = sq.seam_metrics(straight((0, 0), (300, 0)))
        self.assertIn("PURE_STRAIGHT_SEAM", metrics["failures"])
        self.assertFalse(metrics["passed"])

    def test_long_straight_run_is_reported(self):
        metrics = sq.seam_metrics(straight((0, 0), (400, 0)))
        self.assertIn("LONG_STRAIGHT_RUN", metrics["failures"])
        self.assertGreaterEqual(metrics["straight_run"]["length_mm"], 200.0)

    def test_curved_seam_passes_the_shared_rule(self):
        metrics = sq.seam_metrics(arc((0, 0), (300, 0), depth=20.0))
        self.assertNotIn("PURE_STRAIGHT_SEAM", metrics["failures"])
        self.assertNotIn("LONG_STRAIGHT_RUN", metrics["failures"])
        self.assertTrue(metrics["passed"])

    def test_bow_ratio_is_measured_against_the_chord(self):
        metrics = sq.seam_metrics(arc((0, 0), (400, 0), depth=40.0))
        self.assertAlmostEqual(metrics["bow"]["bow_ratio"], 0.1, places=3)

    def test_bow_below_the_style_range_is_reported(self):
        thresholds = dict(min_bow_ratio=0.025)
        metrics = sq.seam_metrics(arc((0, 0), (400, 0), depth=4.0), thresholds)
        self.assertIn("BOW_BELOW_STYLE_RANGE", metrics["failures"])

    def test_mechanical_wave_is_reported(self):
        t = np.linspace(0.0, 1.0, 120)
        wave = np.array([(x, 18.0 * np.sin(2 * np.pi * 4 * x / 600.0)) for x in t * 600])
        metrics = sq.seam_metrics([tuple(p) for p in wave])
        self.assertIn("MECHANICAL_WAVE", metrics["failures"])

    def test_dense_smooth_sampling_is_not_a_fake_kink(self):
        metrics = sq.seam_metrics(arc((0, 0), (300, 0), depth=20.0, count=27))
        self.assertNotIn("FAKE_KINK", metrics["failures"])

    def test_inserted_spike_is_a_fake_kink(self):
        points = [tuple(p) for p in arc((0, 0), (300, 0), depth=20.0)]
        base = points[12]
        # A narrow spike: two points close together with a hard turn between
        # them, inserted into an otherwise smooth curve.
        points[12:12] = [(base[0] - 1.0, base[1] + 3.0), (base[0] + 1.0, base[1] - 3.0)]
        metrics = sq.seam_metrics(points)
        self.assertIn("FAKE_KINK", metrics["failures"])


class CalibrationTests(unittest.TestCase):
    def test_thresholds_are_calibrated_for_every_style(self):
        data = json.loads((HERE / "thresholds.json").read_bytes())
        for style in "ABCDE":
            entry = data["styles"][style]
            self.assertGreater(entry["min_bow_ratio"], 0.0)
            self.assertGreater(entry["max_straight_run_ratio"], 0.0)
            self.assertEqual(data["calibration"][style]["original_straight_seams"], 0)

    def test_shared_thresholds_use_the_product_constants(self):
        data = json.loads((HERE / "thresholds.json").read_bytes())
        self.assertEqual(data["shared"]["long_straight_min_mm"], 200.0)
        self.assertEqual(data["shared"]["min_stone_width_mm"], 200.0)
        self.assertEqual(data["shared"]["max_aspect_ratio"], 2.6)


class GeometryAuditTests(unittest.TestCase):
    def _geometry(self, edges, stones=2, width=1000.0, height=1000.0):
        return dict(width=width, height=height, stones=stones, style="A", edges=edges)

    def test_boundary_edges_are_excluded_from_the_straight_rule(self):
        edges = [dict(nodes=[0, 1], owners=[0], points=straight((0, 0), (1000, 0))),
                 dict(nodes=[1, 2], owners=[1], points=straight((1000, 0), (1000, 1000))),
                 dict(nodes=[2, 3], owners=[2], points=straight((1000, 1000), (0, 1000))),
                 dict(nodes=[3, 0], owners=[0], points=straight((0, 1000), (0, 0)))]
        report = sq.audit_geometry(self._geometry(edges, stones=1), {}, "A")
        self.assertEqual(report["internal_seams"], 0)
        self.assertEqual(report["boundary_excluded"], 4)
        self.assertTrue(report["passed"])

    def test_a_straight_internal_seam_is_an_offender(self):
        edges = [dict(nodes=[0, 1], owners=[0, 1], points=straight((0, 0), (300, 0)))]
        report = sq.audit_geometry(self._geometry(edges), {}, "A")
        self.assertEqual(report["straight_internal_seams"], 1)
        self.assertEqual(len(report["offenders"]), 1)
        self.assertEqual(report["offenders"][0]["stones"], ["0", "1"])
        self.assertIn("start_point", report["offenders"][0]["straight_run"])


if __name__ == "__main__":
    unittest.main()
