"""Tests for the G3-29 geometry quality report.

The quality report measures the Phase 3 quality dimensions and detects the
forbidden form families. Every threshold it applies comes from a frozen
source, so these tests pin both the measurements and the threshold sources.

No generator is invoked here: the tests build synthetic geometry.
"""
from __future__ import annotations

from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from geometry_quality_report import (  # noqa: E402
    QualityReportError,
    _frozen_grade_bands,
    _reflex_corner_count,
    analyse_quality,
    approved_tolerance_values,
)


def _face(face_id: str, edges: int = 6, grade: str = "M") -> dict:
    return {
        "id": face_id,
        "region_id": "region",
        "boundary_uses": [],
        "area_mm2": 100000.0,
        "area_grade": grade,
        "number_class": grade,
        "genuine_effective_edge_count": edges,
    }


def _polygon(points):
    from shapely.geometry import Polygon
    return Polygon(points)


def _hexagon(side: float = 300.0, cx: float = 0.0, cy: float = 0.0):
    import math
    return [
        (cx + side * math.cos(math.radians(60 * index)),
         cy + side * math.sin(math.radians(60 * index)))
        for index in range(6)
    ]


class FrozenThresholdTests(unittest.TestCase):
    def test_grade_bands_come_from_the_frozen_module(self):
        bands = _frozen_grade_bands()
        self.assertEqual(set(bands), {"S", "M", "P"})
        self.assertEqual(bands["S"]["min_length_mm"], 200.0)
        self.assertEqual(bands["S"]["max_length_mm"], 500.0)
        self.assertEqual(bands["M"]["min_length_mm"], 500.0)
        self.assertEqual(bands["M"]["max_length_mm"], 1200.0)
        self.assertEqual(bands["P"]["min_length_mm"], 1200.0)
        self.assertEqual(bands["P"]["max_length_mm"], 1800.0)
        self.assertEqual(bands["S"]["min_effective_width_mm"], 200.0)

    def test_approved_tolerances_are_loaded_from_the_approved_policy(self):
        values = approved_tolerance_values()
        self.assertEqual(values["area_conservation_tolerance_mm2"], 1e-05)
        self.assertEqual(values["semantic_edge_angle_threshold_deg"], 0.15)


class QualityDimensionTests(unittest.TestCase):
    def test_every_phase3_dimension_is_present(self):
        hexagon = _hexagon()
        report = analyse_quality(
            [_face("a" * 8 + "-0000-0000-0000-000000000001")],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon)],
            seam_lines={},
        )
        for dimension in ("coverage", "overlap", "void", "edge_count", "nodes",
                          "shared_edge", "boundary", "grade", "size",
                          "failure_coordinates"):
            self.assertIn(dimension, report)

    def test_coverage_and_overlap_are_measured(self):
        hexagon = _hexagon()
        report = analyse_quality(
            [_face("a" * 8 + "-0000-0000-0000-000000000001")],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon)],
            seam_lines={},
        )
        self.assertAlmostEqual(report["coverage"]["coverage_delta_mm2"], 0.0, places=6)
        self.assertAlmostEqual(report["overlap"]["overlap_mm2"], 0.0, places=6)
        self.assertTrue(report["coverage"]["area_conservation_pass"])
        self.assertTrue(report["overlap"]["pass"])

    def test_a_void_inside_the_boundary_is_detected_with_coordinates(self):
        hexagon = _hexagon(side=300.0)
        small = _hexagon(side=100.0, cx=120.0, cy=0.0)
        report = analyse_quality(
            [_face("b" * 8 + "-0000-0000-0000-000000000001")],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(small)],
            seam_lines={},
        )
        self.assertGreater(report["void"]["count"], 0)
        self.assertFalse(report["void"]["pass"])
        codes = [item["code"] for item in report["failure_coordinates"]]
        self.assertIn("UNCOVERED_VOID", codes)
        void_issue = next(item for item in report["failure_coordinates"]
                          if item["code"] == "UNCOVERED_VOID")
        self.assertEqual(len(void_issue["center_mm"]), 2)

    def test_edge_count_histogram_and_range(self):
        hexagons = [_hexagon(side=300.0, cx=400.0 * index, cy=0.0)
                    for index in range(3)]
        report = analyse_quality(
            [_face("c" * 8 + f"-0000-0000-0000-00000000000{index}",
                   edges=5 + index) for index in range(3)],
            domain_polygon=_polygon(hexagons[0]),
            face_polygons=[_polygon(item) for item in hexagons],
            seam_lines={},
        )
        self.assertEqual(report["edge_count"]["histogram"], {"5": 1, "6": 1, "7": 1})
        self.assertTrue(report["edge_count"]["all_within_5_to_8"])
        self.assertEqual(report["edge_count"]["frozen_count_semantics"],
                         "genuine_effective_edge_count")

    def test_grade_area_ratio_and_size_histogram(self):
        # A 300 mm hexagon falls in the frozen S band (200..500 mm).
        hexagon = _hexagon(side=300.0)
        report = analyse_quality(
            [_face("d" * 8 + "-0000-0000-0000-000000000001", grade="M")],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon)],
            seam_lines={},
        )
        self.assertAlmostEqual(report["grade"]["area_ratio"]["M"], 1.0, places=6)
        self.assertEqual(report["size"]["size_band_by_grade"]["M"]["S"], 1)
        self.assertIn("medium_mm", report["size"]["reference_bands_mm"]["M"])

    def test_shared_seam_uniqueness_is_checked(self):
        hexagon = _hexagon()
        first = _face("e" * 8 + "-0000-0000-0000-000000000001")
        second = _face("e" * 8 + "-0000-0000-0000-000000000002")
        first["boundary_uses"] = [
            {"reference_kind": "seam", "reference_id": "seam-1", "direction": 1}]
        second["boundary_uses"] = [
            {"reference_kind": "seam", "reference_id": "seam-1", "direction": -1}]
        report = analyse_quality(
            [first, second],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon), _polygon(hexagon)],
            seam_lines={},
        )
        self.assertTrue(report["shared_edge"]["unique_by_reference"])
        self.assertEqual(report["shared_edge"]["shared_seam_count"], 1)

    def test_a_seam_referenced_twice_in_the_same_direction_is_reported(self):
        hexagon = _hexagon()
        first = _face("f" * 8 + "-0000-0000-0000-000000000001")
        second = _face("f" * 8 + "-0000-0000-0000-000000000002")
        first["boundary_uses"] = [
            {"reference_kind": "seam", "reference_id": "seam-1", "direction": 1}]
        second["boundary_uses"] = [
            {"reference_kind": "seam", "reference_id": "seam-1", "direction": 1}]
        report = analyse_quality(
            [first, second],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon), _polygon(hexagon)],
            seam_lines={},
        )
        self.assertFalse(report["shared_edge"]["unique_by_reference"])


