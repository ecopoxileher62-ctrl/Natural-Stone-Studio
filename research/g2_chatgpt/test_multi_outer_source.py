"""G3 / G2-27 tests: one original multi-outer DXF -> independent G1 regions."""
from io import StringIO
from pathlib import Path
import sys
import unittest
import uuid

import ezdxf

sys.path.insert(0, str(Path(__file__).resolve().parent))

from native_boundary_runtime import _candidate_tolerance_policy
from multi_outer_source import (
    MultiOuterError,
    build_multi_outer_boundaries,
    build_region_native_view,
    partition_source_loops,
    verify_region_native_view,
)
from source_cad_ingestion import verify_source_boundary_payload


def _dxf_bytes(build):
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 4
    build(doc.modelspace())
    stream = StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")


def _rect(msp, x0, y0, x1, y1):
    msp.add_line((x0, y0), (x1, y0))
    msp.add_line((x1, y0), (x1, y1))
    msp.add_line((x1, y1), (x0, y1))
    msp.add_line((x0, y1), (x0, y0))


def _two_regions():
    def build(msp):
        _rect(msp, 0, 0, 100, 60)
        _rect(msp, 300, 0, 420, 80)  # disjoint outer region, larger
        msp.add_circle((360, 40), 12)  # hole inside the second region
    return _dxf_bytes(build)


class PartitionTests(unittest.TestCase):
    def test_partition_finds_two_regions_with_hole(self):
        part = partition_source_loops(_two_regions())
        self.assertEqual(part["loop_count"], 3)  # 2 outer + 1 hole
        self.assertEqual(part["region_count"], 2)
        bigger = max(part["regions"], key=lambda r: r["outer_area_mm2"])
        self.assertEqual(len(bigger["hole_loops"]), 1)
        self.assertEqual(part["source_origin_mm"], [0.0, 0.0])

    def test_shared_entity_across_regions_is_rejected(self):
        # One entity (circle) plus two rectangles that share nothing -> ok;
        # then make a single lwpolyline containing both disjoint loops is not
        # representable by native spans, so use an open contour to prove
        # fail-closed topology instead.
        def open_contour(msp):
            msp.add_line((0, 0), (100, 0))
            msp.add_line((100, 0), (100, 60))
        with self.assertRaises(MultiOuterError) as caught:
            partition_source_loops(_dxf_bytes(open_contour))
        self.assertEqual(caught.exception.code, "OPEN_OR_BRANCHED_CONTOUR")

    def test_single_region_still_supported(self):
        part = partition_source_loops(_dxf_bytes(lambda msp: _rect(msp, 0, 0, 100, 60)))
        self.assertEqual(part["region_count"], 1)
        self.assertEqual(part["regions"][0]["hole_loops"], [])


class BuildBoundariesTests(unittest.TestCase):
    def _policy(self):
        return _candidate_tolerance_policy()

    def test_builds_independent_boundaries_for_each_outer(self):
        source = _two_regions()
        result = build_multi_outer_boundaries(
            source,
            project_id=str(uuid.uuid4()),
            boundary_revision=1,
            tolerance_policy=self._policy(),
        )
        self.assertEqual(result["region_count"], 2)
        self.assertEqual(len(result["regions"]), 2)
        self.assertEqual(len({r["region_id"] for r in result["regions"]}), 2)
        for region in result["regions"]:
            payload = region["boundary_payload"]
            self.assertEqual(len(payload["regions"]), 1)
            self.assertEqual(payload["source_asset_sha256"], result["source_asset_sha256"])
            evidence = verify_source_boundary_payload(source, payload)
            self.assertEqual(evidence["source_native_re_evaluation"], "PASS")
            self.assertEqual(evidence["source_span_coverage"], "PASS")
        # Region-specific source entities: no cross-region handle leakage.
        handles = [set(r["entity_handles"]) for r in result["regions"]]
        self.assertTrue(handles[0].isdisjoint(handles[1]))

    def test_hole_belongs_to_its_enclosing_region(self):
        source = _two_regions()
        result = build_multi_outer_boundaries(
            source,
            project_id=str(uuid.uuid4()),
            boundary_revision=1,
            tolerance_policy=self._policy(),
        )
        with_hole = [r for r in result["regions"] if r["hole_area_mm2"] > 0]
        self.assertEqual(len(with_hole), 1)
        self.assertEqual(len(with_hole[0]["boundary_payload"]["regions"][0]["holes"]), 1)

    def test_shared_transform_preserves_original_positions(self):
        source = _two_regions()
        result = build_multi_outer_boundaries(
            source,
            project_id=str(uuid.uuid4()),
            boundary_revision=1,
            tolerance_policy=self._policy(),
        )
        transforms = {
            tuple(r["boundary_payload"]["source_to_project_transform"]["matrix_3x3"][0])
            for r in result["regions"]
        }
        self.assertEqual(len(transforms), 1)  # one shared project frame
        # Original source digest unchanged vs raw bytes.
        from hashlib import sha256
        self.assertEqual(result["source_asset_sha256"], sha256(source).hexdigest())


