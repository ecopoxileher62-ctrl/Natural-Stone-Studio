from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import tempfile
import unittest

from vendor_asset_resolver import NSSAssetResolver
from fabrication_binding import (
    FabricationBindingError,
    assess_fabrication_request,
    g1_fabrication_schema_gaps,
    make_request_envelope,
    make_result_envelope,
    validate_3d_cut_binding,
    validate_fabrication_gate_binding,
    validate_generation_fabrication_binding,
    validate_nest_batch_binding,
    validate_piece_fit_binding,
)

ROOT = Path(__file__).resolve().parents[2]
G1 = ROOT / "architecture" / "G1"
FIXTURE_SHA = "a" * 64
PROJECT = {
    "project_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    "project_revision": 1,
    "geometry_revision": 2,
    "geometry_sha256": FIXTURE_SHA,
    "coordinate_frame": "project-local-xy",
    "run_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
    "boundary_revision": 1,
}
FACE = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def complete_stock(stock_id="STOCK-01"):
    return {
        "stock_id": stock_id,
        "vendor": "Synthetic test vendor",
        "specification_code": "SYNTHETIC-TEST-1200",
        "length_mm": 1200,
        "width_mm": 600,
        "height_mm": 30,
        "usable_length_mm": 1170,
        "usable_width_mm": 570,
        "usable_height_mm": 28,
        "quantity_available": 10,
        "kerf_mm": 5,
        "allowance_mm": 10,
        "finished_thickness_mm": 20,
        "process": "saw_cut",
        "cutting_directions": ["x", "y"],
        "allow_rotation": True,
        "allow_mirror": False,
    }


SYNTHETIC_VENDOR_DOCUMENT = b"%PDF-1.4\\n% NSS synthetic vendor evidence fixture only\\n%%EOF\\n"


def complete_vendor_evidence(stock):
    return {
        "verification_status": "verified",
        "source_document_sha256": sha256(SYNTHETIC_VENDOR_DOCUMENT).hexdigest(),
        "evidence_uri": "nss-asset://g2-13e-test/vendor-spec.pdf",
        "vendor": stock["vendor"],
        "specification_code": stock["specification_code"],
        "verified_by": "synthetic-test-only",
        "verified_at": "2026-12-16T00:00:00Z",
    }


def complete_fabrication():
    stock = complete_stock()
    return {
        "spec_revision": 7,
        "process_policy_version": "test-policy-1",
        "stock_specs": [stock],
        "stone_limits": {
            "maximum_area_mm2": 700000,
            "maximum_length_mm": 1100,
            "maximum_width_mm": 550,
            "minimum_effective_width_mm": 180,
            "minimum_neck_width_mm": 150,
            "maximum_aspect_ratio": 2.6,
        },
    }