class ForbiddenFormTests(unittest.TestCase):
    def _codes_for(self, polygon, edges=6, grade="M", frozen_count=None):
        # The frozen semantic counter is applied by the frozen engine; the
        # report reads its value, so the tests supply it here.
        count = edges if frozen_count is None else frozen_count
        report = analyse_quality(
            [_face("0" * 8 + "-0000-0000-0000-000000000001", edges=edges,
                   grade=grade)],
            domain_polygon=polygon,
            face_polygons=[polygon],
            seam_lines={},
            face_edge_counts=[count],
        )
        return [item["code"] for item in report["failure_coordinates"]]

    def test_a_triangle_is_rejected(self):
        codes = self._codes_for(_polygon([(0, 0), (400, 0), (200, 300)]),
                                 frozen_count=3)
        self.assertIn("FORBIDDEN_TRIANGLE", codes)

    def test_a_regular_quadrilateral_is_rejected(self):
        codes = self._codes_for(_polygon(
            [(0, 0), (400, 0), (400, 400), (0, 400)]), frozen_count=4)
        self.assertIn("FORBIDDEN_REGULAR_QUADRILATERAL", codes)

    def test_a_narrow_sliver_is_rejected(self):
        codes = self._codes_for(_polygon(
            [(0, 0), (900, 0), (900, 120), (0, 120)]))
        self.assertTrue(
            "FORBIDDEN_NARROW_SLIVER" in codes
            or "FORBIDDEN_SHARP_WEDGE_OR_SLIVER" in codes,
            codes)

    def test_a_dumbbell_with_many_reflex_corners_is_rejected(self):
        # A dumbbell: two lobes joined by a narrow waist. The frozen
        # semantic counter breaks the corner groups at the waist, so the
        # shape reads with concave corners outnumbering its convex ones.
        dumbbell = [
            (0, 0), (200, 0), (200, 150), (400, 150), (400, 0), (600, 0),
            (600, 150), (800, 150), (800, 0), (1000, 0), (1000, 300),
            (800, 300), (800, 450), (600, 450), (600, 300), (400, 300),
            (400, 450), (200, 450), (200, 300), (0, 300),
        ]
        polygon = _polygon(dumbbell)
        # The frozen counter breaks the corner groups at the waist and reads
        # twelve corners for this twenty-vertex dumbbell.
        codes = self._codes_for(polygon, frozen_count=12)
        self.assertIn("FORBIDDEN_SEVERE_CONCAVITY_OR_NECK", codes)

    def test_a_regular_stone_is_not_rejected(self):
        codes = self._codes_for(_polygon(_hexagon(side=300.0)), frozen_count=6)
        self.assertNotIn("FORBIDDEN_TRIANGLE", codes)
        self.assertNotIn("FORBIDDEN_REGULAR_QUADRILATERAL", codes)
        self.assertNotIn("FORBIDDEN_SEVERE_CONCAVITY_OR_NECK", codes)

    def test_reflex_counter_agrees_with_the_geometry(self):
        import math
        convex = [
            (400 * math.cos(math.radians(90 * index)),
             400 * math.sin(math.radians(90 * index)))
            for index in range(4)
        ]
        self.assertEqual(_reflex_corner_count(_polygon(convex)), 0)

    def test_a_locally_approximated_count_must_not_be_used(self):
        # A recomputed vertex count is not the frozen semantic counter.
        # Without an engine value the corner families stay unverified
        # instead of reporting every curved stone as forbidden.
        import math
        curved = [
            (300 * math.cos(math.radians(20 * index)),
             300 * math.sin(math.radians(20 * index)))
            for index in range(18)
        ]
        report = analyse_quality(
            [_face("7" * 8 + "-0000-0000-0000-000000000001", edges=6)],
            domain_polygon=_polygon(curved),
            face_polygons=[_polygon(curved)],
            seam_lines={},
            face_edge_counts=[-1],
        )
        codes = [item["code"] for item in report["failure_coordinates"]]
        self.assertNotIn("FORBIDDEN_TRIANGLE", codes)
        self.assertNotIn("FORBIDDEN_REGULAR_QUADRILATERAL", codes)
        self.assertNotIn("FORBIDDEN_SEVERE_CONCAVITY_OR_NECK", codes)
        row = report["faces"][0]
        self.assertEqual(row["frozen_corner_count_source"], "none")
        self.assertIsNone(row["frozen_semantic_corner_count"])


