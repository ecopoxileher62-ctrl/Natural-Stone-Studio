from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import rfc8785
from jsonschema import Draft202012Validator, FormatChecker

from fabrication_binding import make_request_envelope, verify_envelope_pair
from job_lifecycle import EngineJobLifecycle
from g0_bridge import validate_g1_result_semantics
from native_boundary_runtime import (
    ROOT,
    _candidate_tolerance_policy,
    build_native_generation_request,
    handle_transport_request,
)

WORKER = ROOT / "research" / "g2_chatgpt" / "native_boundary_runtime.py"
OUTPUT_ENV = "NSS_G2_GENERATION_OUTPUT_DIR"
ARC_SHA256 = "c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837"


def _run_worker(request: dict, env: dict) -> list[dict]:
    completed = subprocess.run(
        [sys.executable, str(WORKER)],
        input=json.dumps(request, ensure_ascii=False, allow_nan=False) + "\n",
        capture_output=True,
        text=True,
        timeout=150,
        env=env,
        cwd=ROOT,
    )
    if completed.returncode != 0:
        raise AssertionError(f"G1 worker exit {completed.returncode}: {completed.stderr[-4000:]}")
    if completed.stderr.strip():
        raise AssertionError(f"G1 worker stderr: {completed.stderr[-4000:]}")
    return [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]


def _consume(request: dict, messages: list[dict]) -> EngineJobLifecycle:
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


def _request_with_payload(base: dict, payload: dict) -> dict:
    return make_request_envelope("generate", payload, base["request_id"])