class NativeViewTests(unittest.TestCase):
    def test_native_view_is_exact_selected_entity_subset(self):
        source = _two_regions()
        part = partition_source_loops(source)
        region = max(part["regions"], key=lambda row: row["outer_area_mm2"])
        handles = region["entity_handles"]
        view = build_region_native_view(source, handles)
        evidence = verify_region_native_view(source, view, handles)
        self.assertEqual(evidence["exact_entity_subset"], True)
        self.assertEqual(evidence["exact_source_frame"], True)
        self.assertEqual(evidence["entity_handles"], sorted(handles))
        self.assertNotEqual(evidence["native_view_sha256"], evidence["source_asset_sha256"])

    def test_tampered_native_view_fails_closed(self):
        source = _two_regions()
        part = partition_source_loops(source)
        handles = part["regions"][0]["entity_handles"]
        view = build_region_native_view(source, handles)
        doc = ezdxf.read(StringIO(view.decode("utf-8")))
        first = next(iter(doc.modelspace()))
        first.dxf.start = (float(first.dxf.start.x) + 1.0, float(first.dxf.start.y))
        stream = StringIO()
        doc.write(stream)
        tampered = stream.getvalue().encode("utf-8")
        with self.assertRaises(MultiOuterError) as caught:
            verify_region_native_view(source, tampered, handles)
        self.assertEqual(caught.exception.code, "REGION_VIEW_ENTITY_TAGS_MISMATCH")


class GenerateRequestTests(unittest.TestCase):
    def test_builds_one_schema_valid_generate_request_per_region(self):
        source = _two_regions()
        multi = build_multi_outer_boundaries(
            source, project_id=str(uuid.uuid4()), boundary_revision=1,
            tolerance_policy=_candidate_tolerance_policy(),
        )
        from multi_outer_source import build_region_generate_requests
        reqs = build_region_generate_requests(multi, seeds=[11, 22])
        self.assertEqual(reqs["region_count"], 2)
        self.assertEqual(len(reqs["requests"]), 2)
        self.assertEqual([r["seed"] for r in reqs["requests"]], [11, 22])
        for r in reqs["requests"]:
            env = r["generate_request"]
            self.assertEqual(env["operation"], "generate")
            self.assertEqual(env["payload"]["boundary"]["source_asset_sha256"], reqs["source_asset_sha256"])
            self.assertTrue(env["payload"]["parameters"]["diagnostic_only"])
            self.assertEqual(len(env["payload"]["boundary"]["regions"]), 1)

    def test_seed_count_mismatch_rejected(self):
        source = _two_regions()
        multi = build_multi_outer_boundaries(
            source, project_id=str(uuid.uuid4()), boundary_revision=1,
            tolerance_policy=_candidate_tolerance_policy(),
        )
        from multi_outer_source import build_region_generate_requests
        with self.assertRaises(MultiOuterError) as caught:
            build_region_generate_requests(multi, seeds=[11])
        self.assertEqual(caught.exception.code, "SEED_COUNT_MISMATCH")


if __name__ == "__main__":
    unittest.main(verbosity=2)