class ThroughSeamTests(unittest.TestCase):
    def test_a_seam_spanning_the_field_is_rejected(self):
        from shapely.geometry import LineString
        hexagon = _hexagon(side=300.0)
        first = _face("1" * 8 + "-0000-0000-0000-000000000001")
        second = _face("1" * 8 + "-0000-0000-0000-000000000002")
        first["boundary_uses"] = [
            {"reference_kind": "seam", "reference_id": "seam-long", "direction": 1}]
        second["boundary_uses"] = [
            {"reference_kind": "seam", "reference_id": "seam-long", "direction": -1}]
        report = analyse_quality(
            [first, second],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon), _polygon(hexagon)],
            seam_lines={"seam-long": LineString([(-900, 0), (900, 0)])},
        )
        codes = [item["code"] for item in report["failure_coordinates"]]
        self.assertIn("FORBIDDEN_THROUGH_SEAM", codes)

    def test_a_short_seam_is_not_rejected(self):
        from shapely.geometry import LineString
        hexagon = _hexagon(side=300.0)
        first = _face("2" * 8 + "-0000-0000-0000-000000000001")
        second = _face("2" * 8 + "-0000-0000-0000-000000000002")
        first["boundary_uses"] = [
            {"reference_kind": "seam", "reference_id": "seam-short", "direction": 1}]
        second["boundary_uses"] = [
            {"reference_kind": "seam", "reference_id": "seam-short", "direction": -1}]
        report = analyse_quality(
            [first, second],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon), _polygon(hexagon)],
            seam_lines={"seam-short": LineString([(0, 0), (50, 0)])},
        )
        codes = [item["code"] for item in report["failure_coordinates"]]
        self.assertNotIn("FORBIDDEN_THROUGH_SEAM", codes)


class ReportIntegrityTests(unittest.TestCase):
    def test_missing_face_geometry_is_rejected(self):
        with self.assertRaises(QualityReportError) as caught:
            analyse_quality([_face("3" * 8 + "-0000-0000-0000-000000000001")])
        self.assertEqual(caught.exception.code, "FACE_GEOMETRY_UNAVAILABLE")

    def test_face_count_mismatch_is_rejected(self):
        hexagon = _hexagon()
        with self.assertRaises(QualityReportError) as caught:
            analyse_quality(
                [_face("4" * 8 + "-0000-0000-0000-000000000001"),
                 _face("4" * 8 + "-0000-0000-0000-000000000002")],
                domain_polygon=_polygon(hexagon),
                face_polygons=[_polygon(hexagon)],
                seam_lines={},
            )
        self.assertEqual(caught.exception.code, "FACE_COUNT_MISMATCH")

    def test_the_report_is_digest_stable(self):
        hexagon = _hexagon()
        first = analyse_quality(
            [_face("5" * 8 + "-0000-0000-0000-000000000001")],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon)],
            seam_lines={},
        )
        second = analyse_quality(
            [_face("5" * 8 + "-0000-0000-0000-000000000001")],
            domain_polygon=_polygon(hexagon),
            face_polygons=[_polygon(hexagon)],
            seam_lines={},
        )
        self.assertEqual(first["report_digest_sha256"], second["report_digest_sha256"])

    def test_failure_entries_carry_coordinates_and_entity_ids(self):
        report = analyse_quality(
            [_face("6" * 8 + "-0000-0000-0000-000000000001", edges=6)],
            domain_polygon=_polygon(_hexagon(side=300.0)),
            face_polygons=[_polygon(_hexagon(side=300.0))],
            seam_lines={},
        )
        for item in report["failure_coordinates"]:
            self.assertIn("code", item)
            self.assertIn("message", item)
            self.assertIn("center_mm", item)
            self.assertIn("entity_ids", item)


if __name__ == "__main__":
    unittest.main(verbosity=2)