def operation_request(operation, payload, request_id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"):
    return make_request_envelope(operation, payload, request_id)


def test_geometry():
    return deepcopy(PROJECT)


class G205FabricationInputTests(unittest.TestCase):
    def test_complete_multicondition_spec_preserves_all_stone_limits(self):
        fabrication = complete_fabrication()
        evidence = {"STOCK-01": complete_vendor_evidence(fabrication["stock_specs"][0])}
        result = assess_fabrication_request(
            fabrication,
            vendor_evidence_by_stock=evidence,
            vendor_document_bytes_by_stock={"STOCK-01": SYNTHETIC_VENDOR_DOCUMENT},
        )
        self.assertEqual(result["input_completeness_status"], "PASS")
        self.assertEqual(result["vendor_data_status"], "PASS")
        self.assertEqual(result["stone_limits_status"], "PASS")
        self.assertEqual(result["stone_limits"]["maximum_area_mm2"], 700000)
        self.assertEqual(result["stone_limits"]["maximum_length_mm"], 1100)
        self.assertEqual(result["stone_limits"]["maximum_width_mm"], 550)
        self.assertEqual(result["stone_limits"]["minimum_effective_width_mm"], 180)
        self.assertEqual(result["stone_limits"]["minimum_neck_width_mm"], 150)

    def test_manifest_pinned_asset_resolver_supplies_exact_vendor_document_bytes(self):
        fabrication = complete_fabrication()
        stock = fabrication["stock_specs"][0]
        evidence = {"STOCK-01": complete_vendor_evidence(stock)}
        with tempfile.TemporaryDirectory(prefix="nss-vendor-assets-") as temporary:
            root = Path(temporary)
            asset_path = root / "vendor" / "spec.pdf"
            asset_path.parent.mkdir(parents=True)
            asset_path.write_bytes(SYNTHETIC_VENDOR_DOCUMENT)
            manifest = {
                "schema_version": "1.0",
                "assets": [{
                    "uri": evidence["STOCK-01"]["evidence_uri"],
                    "relative_path": "vendor/spec.pdf",
                    "sha256": sha256(SYNTHETIC_VENDOR_DOCUMENT).hexdigest(),
                    "media_type": "application/pdf",
                    "asset_kind": "supplier_stock_specification",
                }],
            }
            manifest_bytes = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
            (root / "asset-manifest.json").write_bytes(manifest_bytes)
            resolver = NSSAssetResolver(
                root,
                expected_manifest_sha256=sha256(manifest_bytes).hexdigest(),
            )
            result = assess_fabrication_request(
                fabrication,
                vendor_evidence_by_stock=evidence,
                vendor_asset_resolver=resolver,
            )
        self.assertEqual(result["vendor_data_status"], "PASS")
        self.assertEqual(result["input_completeness_status"], "PASS")
        self.assertEqual(
            result["stock_assessments"][0]["vendor_source_document_sha256"],
            evidence["STOCK-01"]["source_document_sha256"],
        )

    def test_manifest_resolver_failure_is_visible_and_never_promoted(self):
        fabrication = complete_fabrication()
        stock = fabrication["stock_specs"][0]
        evidence = {"STOCK-01": complete_vendor_evidence(stock)}
        with tempfile.TemporaryDirectory(prefix="nss-vendor-assets-") as temporary:
            root = Path(temporary)
            asset_path = root / "vendor" / "spec.pdf"
            asset_path.parent.mkdir(parents=True)
            asset_path.write_bytes(SYNTHETIC_VENDOR_DOCUMENT + b"changed")
            manifest = {
                "schema_version": "1.0",
                "assets": [{
                    "uri": evidence["STOCK-01"]["evidence_uri"],
                    "relative_path": "vendor/spec.pdf",
                    "sha256": sha256(SYNTHETIC_VENDOR_DOCUMENT).hexdigest(),
                    "media_type": "application/pdf",
                    "asset_kind": "supplier_stock_specification",
                }],
            }
            manifest_bytes = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
            (root / "asset-manifest.json").write_bytes(manifest_bytes)
            resolver = NSSAssetResolver(
                root,
                expected_manifest_sha256=sha256(manifest_bytes).hexdigest(),
            )
            result = assess_fabrication_request(
                fabrication,
                vendor_evidence_by_stock=evidence,
                vendor_asset_resolver=resolver,
            )
        self.assertEqual(result["vendor_data_status"], "NOT VERIFIED")
        self.assertEqual(result["input_completeness_status"], "NOT VERIFIED")
        self.assertIn("STOCK-01:vendor_source_asset_resolution_failed", result["missing_fields"])
        self.assertEqual(
            result["stock_assessments"][0]["vendor_asset_resolution_error"],
            "ASSET_HASH_MISMATCH",
        )

    def test_raw_bytes_and_asset_resolver_cannot_be_mixed(self):
        fabrication = complete_fabrication()
        evidence = {"STOCK-01": complete_vendor_evidence(fabrication["stock_specs"][0])}
        with self.assertRaises(FabricationBindingError):
            assess_fabrication_request(
                fabrication,
                vendor_evidence_by_stock=evidence,
                vendor_document_bytes_by_stock={"STOCK-01": SYNTHETIC_VENDOR_DOCUMENT},
                vendor_asset_resolver=object(),
            )

    def test_vendor_metadata_without_original_document_bytes_never_passes(self):
        fabrication = complete_fabrication()
        evidence = {"STOCK-01": complete_vendor_evidence(fabrication["stock_specs"][0])}
        result = assess_fabrication_request(fabrication, vendor_evidence_by_stock=evidence)
        self.assertEqual(result["vendor_data_status"], "NOT VERIFIED")
        self.assertEqual(result["input_completeness_status"], "NOT VERIFIED")
        self.assertIn("STOCK-01:vendor_source_document_bytes", result["missing_fields"])

    def test_vendor_document_bytes_must_match_declared_sha256(self):
        fabrication = complete_fabrication()
        evidence = {"STOCK-01": complete_vendor_evidence(fabrication["stock_specs"][0])}
        result = assess_fabrication_request(
            fabrication,
            vendor_evidence_by_stock=evidence,
            vendor_document_bytes_by_stock={"STOCK-01": SYNTHETIC_VENDOR_DOCUMENT + b"tampered"},
        )
        self.assertEqual(result["vendor_data_status"], "NOT VERIFIED")
        self.assertIn("STOCK-01:vendor_source_document_hash_mismatch", result["missing_fields"])

    def test_missing_vendor_document_is_not_verified_even_if_vendor_name_exists(self):
        result = assess_fabrication_request(complete_fabrication())
        self.assertEqual(result["vendor_data_status"], "NOT VERIFIED")
        self.assertEqual(result["input_completeness_status"], "NOT VERIFIED")
        self.assertIn("STOCK-01:vendor_source_evidence", result["missing_fields"])

    def test_vendor_evidence_cannot_verify_missing_vendor_identity(self):
        fabrication = complete_fabrication()
        stock = fabrication["stock_specs"][0]
        stock["vendor"] = None
        evidence = {"STOCK-01": complete_vendor_evidence(stock)}
        result = assess_fabrication_request(
            fabrication,
            vendor_evidence_by_stock=evidence,
            vendor_document_bytes_by_stock={"STOCK-01": SYNTHETIC_VENDOR_DOCUMENT},
        )
        self.assertEqual(result["vendor_data_status"], "NOT VERIFIED")
        self.assertEqual(result["input_completeness_status"], "NOT VERIFIED")

    def test_explicit_usable_dimensions_are_not_reduced_twice(self):
        fabrication = complete_fabrication()
        stock = fabrication["stock_specs"][0]
        stock["usable_length_mm"] = 1180
        stock["usable_width_mm"] = 580
        row = assess_fabrication_request(fabrication)["stock_assessments"][0]
        self.assertEqual(row["usable_dimensions_2d_mm"], [1180.0, 580.0])
        self.assertEqual(row["usable_dimensions_source"], "vendor_explicit")

    def test_process_policy_version_is_required_for_complete_input(self):
        fabrication = complete_fabrication()
        fabrication["process_policy_version"] = None
        result = assess_fabrication_request(fabrication)
        self.assertEqual(result["input_completeness_status"], "NOT VERIFIED")
        self.assertIn("process_policy_version", result["missing_fields"])

    def test_missing_core_stone_limit_is_not_verified(self):
        fabrication = complete_fabrication()
        fabrication["stone_limits"]["minimum_effective_width_mm"] = None
        result = assess_fabrication_request(fabrication)
        self.assertEqual(result["stone_limits_status"], "NOT VERIFIED")
        self.assertIn("minimum_effective_width_mm", result["missing_fields"])

    def test_nonpositive_core_stone_limit_is_fail(self):
        fabrication = complete_fabrication()
        fabrication["stone_limits"]["maximum_area_mm2"] = 0
        result = assess_fabrication_request(fabrication)
        self.assertEqual(result["stone_limits_status"], "FAIL")
        self.assertEqual(result["input_completeness_status"], "FAIL")
        self.assertIn("stone_limits:maximum_area_mm2", result["failures"])

    def test_usable_dimensions_must_not_exceed_gross_dimensions(self):
        fabrication = complete_fabrication()
        fabrication["stock_specs"][0]["usable_length_mm"] = 1201
        result = assess_fabrication_request(fabrication)
        self.assertEqual(result["input_completeness_status"], "FAIL")
        self.assertIn("usable_dimensions_exceed_gross_stock", result["failures"][0])

    def test_legacy_per_side_formula_is_candidate_not_vendor_verified(self):
        fabrication = complete_fabrication()
        stock = fabrication["stock_specs"][0]
        stock["usable_length_mm"] = None
        stock["usable_width_mm"] = None
        result = assess_fabrication_request(fabrication)
        row = result["stock_assessments"][0]
        self.assertEqual(row["usable_dimensions_mm"] if "usable_dimensions_mm" in row else row["usable_dimensions_2d_mm"], [1170.0, 570.0])
        self.assertEqual(row["usable_dimensions_source"], "legacy_per_side_formula_candidate")
        self.assertEqual(result["input_completeness_status"], "NOT VERIFIED")
        self.assertIn("STOCK-01:vendor_confirmed_usable_dimensions", result["missing_fields"])

    def test_zero_inventory_is_fail_not_pass(self):
        fabrication = complete_fabrication()
        fabrication["stock_specs"][0]["quantity_available"] = 0
        result = assess_fabrication_request(fabrication)
        self.assertEqual(result["input_completeness_status"], "FAIL")
        self.assertIn("no_stock_available", result["failures"][0])

    def test_duplicate_stock_ids_rejected(self):
        fabrication = complete_fabrication()
        fabrication["stock_specs"].append(deepcopy(fabrication["stock_specs"][0]))
        with self.assertRaises(FabricationBindingError):
            assess_fabrication_request(fabrication)

    def test_generation_and_operation_stock_schemas_have_known_gap(self):
        gaps = g1_fabrication_schema_gaps()
        self.assertIn("usable_outline", gaps["operation_stock_spec_only_fields_missing_from_generation"])
        self.assertFalse(gaps["generation_result_input_binding_has_fabrication_revision_field"])
        self.assertFalse(gaps["validate_fabrication_result_has_vendor_data_gate"])


class G205GenerationBindingTests(unittest.TestCase):
    def setUp(self):
        self.request_payload = load_json(G1 / "examples/generation-request.valid.json")
        self.result_payload = load_json(G1 / "examples/generation-result.valid.json")

    def make_pair(self):
        request = operation_request("generate", self.request_payload)
        self.result_payload["input_binding"]["request_sha256"] = request["request_sha256"]
        result = make_result_envelope(request, self.result_payload)
        return request, result

    def test_generation_hash_echo_binds_complete_fabrication_payload(self):
        request, result = self.make_pair()
        bound = validate_generation_fabrication_binding(request, result)
        self.assertEqual(bound["request_sha256"], request["request_sha256"])
        self.assertEqual(bound["fabrication_spec_revision"], 1)
        self.assertEqual(bound["production_fabrication_status"], "NOT VERIFIED")
        self.assertEqual(bound["input_completeness_status"], "NOT VERIFIED")

    def test_tampered_stock_value_after_hash_is_rejected(self):
        request, result = self.make_pair()
        request["payload"]["fabrication"]["stock_specs"][0]["length_mm"] = 2401
        with self.assertRaises(FabricationBindingError):
            validate_generation_fabrication_binding(request, result)

    def test_resigned_tamper_is_rejected_against_registered_request_hash(self):
        from fabrication_binding import jcs_sha256
        request, result = self.make_pair()
        registered = request["request_sha256"]
        request["payload"]["fabrication"]["stock_specs"][0]["length_mm"] = 2401
        unsigned = {k: v for k, v in request.items() if k != "request_sha256"}
        request["request_sha256"] = jcs_sha256(unsigned)
        result["request_sha256"] = request["request_sha256"]
        result["payload"]["input_binding"]["request_sha256"] = request["request_sha256"]
        with self.assertRaises(FabricationBindingError):
            validate_generation_fabrication_binding(
                request, result, registered_request_sha256=registered
            )

    def test_result_hash_echo_mismatch_is_rejected(self):
        request, result = self.make_pair()
        result["payload"]["input_binding"]["request_sha256"] = "c" * 64
        with self.assertRaises(FabricationBindingError):
            validate_generation_fabrication_binding(request, result)

    def test_fabrication_pass_with_missing_vendor_evidence_is_rejected(self):
        request, result = self.make_pair()
        result["payload"]["qa"]["fabrication"]["result"] = "PASS"
        with self.assertRaises(FabricationBindingError):
            validate_generation_fabrication_binding(request, result)


class G205PieceFitBindingTests(unittest.TestCase):
    def make_pair(self, *, status="PASS"):
        stock = complete_stock()
        request_payload = {
            "schema_version": "1.0", "geometry": test_geometry(), "face_id": FACE,
            "stock_specs": [{**stock, "usable_outline": None}],
            "cutting_policy": {
                "kerf_mm": 5, "allowance_mm": 10, "allow_rotation": True,
                "allow_mirror": False, "minimum_effective_width_mm": 180,
                "minimum_neck_width_mm": None,
            },
        }
        request = operation_request("evaluate_piece_fit", request_payload)
        result_payload = {
            "schema_version": "1.0", "geometry": test_geometry(), "face_id": FACE,
            "overall_status": status,
            "stock_evaluations": [{
                "stock_id": "STOCK-01", "status": status,
                "fit_method": "actual_polygon_containment" if status == "PASS" else "not_evaluated",
                "rotations_tested": [0, 90],
                "placement": {"x_mm": 0, "y_mm": 0, "rotation_deg": 0, "mirrored": False} if status == "PASS" else None,
                "effective_width_mm": 200 if status == "PASS" else None,
                "issues": [],
            }],
            "best_fit_stock_id": "STOCK-01" if status == "PASS" else None,
            "issues": [],
        }
        return request, make_result_envelope(request, result_payload)

    def test_valid_piece_fit_binding(self):
        request, result = self.make_pair()
        bound = validate_piece_fit_binding(request, result)
        self.assertEqual(bound["piece_fit_status"], "PASS")
        self.assertEqual(bound["stock_ids"], ["STOCK-01"])

    def test_piece_fit_stock_must_match_generation_stock_spec(self):
        request, result = self.make_pair()
        source = complete_stock()
        request["payload"]["stock_specs"][0]["usable_width_mm"] = 560
        request["request_sha256"] = __import__("fabrication_binding").jcs_sha256({
            k: v for k, v in request.items() if k != "request_sha256"
        })
        result["request_sha256"] = request["request_sha256"]
        with self.assertRaises(FabricationBindingError):
            validate_piece_fit_binding(request, result, fabrication_stock_specs=[source])

    def test_policy_stock_kerf_conflict_rejected(self):
        request, result = self.make_pair()
        request["payload"]["stock_specs"][0]["kerf_mm"] = 4
        request["request_sha256"] = __import__("fabrication_binding").jcs_sha256({
            k: v for k, v in request.items() if k != "request_sha256"
        })
        result["request_sha256"] = request["request_sha256"]
        with self.assertRaises(FabricationBindingError):
            validate_piece_fit_binding(request, result)

    def test_missing_neck_metric_blocks_piece_fit_pass(self):
        request, result = self.make_pair()
        request["payload"]["cutting_policy"]["minimum_neck_width_mm"] = 100
        request["request_sha256"] = __import__("fabrication_binding").jcs_sha256({
            k: v for k, v in request.items() if k != "request_sha256"
        })
        result["request_sha256"] = request["request_sha256"]
        with self.assertRaises(FabricationBindingError):
            validate_piece_fit_binding(request, result)


class G205ThreeDCutBindingTests(unittest.TestCase):
    def make_pair(self):
        request_payload = {
            "schema_version": "1.0", "geometry": test_geometry(), "face_id": FACE,
            "stock_id": "STOCK-01",
            "material": {"raw_height_mm": 30, "finished_thickness_mm": 20, "machining_allowance_mm": 2},
            "process": {
                "method": "saw_cut", "requested_cutting_direction": "x",
                "allowed_cutting_directions": ["x", "y"], "kerf_mm": 5,
                "process_constraints": {},
            },
            "tolerance_policy": {
                "policy_id": "fixture-tolerance", "version": "0.0-fixture",
                "status": "fixture-only",
                "values": {
                    "coordinate_snap_grid_mm": 0.01, "endpoint_join_tolerance_mm": 0.1,
                    "curve_approximation_chord_error_mm": 0.2, "closure_tolerance_mm": 0.1,
                    "intersection_tolerance_mm": 0.01, "area_conservation_tolerance_mm2": 1,
                    "semantic_edge_angle_threshold_deg": 1, "semantic_edge_merge_window_mm": 10,
                    "minimum_seam_length_mm": 5,
                },
            },
        }
        request = operation_request("evaluate_3d_cut", request_payload)
        result_payload = {
            "schema_version": "1.0", "geometry": test_geometry(), "face_id": FACE,
            "stock_id": "STOCK-01", "feasibility": "NOT VERIFIED",
            "checks": [{"code": "thickness", "result": "NOT VERIFIED", "issues": []}],
            "issues": [],
        }
        return request, make_result_envelope(request, result_payload)

    def test_3d_cut_binds_stock_and_separates_vertical_allowance(self):
        request, result = self.make_pair()
        bound = validate_3d_cut_binding(request, result, stock_specs=[complete_stock()])
        self.assertEqual(bound["three_d_cut_status"], "NOT VERIFIED")
        self.assertIn("approved_tolerance_policy", bound["missing_inputs"])
        self.assertIn("vertical/thickness allowance", bound["allowance_semantics"])

    def test_3d_cut_stock_thickness_conflict_rejected(self):
        request, result = self.make_pair()
        request["payload"]["material"]["finished_thickness_mm"] = 21
        request["request_sha256"] = __import__("fabrication_binding").jcs_sha256({
            k: v for k, v in request.items() if k != "request_sha256"
        })
        result["request_sha256"] = request["request_sha256"]
        with self.assertRaises(FabricationBindingError):
            validate_3d_cut_binding(request, result, stock_specs=[complete_stock()])


class G205NestingBindingTests(unittest.TestCase):
    def make_pair(self, *, used=1, status="PASS"):
        stock = {**complete_stock(), "usable_outline": None}
        request_payload = {
            "schema_version": "1.0", "geometry": test_geometry(),
            "pieces": [{"face_id": FACE, "area_mm2": 500000, "geometry_hash": FIXTURE_SHA}],
            "stock_inventory": [stock],
            "nesting_policy": {
                "kerf_mm": 5, "spacing_mm": 5, "allow_rotation": True,
                "allow_mirror": False, "objective": "minimize_waste",
            },
            "execution": {"deadline_seconds": 60, "diagnostic_level": "standard"},
        }
        request = operation_request("nest_batch", request_payload)
        result_payload = {
            "schema_version": "1.0", "geometry": test_geometry(), "status": status,
            "placements": [{
                "face_id": FACE, "stock_id": "STOCK-01", "x_mm": 0, "y_mm": 0,
                "rotation_deg": 0, "mirrored": False,
            }] if used else [],
            "inventory_usage": [{
                "stock_id": "STOCK-01", "quantity_used": used, "quantity_available": 10,
            }],
            "unplaced_face_ids": [] if used else [FACE],
            "summary": {
                "total_piece_area_mm2": 500000,
                "total_stock_area_mm2": 720000,
                "waste_area_mm2": 220000,
                "utilization_ratio": 500000 / 720000,
            },
            "issues": [],
        }
        return request, make_result_envelope(request, result_payload)

    def test_valid_nesting_binding(self):
        request, result = self.make_pair()
        bound = validate_nest_batch_binding(
            request, result, fabrication_stock_specs=[complete_stock()]
        )
        self.assertEqual(bound["nesting_status"], "PASS")
        self.assertEqual(bound["placed_piece_count"], 1)

    def test_nesting_inventory_must_not_exceed_available_quantity(self):
        request, result = self.make_pair(used=11)
        with self.assertRaises(FabricationBindingError):
            validate_nest_batch_binding(request, result)

    def test_nesting_quantity_echo_must_match_request(self):
        request, result = self.make_pair()
        result["payload"]["inventory_usage"][0]["quantity_available"] = 9
        with self.assertRaises(FabricationBindingError):
            validate_nest_batch_binding(request, result)


class G205FabricationGateTests(unittest.TestCase):
    def make_pair(self, *, overall="NOT VERIFIED", ids=True):
        request_payload = {
            "schema_version": "1.0", "geometry": test_geometry(),
            "fabrication_spec_revision": 7,
            "piece_fit_report_ids": [FACE] if ids else [],
            "three_d_cut_report_ids": [FACE] if ids else [],
            "nesting_report_ids": [FACE] if ids else [],
            "required_subchecks": [
                "piece_fit_2d", "thickness_and_3d_cut", "batch_nesting",
                "stock_quantity", "vendor_data_completeness",
            ],
        }
        request = operation_request("validate_fabrication", request_payload)
        gate = {"result": "PASS" if overall == "PASS" else "NOT VERIFIED",
                "rule_version": "fixture-1.0", "issues": [], "metrics": {}}
        result_payload = {
            "schema_version": "1.0", "geometry": test_geometry(),
            "fabrication_spec_revision": 7,
            "piece_fit_gate": deepcopy(gate), "three_d_cut_gate": deepcopy(gate),
            "batch_nesting_gate": deepcopy(gate), "overall_gate": deepcopy(gate),
            "issues": [],
        }
        return request, make_result_envelope(request, result_payload)

    def test_vendor_completeness_is_required_for_overall_pass(self):
        request, result = self.make_pair(overall="PASS")
        with self.assertRaises(FabricationBindingError):
            validate_fabrication_gate_binding(request, result, vendor_data_status="NOT VERIFIED")

    def test_missing_report_ids_cannot_produce_subgate_pass(self):
        request, result = self.make_pair(overall="PASS", ids=False)
        with self.assertRaises(FabricationBindingError):
            validate_fabrication_gate_binding(request, result, vendor_data_status="PASS")

    def test_fabrication_spec_revision_mismatch_rejected(self):
        request, result = self.make_pair()
        result["payload"]["fabrication_spec_revision"] = 8
        with self.assertRaises(FabricationBindingError):
            validate_fabrication_gate_binding(request, result)

    def test_fabrication_gate_must_match_registered_generation_revision(self):
        request, result = self.make_pair()
        with self.assertRaises(FabricationBindingError):
            validate_fabrication_gate_binding(
                request, result, expected_fabrication_spec_revision=8
            )


if __name__ == "__main__":
    unittest.main()
