"""Tests for the G3 boundary-class regression matrix.

The matrix owns no geometry: it constructs the roadmap Phase 3 boundary
classes, drives the frozen G0 engine in a fresh interpreter and collects
the frozen engine's own hard-gate report. These tests cover the parts
that are the module's own responsibility, and they never invoke the
generator for real.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from boundary_class_matrix import (  # noqa: E402
    CLASS_BUILDERS,
    CLASS_ORDER,
    BoundaryClassError,
    build_boundary_class_source,
    class_stone_count,
    run_boundary_class_case,
    scale_class_to_target_area,
    summarise_matrix,
    write_matrix_csv,
)


class BoundaryClassFixtureTests(unittest.TestCase):
    def test_every_roadmap_class_is_defined(self):
        for name in ("rectangle", "curve", "l_shape", "u_shape", "narrow",
                     "multi_concave", "tree_hole"):
            self.assertIn(name, CLASS_BUILDERS)
        # multi_region stays available as an inspectable fixture but is not
        # a boundary-class matrix entry: the frozen native reader accepts one
        # connected region, and multi-region composition is already covered
        # by G2-26 and G2-27.
        self.assertIn("multi_region", CLASS_BUILDERS)
        self.assertNotIn("multi_region", CLASS_ORDER)
        self.assertTrue(set(CLASS_ORDER).issubset(set(CLASS_BUILDERS)))
    def test_source_bytes_are_reproducible(self):
        for name in CLASS_ORDER:
            first = build_boundary_class_source(name)
            second = build_boundary_class_source(name)
            self.assertEqual(first, second, name)

    def test_every_class_has_distinct_bytes(self):
        digests = {}
        for name in CLASS_ORDER:
            digest = sha256(build_boundary_class_source(name)).hexdigest()
            self.assertNotIn(digest, digests, f"{name} duplicates {digests.get(digest)}")
            digests[digest] = name

    def test_source_is_millimetre_dxf(self):
        import ezdxf
        import io
        for name in CLASS_ORDER:
            document = ezdxf.read(io.StringIO(
                build_boundary_class_source(name).decode("utf-8")))
            self.assertEqual(document.units, 4, name)

    def test_unknown_class_is_rejected(self):
        with self.assertRaises(BoundaryClassError) as caught:
            build_boundary_class_source("not-a-class")
        self.assertEqual(caught.exception.code, "UNKNOWN_BOUNDARY_CLASS")

    def test_stone_count_follows_frozen_density(self):
        # 120 m2 at the frozen A density of the accepted case.
        self.assertEqual(class_stone_count(), 800)

    def test_classes_have_the_expected_topology(self):
        from shapely.geometry import Polygon
        for name in CLASS_ORDER:
            rings = CLASS_BUILDERS[name](16766.0, 16766.0 * 0.4268)
            outer = Polygon(rings[0])
            self.assertGreater(outer.area, 0.0, name)
            if name == "tree_hole":
                self.assertEqual(len(rings), 2)
                hole = Polygon(rings[1])
                self.assertTrue(outer.contains(hole))
            elif name == "multi_region":
                self.assertEqual(len(rings), 2)
                first = Polygon(rings[0])
                second = Polygon(rings[1])
                self.assertFalse(first.intersects(second))
            else:
                self.assertEqual(len(rings), 1, name)

    def test_every_class_is_a_simple_ring_without_repeated_vertex(self):
        # The frozen native reader rejects a degenerate segment, so no ring
        # may repeat a vertex.
        from shapely.geometry import Polygon
        from shapely.validation import explain_validity
        for name in CLASS_ORDER:
            for ring in CLASS_BUILDERS[name](16766.0, 16766.0 * 0.4268):
                for a, b in zip(ring, ring[1:]):
                    self.assertNotEqual(a, b, f"{name} repeats a vertex")
                polygon = Polygon(ring)
                self.assertTrue(polygon.is_valid,
                                f"{name}: {explain_validity(polygon)}")

    def test_every_class_paves_the_same_120_square_metres(self):
        from shapely.geometry import Polygon
        for name in CLASS_ORDER:
            rings = scale_class_to_target_area(
                CLASS_BUILDERS[name](16766.0, 16766.0 * 0.4268))
            polygons = [Polygon(ring) for ring in rings]
            if len(polygons) == 1:
                paved = polygons[0].area
            elif len(polygons) == 2 and polygons[0].contains(polygons[1]):
                paved = polygons[0].area - polygons[1].area
            else:
                paved = sum(polygon.area for polygon in polygons)
            self.assertAlmostEqual(
                paved / 1e6, 120.0, delta=0.05, msg=name)

    def test_the_slender_class_has_two_distinct_conditions(self):
        # A fixed 120 m2 area against a 1170 x 570 mm net forces an extreme
        # aspect ratio, so the slender class is reported at two conditions.
        from shapely.geometry import Polygon
        ordinary = Polygon(scale_class_to_target_area(
            CLASS_BUILDERS["narrow"](16766.0, 16766.0 * 0.4268))[0])
        extreme = Polygon(scale_class_to_target_area(
            CLASS_BUILDERS["narrow_extreme"](16766.0, 16766.0 * 0.4268))[0])

        def aspect(polygon):
            x0, y0, x1, y1 = polygon.bounds
            return max((x1 - x0) / (y1 - y0), (y1 - y0) / (x1 - x0))

        self.assertAlmostEqual(aspect(ordinary), 4.0, delta=0.1)
        self.assertGreater(aspect(extreme), 50.0)
        self.assertIn("narrow_extreme", CLASS_ORDER)


class MatrixSummaryTests(unittest.TestCase):
    def _record(self, class_name, seed, local_pass, **extra):
        report = {
            "local_pass": local_pass,
            "area_error_mm2": 0.0,
            "overlap_mm2": 0.0,
            "wall_drift_mm": 0.0,
            "junctions": {"four": [], "near": [], "ok": True},
            "cad_faces": 800,
            "cad_delta_mm2": 0.0,
            "grade_area": {"Grade.M": 1.0},
            "violations": [],
            "seconds": 1.0,
        }
        record = {
            "class": class_name,
            "seed": seed,
            "stone_count": 800,
            "source_sha256": "a" * 64,
            "returncode": 0,
            "stdout": "",
            "stderr": "",
            "report": report,
        }
        record.update(extra)
        return record

    def test_summary_counts_pass_and_failure(self):
        summary = summarise_matrix([
            self._record("rectangle", 43, True),
            self._record("rectangle", 44, False),
            self._record("l_shape", 43, True),
        ])
        self.assertEqual(summary["case_total"], 3)
        self.assertEqual(summary["case_local_pass"], 2)
        self.assertEqual(summary["case_failed"], 1)

    def test_summary_keeps_failure_details(self):
        failing = self._record("u_shape", 43, False)
        failing["report"]["violations"] = [{"id": 3, "center": [1.0, 2.0]}]
        failing["report"]["junctions"] = {"four": [], "near": [[1, 2]], "ok": False}
        summary = summarise_matrix([failing])
        case = summary["classes"]["u_shape"]["cases"][0]
        self.assertEqual(case["violation_count"], 1)
        self.assertEqual(case["violations"][0]["id"], 3)
        self.assertEqual(case["near_four_way_junctions"], 1)
        self.assertFalse(case["junction_ok"])

    def test_summary_keeps_bounded_failure_evidence(self):
        broken = {
            "class": "narrow",
            "seed": 43,
            "stone_count": 800,
            "source_sha256": "b" * 64,
            "returncode": 2,
            "stdout": "",
            "stderr": "boom",
            "failure": {"error_code": "TimeoutError", "error": "budget"},
        }
        summary = summarise_matrix([broken])
        case = summary["classes"]["narrow"]["cases"][0]
        self.assertFalse(case["executed"])
        self.assertEqual(case["failure_code"], "TimeoutError")
        self.assertIsNone(case["local_pass"])

    def test_csv_view_lists_every_case(self):
        summary = summarise_matrix([
            self._record("rectangle", 43, True),
            self._record("l_shape", 44, False),
        ])
        import csv
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "matrix.csv"
            write_matrix_csv(summary, path)
            rows = list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["class"], "rectangle")
        self.assertEqual(rows[1]["class"], "l_shape")


class CaseRunnerTests(unittest.TestCase):
    def test_case_failure_is_preserved_not_hidden(self):
        # A missing interpreter must surface as a recorded failure, never
        # as a silent pass.
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            record = run_boundary_class_case(
                "rectangle",
                43,
                output_directory=Path(directory) / "case",
                budget_seconds=5.0,
                stone_count=3,
                python_executable="definitely-not-a-python-executable",
            )
        self.assertNotEqual(record["returncode"], 0)
        self.assertFalse(record.get("report"))
        self.assertEqual(record["failure"]["error_code"], "FileNotFoundError")
        self.assertIn("source_sha256", record)
        self.assertEqual(len(record["source_sha256"]), 64)


if __name__ == "__main__":
    unittest.main(verbosity=2)
