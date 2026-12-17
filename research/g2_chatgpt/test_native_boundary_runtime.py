from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from uuid import UUID, uuid5

from fabrication_binding import make_request_envelope
from job_lifecycle import EngineJobLifecycle
from native_boundary_runtime import (
    ROOT, build_native_case_request, build_native_generation_request, handle_transport_request,
    validate_boundary_payload,
)

WORKER = ROOT / "research" / "g2_chatgpt" / "native_boundary_runtime.py"
NAMESPACE = UUID("fb7a5e3a-0c9c-4c14-a85a-8b7d70c6a02a")


def run_worker(request):
    completed = subprocess.run(
        [sys.executable, str(WORKER)],
        input=json.dumps(request, ensure_ascii=False, allow_nan=False) + "\n",
        capture_output=True,
        text=True,
        timeout=90,
    )
    if completed.returncode != 0:
        raise AssertionError(f"worker exit {completed.returncode}: {completed.stderr[-2000:]}")
    if completed.stderr.strip():
        raise AssertionError(f"worker stderr: {completed.stderr[-2000:]}")
    return [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]


def consume_lifecycle(request, messages):
    if len(messages) < 3:
        raise AssertionError(f"expected accepted/event/terminal, got {len(messages)} messages")
    lifecycle = EngineJobLifecycle(request)
    lifecycle.accept(messages[0])
    for event in messages[1:-1]:
        lifecycle.record_event(event)
    terminal = messages[-1]
    if terminal["status"] == "completed":
        lifecycle.complete(terminal)
    else:
        lifecycle.fail(terminal)
    return lifecycle