class G211FixedG0GenerationRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, base, cls.request_evidence = build_native_generation_request("arc")
        payload = deepcopy(base["payload"])
        payload["tolerance_policy"] = _candidate_tolerance_policy()
        cls.request = _request_with_payload(base, payload)

        configured_output = os.environ.get(OUTPUT_ENV)
        cls._temporary = None
        if configured_output:
            cls.output_dir = Path(configured_output).resolve()
            cls.output_dir.mkdir(parents=True, exist_ok=True)
            if any(cls.output_dir.iterdir()):
                raise AssertionError("G2-11 CI evidence output directory must start empty")
        else:
            cls._temporary = tempfile.TemporaryDirectory(prefix="nss-g2-11-test-")
            cls.output_dir = Path(cls._temporary.name) / "evidence"
            cls.output_dir.mkdir(parents=True)

        env = os.environ.copy()
        env[OUTPUT_ENV] = str(cls.output_dir)
        cls.messages = _run_worker(cls.request, env)
        cls.lifecycle = _consume(cls.request, cls.messages)
        cls.terminal = cls.messages[-1]
        if cls.terminal["status"] != "completed":
            raise AssertionError("G2-11 fixed diagnostic generation failed: " + json.dumps(cls.terminal, ensure_ascii=False))
        cls.result = cls.terminal["payload"]
        cls.manifest = json.loads((cls.output_dir / "run-manifest.json").read_text(encoding="utf-8"))
        cls.g0_geometry = json.loads((cls.output_dir / "g0-geometry.json").read_text(encoding="utf-8"))
        cls.g0_report = json.loads((cls.output_dir / "g0-report.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        if cls._temporary is not None:
            cls._temporary.cleanup()

    def test_fixed_g0_generator_is_invoked_exactly_once_without_seed_recovery(self):
        self.assertEqual(self.lifecycle.state, "completed")
        self.assertEqual(len(self.messages), 5)
        self.assertEqual(self.manifest["generator_invoked"], True)
        self.assertEqual(self.manifest["generator_invocation_count"], 1)
        self.assertEqual(self.manifest["generator_returncode"], 0)
        self.assertEqual(self.manifest["requested_seed"], 43)
        self.assertEqual(self.manifest["effective_seed"], 43)
        self.assertEqual(self.manifest["seed_attempts"], [{"seed": 43, "returncode": 0, "pass": True}])
        self.assertEqual(self.manifest["style"], "A")
        self.assertEqual(self.manifest["piece_count"], 38)
        self.assertEqual(self.manifest["net_stock_mm"], [1170.0, 570.0])
        self.assertTrue(self.g0_report["local_pass"])
        self.assertTrue(self.g0_report["diagnostic_only"])
        self.assertFalse(self.g0_report["production_released"])
        self.assertEqual(self.g0_geometry["input_sha256"], ARC_SHA256)
        self.assertEqual(self.g0_geometry["seed"], 43)
        self.assertEqual(self.g0_geometry["stones"], 38)
        self.assertEqual(self.g0_report["junctions"]["four"], [])
        self.assertEqual(self.g0_report["junctions"]["near"], [])
        self.assertLessEqual(float(self.g0_report["overlap_mm2"]), 1e-3)
        self.assertLessEqual(abs(float(self.g0_report["area_error_mm2"])), 1e-3)

    def test_g0_native_cad_source_and_every_boundary_chord_are_reverified(self):
        self.assertEqual(self.manifest["source_sha256"], ARC_SHA256)
        self.assertTrue(self.manifest["source_worker_revalidation"]["native_source_reopened"])
        self.assertTrue(self.manifest["source_worker_revalidation"]["native_parameter_intervals_recomputed"])
        self.assertTrue(self.manifest["source_worker_revalidation"]["chord_error_recomputed"])
        evidence = self.manifest["native_curve_evidence"]
        self.assertEqual(evidence["source_span_coverage"], "PASS")
        self.assertEqual(evidence["native_source_re_evaluation"], "PASS")
        self.assertLessEqual(evidence["native_vertex_error_max_mm"], 1e-6)
        self.assertLessEqual(evidence["native_endpoint_error_max_mm"], 1e-6)
        self.assertLessEqual(evidence["native_chord_error_max_mm"], evidence["native_chord_error_limit_mm"] + 1e-9)
        self.assertEqual(
            self.manifest["g1_boundary_mapping_count"],
            len(self.request["payload"]["boundary"]["regions"][0]["source_segment_mappings"]),
        )

    def test_actual_g0_geometry_and_report_convert_to_schema_valid_g1_generation_result(self):
        schema = json.loads((ROOT / "architecture/G1/schemas/generation-result.schema.json").read_text(encoding="utf-8"))
        errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(self.result))
        self.assertEqual(errors, [])
        topology = validate_g1_result_semantics(self.result)
        self.assertEqual(topology, self.manifest["g1_topology"])
        self.assertEqual(topology["faces"], 38)
        self.assertTrue(topology["unique_seams_two_sided"])
        self.assertTrue(topology["boundary_segments_single_owner"])
        self.assertTrue(topology["grade_area_conserved"])
        self.assertEqual(self.result["input_binding"]["request_sha256"], self.request["request_sha256"])
        self.assertEqual(self.result["input_binding"]["boundary_source_asset_sha256"], ARC_SHA256)
        self.assertEqual(self.result["seed_execution"]["requested_seed"], 43)
        self.assertEqual(self.result["seed_execution"]["effective_seed"], 43)
        self.assertEqual(len(self.result["seed_execution"]["seed_attempts"]), 1)
        self.assertEqual(self.result["diagnostics"]["metrics"]["source_provenance_mode"], "native_original_cad")

    def test_g1_result_boundary_segments_bind_one_to_one_to_native_request_mappings(self):
        mappings = {
            item["id"]: item
            for item in self.request["payload"]["boundary"]["regions"][0]["source_segment_mappings"]
        }
        segments = self.result["geometry"]["boundary_segments"]
        self.assertEqual(len(segments), len(mappings))
        self.assertEqual({item["source_mapping_id"] for item in segments}, set(mappings))
        self.assertEqual(len({item["id"] for item in segments}), len(segments))
        for segment in segments:
            mapping = mappings[segment["source_mapping_id"]]
            self.assertEqual(segment["source_span_index"], mapping["source_span_index"])
            self.assertEqual(segment["source_parameter_start"], mapping["source_parameter_start"])
            self.assertEqual(segment["source_parameter_end"], mapping["source_parameter_end"])
            self.assertEqual(segment["source_direction"], mapping["source_direction"])
            self.assertLessEqual(
                segment["curve_approximation_chord_error_mm"],
                mapping["curve_approximation_chord_error_mm"] + 1e-12,
            )
            self.assertEqual(len(segment["coordinates"]), 2)

    def test_request_and_result_envelopes_are_bound_to_the_same_jcs_digest_and_job(self):
        envelope = json.loads((self.output_dir / "g1-result-envelope.json").read_text(encoding="utf-8"))
        pair = verify_envelope_pair(self.request, envelope)
        self.assertEqual(pair["request_sha256"], self.request["request_sha256"])
        self.assertEqual(envelope["request_id"], self.request["request_id"])
        self.assertEqual(envelope["job_id"], self.lifecycle.job_id)
        self.assertEqual(envelope["status"], "completed")
        self.assertEqual(self.manifest["g1_request_sha256"], self.request["request_sha256"])
        self.assertEqual(self.manifest["g1_result_envelope_binding"], pair)
        self.assertEqual(self.manifest["transport_message_count"], 5)
        self.assertEqual(self.manifest["transport_terminal_status"], "completed")

    def test_diagnostic_run_never_claims_production_design_fabrication_or_delivery_pass(self):
        self.assertFalse(self.manifest["production_ready"])
        self.assertFalse(self.manifest["production_released"])
        self.assertEqual(self.result["qa"]["design"]["result"], "NOT VERIFIED")
        self.assertEqual(self.result["qa"]["fabrication"]["result"], "NOT VERIFIED")
        self.assertEqual(self.result["qa"]["delivery"]["result"], "NOT VERIFIED")
        self.assertEqual(self.result["input_binding"]["tolerance_policy_status"], "candidate")
        self.assertEqual(self.result["engine"]["name"], "g0-live-region-native-cad-diagnostic")
        self.assertEqual(len(self.result["engine"]["build_sha"]), 64)
        self.assertTrue(self.result["input_binding"]["dependency_versions"])

    def test_generator_evidence_files_are_hash_indexed_and_dxf_is_preserved(self):
        required = (
            "input-source.dxf",
            "g0-geometry.json",
            "g0-report.json",
            "g0-network.dxf",
            "g1-generation-request.json",
            "g1-generation-result.json",
            "g1-result-envelope.json",
        )
        for name in required:
            self.assertTrue((self.output_dir / name).is_file(), name)
            self.assertEqual(
                self.manifest["output_hashes"][name]["sha256"],
                __import__("hashlib").sha256((self.output_dir / name).read_bytes()).hexdigest(),
            )
        self.assertTrue((self.output_dir / "job-messages.jsonl").is_file())
        self.assertTrue((self.output_dir / "generator-stdout.txt").is_file())
        self.assertTrue((self.output_dir / "generator-stderr.txt").is_file())

    def test_alternate_seed_is_rejected_before_any_generator_invocation(self):
        payload = deepcopy(self.request["payload"])
        payload["parameters"]["seed"] = 44
        request = _request_with_payload(self.request, payload)
        with patch.dict(os.environ, {OUTPUT_ENV: ""}, clear=False):
            messages = handle_transport_request(request)
        lifecycle = _consume(request, messages)
        self.assertEqual(lifecycle.state, "failed")
        self.assertEqual(messages[-1]["error"]["code"], "G0_GENERATION_SCOPE_REJECTED")
        self.assertFalse(messages[-1]["error"]["details"]["generator_invoked"])

    def test_production_request_with_candidate_tolerances_fails_closed_before_generation(self):
        payload = deepcopy(self.request["payload"])
        payload["parameters"]["diagnostic_only"] = False
        request = _request_with_payload(self.request, payload)
        with patch.dict(os.environ, {OUTPUT_ENV: ""}, clear=False):
            messages = handle_transport_request(request)
        lifecycle = _consume(request, messages)
        self.assertEqual(lifecycle.state, "failed")
        self.assertFalse(messages[-1]["error"]["details"]["generator_invoked"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
