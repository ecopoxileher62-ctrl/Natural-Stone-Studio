from copy import deepcopy
from pathlib import Path
import json
import unittest

from jsonschema import Draft202012Validator, FormatChecker

from g0_bridge import (
    G0BridgeError, MissingProvenanceError, audit_topology,
    build_g1_boundary, build_diagnostic_request, load_case,
    attach_synthetic_rectangle_provenance, build_g1_result, validate_g1_result_semantics,
)

ROOT = Path(__file__).resolve().parents[2]
G0 = ROOT / "development/records"
G1 = ROOT / "architecture/G1"


class G0BaselineBridgeTests(unittest.TestCase):
    def test_generated_request_uses_uuid_profile_id_and_strict_formats(self):
        geometry, report = load_case(
            G0 / "G0-LIVE-REGION/solved/arc/geometry.json",
            G0 / "G0-LIVE-REGION/solved/arc/report.json",
        )
        boundary = build_g1_boundary(geometry, report)
        request_schema = json.loads((G1 / "schemas/generation-request.schema.json").read_text(encoding="utf-8"))
        request_example = json.loads((G1 / "examples/generation-request.valid.json").read_text(encoding="utf-8"))
        request = build_diagnostic_request(boundary, geometry, request_example, request_schema)
        Draft202012Validator(request_schema, format_checker=FormatChecker()).validate(request)
        self.assertRegex(
            request["style"]["profile_id"],
            r"^[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
        )
        self.assertEqual(request["style"]["source_image_sha256"], geometry["style_sha"])
        self.assertNotEqual(request["style"]["profile_id"], geometry["style"])

    def test_120m2_g0_output_topology_is_reused_not_regenerated(self):
        geometry, report = load_case(
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json",
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json",
        )
        audit = audit_topology(geometry, report)
        self.assertEqual(audit["faces"], 761)
        self.assertEqual(audit["nodes"], 1524)
        self.assertEqual([x["legacy_id"] for x in audit["legacy_node_id_collisions"]], [760, 761])
        self.assertEqual(audit["shared_seams"], 2177)
        self.assertEqual(audit["four_way_nodes"], [])
        self.assertEqual(audit["source_ring_count"], 1)
        self.assertLessEqual(audit["coverage_delta_mm2"], 1e-3)
        self.assertLessEqual(audit["overlap_mm2"], 1e-3)
        self.assertLessEqual(audit["boundary_drift_mm"], 1e-6)
        self.assertLessEqual(audit["max_face_area_delta_mm2"], 0.1)

    def test_120m2_output_without_provenance_is_never_promoted(self):
        geometry, report = load_case(
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json",
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json",
        )
        with self.assertRaises(MissingProvenanceError):
            build_g1_boundary(geometry, report)

    def test_existing_native_curve_fixtures_map_to_g1_boundary_schema(self):
        schema = json.loads((G1 / "schemas/generation-request.schema.json").read_text(encoding="utf-8"))
        example = json.loads((G1 / "examples/generation-request.valid.json").read_text(encoding="utf-8"))
        for name in ("arc", "spline", "bulge", "hole"):
            with self.subTest(native_boundary=name):
                geometry, report = load_case(
                    G0 / f"G0-LIVE-REGION/solved/{name}/geometry.json",
                    G0 / f"G0-LIVE-REGION/solved/{name}/report.json",
                )
                boundary = build_g1_boundary(geometry, report)
                request = build_diagnostic_request(boundary, geometry, example, schema)
                self.assertTrue(request["parameters"]["diagnostic_only"])
                region = request["boundary"]["regions"][0]
                self.assertGreaterEqual(len(region["outer_ring"]), 4)
                self.assertEqual(
                    len(region["source_segment_mappings"]),
                    sum(len(e["owners"]) == 1 for e in geometry["edges"]),
                )
                self.assertEqual(
                    len({m["id"] for m in region["source_segment_mappings"]}),
                    len(region["source_segment_mappings"]),
                )
                self.assertEqual(
                    request["boundary"]["source_asset_sha256"],
                    geometry["input_sha256"],
                )
                self.assertTrue(boundary["_diagnostic_evidence"]["chord_error_value_is_upper_bound"])
                self.assertFalse(boundary["_diagnostic_evidence"]["native_curve_re_evaluation_performed"])
                if name == "hole":
                    self.assertEqual(len(region["holes"]), 1)
                else:
                    self.assertEqual(len(region["holes"]), 0)

    def test_archived_120m2_output_converts_to_g1_diagnostic_result(self):
        from jsonschema import Draft202012Validator, FormatChecker
        geometry, report = load_case(
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json",
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json",
        )
        fixture = ROOT / "research/g2_chatgpt/fixtures/A-120m2-synthetic-rectangle-boundary.json"
        mapped_geometry, mapped_report = attach_synthetic_rectangle_provenance(geometry, report, fixture)
        boundary = build_g1_boundary(mapped_geometry, mapped_report)
        request_schema = json.loads((G1 / "schemas/generation-request.schema.json").read_text(encoding="utf-8"))
        request_example = json.loads((G1 / "examples/generation-request.valid.json").read_text(encoding="utf-8"))
        profiles = json.loads((G0 / "G0-FIVE-JUNCTIONS/profiles.json").read_text(encoding="utf-8"))
        request = build_diagnostic_request(boundary, mapped_geometry, request_example, request_schema, style_sha256=profiles["A"]["sha256"])
        result_example = json.loads((G1 / "examples/generation-result.valid.json").read_text(encoding="utf-8"))
        result = build_g1_result(mapped_geometry, mapped_report, boundary, request, result_example)
        result_schema = json.loads((G1 / "schemas/generation-result.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(result_schema, format_checker=FormatChecker()).validate(result)
        self.assertEqual(result['engine']['version'], '0.2.1')
        semantic = validate_g1_result_semantics(result)
        self.assertEqual(semantic["faces"], 761)
        self.assertTrue(all(
            face["genuine_effective_edge_count"] == metrics["circular_edges"]
            for face, metrics in zip(result["geometry"]["faces"], mapped_report["stones"], strict=True)
        ))
        self.assertTrue(any(
            metrics["circular_edges"] != metrics["effective_edges"]
            for metrics in mapped_report["stones"]
        ))
        bad_report = deepcopy(mapped_report)
        for metrics in bad_report["stones"]:
            metrics.pop("circular_edges")
        with self.assertRaises(G0BridgeError):
            build_g1_result(mapped_geometry, bad_report, boundary, request, result_example)
        self.assertEqual(semantic["seams"], 2177)
        self.assertEqual(semantic["boundary_segments"], 107)
        self.assertEqual(semantic["nodes"], 1524)
        self.assertTrue(semantic["unique_seams_two_sided"])
        self.assertTrue(semantic["boundary_segments_single_owner"])
        self.assertEqual(result["qa"]["design"]["result"], "NOT VERIFIED")
        self.assertEqual(result["qa"]["fabrication"]["result"], "NOT VERIFIED")
        self.assertEqual(result["qa"]["delivery"]["result"], "NOT VERIFIED")
        self.assertEqual(result["diagnostics"]["metrics"]["source_provenance_mode"], "synthetic_diagnostic_fixture")
        self.assertEqual(result["input_binding"]["boundary_source_asset_sha256"], boundary["source_asset_sha256"])

    def test_missing_source_mapping_is_rejected_not_inferred(self):
        geometry, report = load_case(
            G0 / "G0-LIVE-REGION/solved/arc/geometry.json",
            G0 / "G0-LIVE-REGION/solved/arc/report.json",
        )
        changed = deepcopy(geometry)
        index = next(i for i, e in enumerate(changed["edges"]) if len(e["owners"]) == 1)
        changed["edges"][index].pop("source_interval")
        with self.assertRaises(MissingProvenanceError):
            build_g1_boundary(changed, report)

    def test_source_interval_gap_is_rejected(self):
        geometry, report = load_case(
            G0 / "G0-LIVE-REGION/solved/spline/geometry.json",
            G0 / "G0-LIVE-REGION/solved/spline/report.json",
        )
        changed = deepcopy(geometry)
        index = next(i for i, e in enumerate(changed["edges"]) if len(e["owners"]) == 1)
        changed["edges"][index]["source_interval"][1] += 0.001
        with self.assertRaises(G0BridgeError):
            build_g1_boundary(changed, report)

    def test_more_than_two_owners_is_rejected(self):
        geometry, report = load_case(
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json",
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json",
        )
        changed = deepcopy(geometry)
        changed["edges"][0]["owners"] = [0, 1, 2]
        with self.assertRaises(G0BridgeError):
            audit_topology(changed, report)


if __name__ == "__main__":
    unittest.main()