class G2NativeBoundaryRuntimeTests(unittest.TestCase):
    def test_four_original_native_cad_cases_run_through_real_worker_process(self):
        for name in ("arc", "spline", "bulge", "hole"):
            with self.subTest(native_cad_case=name):
                request, generation_request, evidence = build_native_generation_request(name)
                topology = evidence["topology"]
                native = evidence["native_curve_audit"]
                self.assertTrue(topology["topology_valid"])
                self.assertEqual(topology["four_way_nodes"], [])
                self.assertEqual(topology["faces"], 38)
                self.assertTrue(native["original_source_sha_match"])
                self.assertEqual(native["input_sha256"], evidence["source_sha256"])
                self.assertEqual(native["source_interval_coverage"], "PASS")
                self.assertTrue(evidence["production_released"] is False)
                region_request = request["payload"]["regions"][0]
                mappings = region_request["source_segment_mappings"]
                normalized_segment_count = len(region_request["outer_ring"]) + sum(len(hole) for hole in region_request["holes"])
                self.assertEqual(len(mappings), normalized_segment_count)
                self.assertLessEqual(
                    max(item["curve_approximation_chord_error_mm"] for item in mappings),
                    native["recorded_chord_limit_mm"] + 1e-9,
                )

                messages = run_worker(request)
                lifecycle = consume_lifecycle(request, messages)
                self.assertEqual(lifecycle.state, "completed")
                self.assertEqual(lifecycle.job_id, messages[0]["job_id"])

                result = messages[2]["payload"]
                self.assertEqual(result["source_asset_sha256"], evidence["source_sha256"])
                self.assertEqual(result["overall_validity"], "needs_review")
                self.assertEqual(len(result["regions"]), 1)
                region = result["regions"][0]
                self.assertEqual(region["source_mapping"], "complete", json.dumps(region["exclusion_checks"][0]["metrics"], sort_keys=True))
                self.assertEqual(region["validity"], "valid")
                self.assertEqual(region["closure"], "closed")
                self.assertEqual(region["self_intersection"], "none")
                self.assertEqual(region["duplicate_or_overlapping_entities"], "none")
                self.assertEqual(region["hole_containment"], "valid")
                self.assertEqual(region["source_mapping"], "complete")
                self.assertEqual(region["exclusion_checks"][0]["result"], "PASS")
                self.assertEqual(result["issues"][0]["code"], "TOLERANCE_POLICY_CANDIDATE")
                self.assertIn("NATIVE_SOURCE_REOPENED_AND_REVERIFIED", [item["code"] for item in result["issues"]])
                self.assertEqual(evidence["hole_count"], 1 if name == "hole" else 0)

                # The same verified native source must also form a strict,
                # schema-valid G1 generate request (diagnostic only); this
                # does not execute the G0 generator or a production worker.
                self.assertEqual(generation_request["operation"], "generate")
                self.assertEqual(generation_request["payload"]["boundary"]["source_asset_sha256"], evidence["source_sha256"])
                self.assertEqual(generation_request["payload"]["style"]["source_image_sha256"], evidence["generation_source_image_sha256"])
                self.assertTrue(generation_request["payload"]["parameters"]["diagnostic_only"])
                self.assertTrue(evidence["generation_request_schema_valid"])
                self.assertEqual(len(generation_request["request_sha256"]), 64)

    def test_capabilities_advertises_fixed_and_managed_diagnostic_generation(self):
        request = make_request_envelope(
            "capabilities",
            {
                "schema_version": "1.0",
                "client": {"name": "G2 native boundary test", "version": "0.1.0", "build_sha": None},
                "supported_protocol_versions": ["1.0"],
                "required_operations": ["validate_boundary"],
            },
            str(uuid5(NAMESPACE, "capabilities-test")),
        )
        messages = run_worker(request)
        lifecycle = consume_lifecycle(request, messages)
        self.assertEqual(lifecycle.state, "completed")
        payload = messages[2]["payload"]
        self.assertEqual(payload["supported_operations"], ["capabilities", "validate_boundary", "generate"])
        self.assertIn("generate", payload["supported_operations"])
        self.assertTrue(payload["feature_flags"]["native_curve_re_evaluation_in_worker"])
        self.assertTrue(payload["feature_flags"]["native_source_resolver"])
        self.assertEqual(payload["limits"]["native_source_resolver_scope"], "immutable_g0_live_region_fixtures_plus_manifest_pinned_managed_source_cad_assets")
        self.assertTrue(payload["feature_flags"]["diagnostic_g0_generation"])
        self.assertTrue(payload["feature_flags"]["generic_managed_source_diagnostic_generation"])
        self.assertIn("manifest-pinned source_cad", payload["limits"]["managed_generation"])
        self.assertFalse(payload["feature_flags"]["production_generation"])
        self.assertFalse(payload["feature_flags"]["g0_generator_invoked"])
        self.assertIn("fixed ARC", payload["limits"]["generation"])

    def test_unimplemented_replay_operation_is_explicitly_failed_without_fallback(self):
        request = make_request_envelope(
            "replay", {"schema_version": "1.0"},
            str(uuid5(NAMESPACE, "unsupported-replay-test")),
        )
        messages = run_worker(request)
        lifecycle = consume_lifecycle(request, messages)
        self.assertEqual(lifecycle.state, "failed")
        error = messages[-1]["error"]
        self.assertEqual(error["code"], "OPERATION_NOT_SUPPORTED")
        self.assertFalse(error["details"]["generator_invoked"])
        self.assertIn("no mock", error["message"].lower())

    def test_incomplete_source_mapping_returns_needs_review_not_complete(self):
        request, _ = build_native_case_request("arc")
        payload = deepcopy(request["payload"])
        payload["regions"][0]["source_segment_mappings"].pop()
        incomplete = make_request_envelope("validate_boundary", payload, request["request_id"])
        messages = run_worker(incomplete)
        lifecycle = consume_lifecycle(incomplete, messages)
        self.assertEqual(lifecycle.state, "completed")
        region = messages[2]["payload"]["regions"][0]
        self.assertEqual(region["source_mapping"], "partial")
        self.assertEqual(region["validity"], "needs_review")
        self.assertEqual(messages[2]["payload"]["overall_validity"], "needs_review")

    def test_self_intersecting_ring_is_reported_invalid(self):
        request, _ = build_native_case_request("arc")
        payload = deepcopy(request["payload"])
        payload["regions"][0]["outer_ring"] = [
            [0.0, 0.0], [100.0, 100.0], [0.0, 100.0], [100.0, 0.0]
        ]
        result = validate_boundary_payload(payload)
        self.assertEqual(result["overall_validity"], "invalid")
        self.assertEqual(result["regions"][0]["validity"], "invalid")
        self.assertEqual(result["regions"][0]["self_intersection"], "detected")

    def test_stale_request_digest_is_rejected_before_acceptance(self):
        request, _ = build_native_case_request("bulge")
        tampered = deepcopy(request)
        tampered["payload"]["regions"][0]["outer_ring"][0][0] += 0.25
        with self.assertRaisesRegex(ValueError, "request_sha256"):
            handle_transport_request(tampered)

    def test_worker_rejects_forged_native_chord_error_after_request_rehash(self):
        request, _ = build_native_case_request("arc")
        payload = deepcopy(request["payload"])
        payload["regions"][0]["source_segment_mappings"][0]["curve_approximation_chord_error_mm"] += 0.5
        forged = make_request_envelope("validate_boundary", payload, request["request_id"])
        messages = run_worker(forged)
        lifecycle = consume_lifecycle(forged, messages)
        self.assertEqual(lifecycle.state, "failed")
        self.assertEqual(messages[2]["error"]["code"], "BOUNDARY_VALIDATION_FAILED")
        self.assertIn("independent native CAD re-evaluation mismatch: regions", messages[2]["error"]["message"])

    def test_worker_rejects_forged_source_transform_after_request_rehash(self):
        request, _ = build_native_case_request("spline")
        payload = deepcopy(request["payload"])
        payload["source_to_project_transform"]["matrix_3x3"][0][2] += 1.0
        forged = make_request_envelope("validate_boundary", payload, request["request_id"])
        messages = run_worker(forged)
        lifecycle = consume_lifecycle(forged, messages)
        self.assertEqual(lifecycle.state, "failed")
        self.assertEqual(messages[2]["error"]["code"], "BOUNDARY_VALIDATION_FAILED")
        self.assertIn("independent native CAD re-evaluation mismatch: source_to_project_transform", messages[2]["error"]["message"])

    def test_candidate_policy_can_never_return_production_validity(self):
        request, _ = build_native_case_request("spline")
        result = validate_boundary_payload(request["payload"])
        self.assertEqual(request["payload"]["tolerance_policy"]["status"], "candidate")
        self.assertEqual(result["overall_validity"], "needs_review")
        self.assertNotEqual(result["overall_validity"], "valid")
        self.assertEqual(result["issues"][0]["code"], "TOLERANCE_POLICY_CANDIDATE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
