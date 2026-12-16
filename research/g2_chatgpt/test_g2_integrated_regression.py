"""G2-06 integrated regression across the frozen G0 archive and G1 contract.

This suite deliberately reuses stored geometry/CAD only. It does not invoke
any generator, create paving, learn styles, or promote diagnostic evidence.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research" / "g2_chatgpt"))

from g0_bridge import (  # noqa: E402
    G0BridgeError,
    MissingProvenanceError,
    audit_topology,
    attach_synthetic_rectangle_provenance,
    build_diagnostic_request,
    build_g1_boundary,
    build_g1_result,
    load_case,
    validate_g1_result_semantics,
)
from native_curve_audit import audit_all  # noqa: E402
from recompute_edge_sensitivity import compute_report  # noqa: E402
from fabrication_binding import (  # noqa: E402
    FabricationBindingError,
    assess_fabrication_request,
    make_request_envelope,
    make_result_envelope,
    validate_fabrication_gate_binding,
    validate_generation_fabrication_binding,
    verify_envelope_pair,
)

G0 = ROOT / "development" / "records"
G1 = ROOT / "architecture" / "G1"
FIXTURE = ROOT / "research/g2_chatgpt/fixtures/A-120m2-synthetic-rectangle-boundary.json"


class G206IntegratedRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geometry, cls.report = load_case(
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json",
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json",
        )
        cls.topology = audit_topology(cls.geometry, cls.report)
        cls.curves = audit_all()
        cls.precision = compute_report()

    def test_frozen_g0_120m2_topology_remains_identical_and_complete(self):
        self.assertEqual(self.topology["faces"], 761)
        self.assertEqual(self.topology["shared_seams"], 2177)
        self.assertEqual(self.topology["nodes"], 1524)
        self.assertEqual(self.topology["four_way_nodes"], [])
        self.assertLessEqual(self.topology["coverage_delta_mm2"], 1e-3)
        self.assertLessEqual(self.topology["overlap_mm2"], 1e-3)
        self.assertLessEqual(self.topology["boundary_drift_mm"], 1e-6)
        self.assertLessEqual(self.topology["max_face_area_delta_mm2"], 0.1)

    def test_original_cad_provenance_is_required_and_never_fabricated(self):
        with self.assertRaises(MissingProvenanceError):
            build_g1_boundary(self.geometry, self.report)

    def test_g1_diagnostic_conversion_preserves_topology_and_nonproduction_gates(self):
        mapped_geometry, mapped_report = attach_synthetic_rectangle_provenance(
            self.geometry, self.report, FIXTURE
        )
        boundary = build_g1_boundary(mapped_geometry, mapped_report)
        request_schema = json.loads(
            (G1 / "schemas/generation-request.schema.json").read_text(encoding="utf-8")
        )
        request_example = json.loads(
            (G1 / "examples/generation-request.valid.json").read_text(encoding="utf-8")
        )
        profiles = json.loads(
            (G0 / "G0-FIVE-JUNCTIONS/profiles.json").read_text(encoding="utf-8")
        )
        request = build_diagnostic_request(
            boundary, mapped_geometry, request_example, request_schema,
            style_sha256=profiles["A"]["sha256"],
        )
        result_example = json.loads(
            (G1 / "examples/generation-result.valid.json").read_text(encoding="utf-8")
        )
        result = build_g1_result(
            mapped_geometry, mapped_report, boundary, request, result_example
        )
        result_schema = json.loads(
            (G1 / "schemas/generation-result.schema.json").read_text(encoding="utf-8")
        )
        from jsonschema import Draft202012Validator
        Draft202012Validator(result_schema).validate(result)
        semantic = validate_g1_result_semantics(result)
        self.assertEqual(
            (semantic["faces"], semantic["seams"], semantic["boundary_segments"], semantic["nodes"]),
            (761, 2177, 107, 1524),
        )
        self.assertTrue(semantic["unique_seams_two_sided"])
        self.assertTrue(semantic["boundary_segments_single_owner"])
        self.assertEqual(result["qa"]["design"]["result"], "NOT VERIFIED")
        self.assertEqual(result["qa"]["fabrication"]["result"], "NOT VERIFIED")
        self.assertEqual(result["qa"]["delivery"]["result"], "NOT VERIFIED")
        self.assertEqual(
            result["diagnostics"]["metrics"]["source_provenance_mode"],
            "synthetic_diagnostic_fixture",
        )

    def test_native_cad_source_hashes_and_intervals_remain_valid(self):
        self.assertEqual(self.curves["case_count"], 4)
        self.assertTrue(self.curves["all_source_hashes_match"])
        self.assertTrue(self.curves["all_source_intervals_covered"])
        self.assertLessEqual(self.curves["max_chord_error_mm"], 0.01 + 1e-9)
        self.assertFalse(self.curves["production_released"])

    def test_precision_candidate_remains_unapproved_and_hard_gate_is_unchanged(self):
        policy = json.loads(
            (ROOT / "research/g2_chatgpt/precision-candidate-evidence.json").read_text(encoding="utf-8")
        )
        self.assertEqual(policy["status"], "candidate_not_approved")
        self.assertFalse(policy["production_approved"])
        self.assertEqual(policy["hard_gate"]["effective_edge_count_minimum"], 5)
        self.assertEqual(policy["hard_gate"]["effective_edge_count_maximum"], 8)
        self.assertEqual(self.precision["candidate_grid"]["policy_count"], 12)
        self.assertEqual(len(self.precision["results"]), 12)

    def test_fabrication_inputs_are_bound_but_vendor_and_runtime_stay_unverified(self):
        # Synthetic fixture is deliberately useful for positive contract checks,
        # but must never be treated as a real supplier source or production result.
        stock = {
            "stock_id": "SYNTHETIC-01", "vendor": "Synthetic vendor",
            "specification_code": "SYNTHETIC-ONLY", "length_mm": 1200,
            "width_mm": 600, "height_mm": 300, "usable_length_mm": 1170,
            "usable_width_mm": 570, "usable_height_mm": 280,
            "quantity_available": 10, "kerf_mm": 5, "allowance_mm": 10,
            "finished_thickness_mm": 30, "process": "saw_cut",
            "cutting_directions": ["x", "y"], "allow_rotation": True,
            "allow_mirror": False,
        }
        fabrication = {
            "spec_revision": 1, "process_policy_version": "synthetic-fixture-only",
            "stock_specs": [stock],
            "stone_limits": {
                "maximum_area_mm2": 700000, "maximum_length_mm": 1100,
                "maximum_width_mm": 550, "minimum_effective_width_mm": 180,
            },
        }
        assessed = assess_fabrication_request(fabrication)
        self.assertEqual(assessed["input_completeness_status"], "NOT VERIFIED")
        self.assertEqual(assessed["vendor_data_status"], "NOT VERIFIED")

    def test_request_result_binding_rejects_tamper_and_noncompleted_terminal(self):
        request = make_request_envelope(
            "validate_fabrication", {"schema_version": "1.0"}, "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        )
        # Envelope-level checks are independent of the operation payload schema.
        result = make_result_envelope(request, {"schema_version": "1.0"})
        bound = verify_envelope_pair(request, result, registered_request_sha256=request["request_sha256"])
        self.assertEqual(bound["request_sha256"], request["request_sha256"])
        changed = deepcopy(request)
        changed["payload"]["schema_version"] = "tampered"
        with self.assertRaises(FabricationBindingError):
            verify_envelope_pair(changed, result)
        failed = deepcopy(result)
        failed["status"] = "failed"
        with self.assertRaises(FabricationBindingError):
            verify_envelope_pair(request, failed)


    def test_generation_request_hash_binds_stock_and_stone_limits(self):
        request_payload = json.loads(
            (G1 / "examples/generation-request.valid.json").read_text(encoding="utf-8")
        )
        result_payload = json.loads(
            (G1 / "examples/generation-result.valid.json").read_text(encoding="utf-8")
        )
        request = make_request_envelope(
            "generate", request_payload, "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
        )
        result_payload["input_binding"]["request_sha256"] = request["request_sha256"]
        result = make_result_envelope(request, result_payload)
        binding = validate_generation_fabrication_binding(
            request, result, registered_request_sha256=request["request_sha256"]
        )
        self.assertEqual(binding["request_sha256"], request["request_sha256"])
        self.assertEqual(binding["fabrication_spec_revision"], request_payload["fabrication"]["spec_revision"])
        self.assertEqual(binding["production_fabrication_status"], "NOT VERIFIED")
        self.assertEqual(binding["assessment"]["input_completeness_status"], "NOT VERIFIED")

        tampered = deepcopy(request)
        tampered["payload"]["fabrication"]["stock_specs"][0]["length_mm"] += 1
        with self.assertRaises(FabricationBindingError):
            validate_generation_fabrication_binding(tampered, result)

    def test_fabrication_gate_revision_and_vendor_gate_fail_closed(self):
        geometry_ref = {
            "project_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "project_revision": 1,
            "geometry_revision": 2,
            "geometry_sha256": "a" * 64,
            "coordinate_frame": "project-local-xy",
            "run_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
            "boundary_revision": 1,
        }
        face_id = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
        request_payload = {
            "schema_version": "1.0",
            "geometry": geometry_ref,
            "fabrication_spec_revision": 7,
            "piece_fit_report_ids": [face_id],
            "three_d_cut_report_ids": [face_id],
            "nesting_report_ids": [face_id],
            "required_subchecks": [
                "piece_fit_2d", "thickness_and_3d_cut", "batch_nesting",
                "stock_quantity", "vendor_data_completeness",
            ],
        }
        request = make_request_envelope(
            "validate_fabrication", request_payload,
            "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
        )
        gate = {
            "result": "NOT VERIFIED", "rule_version": "g2-06-fixture-1",
            "issues": [], "metrics": {},
        }
        result_payload = {
            "schema_version": "1.0",
            "geometry": geometry_ref,
            "fabrication_spec_revision": 7,
            "piece_fit_gate": deepcopy(gate),
            "three_d_cut_gate": deepcopy(gate),
            "batch_nesting_gate": deepcopy(gate),
            "overall_gate": deepcopy(gate),
            "issues": [],
        }
        result = make_result_envelope(request, result_payload)
        bound = validate_fabrication_gate_binding(
            request, result,
            vendor_data_status="NOT VERIFIED",
            expected_fabrication_spec_revision=7,
        )
        self.assertEqual(bound["overall_gate"], "NOT VERIFIED")
        self.assertEqual(bound["production_fabrication_status"], "NOT VERIFIED")
        with self.assertRaises(FabricationBindingError):
            validate_fabrication_gate_binding(
                request, result,
                vendor_data_status="NOT VERIFIED",
                expected_fabrication_spec_revision=8,
            )

        false_pass = deepcopy(result)
        for key in ("piece_fit_gate", "three_d_cut_gate", "batch_nesting_gate", "overall_gate"):
            false_pass["payload"][key]["result"] = "PASS"
        with self.assertRaises(FabricationBindingError):
            validate_fabrication_gate_binding(
                request, false_pass, vendor_data_status="NOT VERIFIED",
                expected_fabrication_spec_revision=7,
            )

    def test_candidate_or_diagnostic_fabrication_pass_cannot_be_promoted(self):
        request_payload = json.loads(
            (G1 / "examples/generation-request.valid.json").read_text(encoding="utf-8")
        )
        result_payload = json.loads(
            (G1 / "examples/generation-result.valid.json").read_text(encoding="utf-8")
        )
        request_payload["parameters"]["diagnostic_only"] = True
        request = make_request_envelope(
            "generate", request_payload, "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
        )
        result_payload["input_binding"]["request_sha256"] = request["request_sha256"]
        result_payload["qa"]["fabrication"]["result"] = "PASS"
        result = make_result_envelope(request, result_payload)
        with self.assertRaises(FabricationBindingError):
            validate_generation_fabrication_binding(request, result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
