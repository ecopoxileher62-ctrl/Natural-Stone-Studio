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
from g0_generation_runtime import build_source_only_g1_boundary
from g0_execution_plan import read_source_asset_bytes
from native_boundary_runtime import (
    ROOT,
    _candidate_tolerance_policy,
    build_native_generation_request,
    handle_transport_request,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from validate_g1_schemas import (
    check_result_request_binding,
    check_result_semantics,
    check_result_source_mapping,
    source_mapping_index,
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


@unittest.skipUnless(
    os.environ.get("NSS_G2_11_RUN_ONE_SHOT") == "1",
    "Archived G2-11 ARC/style-A/seed-43 positive one-shot; set NSS_G2_11_RUN_ONE_SHOT=1 to rerun explicitly",
)
class G211FixedG0GenerationRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, base, cls.request_evidence = build_native_generation_request("arc")
        _, source_bytes = read_source_asset_bytes(ARC_SHA256)
        candidate_policy = _candidate_tolerance_policy()
        source_boundary, cls.source_boundary_evidence = build_source_only_g1_boundary(
            source_bytes,
            ARC_SHA256,
            base["payload"]["boundary"],
            float(candidate_policy["values"]["curve_approximation_chord_error_mm"]),
        )
        payload = deepcopy(base["payload"])
        payload["boundary"] = source_boundary
        payload["tolerance_policy"] = candidate_policy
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
        env["NSS_G2_GENERATION_TASK"] = "G2-11"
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

    def test_g1_request_boundary_is_rebuilt_from_original_native_cad_only(self):
        evidence = self.source_boundary_evidence
        self.assertEqual(evidence["source_sha256"], ARC_SHA256)
        self.assertTrue(evidence["native_source_reopened"])
        self.assertTrue(evidence["native_parameter_intervals_recomputed"])
        self.assertEqual(evidence["source_span_coverage"], "PASS")
        self.assertGreater(evidence["source_mapping_count"], 0)
        chord_limit = float(self.request["payload"]["tolerance_policy"]["values"]["curve_approximation_chord_error_mm"])
        self.assertEqual(evidence["source_mapping_target_chord_error_mm"], min(0.005, chord_limit * 0.5))
        self.assertLessEqual(evidence["max_source_chord_error_mm"], evidence["source_mapping_target_chord_error_mm"] + 1e-9)
        self.assertEqual(evidence["source_mapping_refinement_algorithm"], "native-span-adaptive-sampling-v1")
        self.assertGreaterEqual(evidence["source_mapping_refinement_split_count"], 0)
        self.assertIn(evidence["source_mapping_refinement_pass_count"], (0, 1))
        self.assertEqual(evidence["source_mapping_error_bound_margin_limit_mm"], 1e-7)
        self.assertLessEqual(evidence["source_mapping_error_bound_margin_max_used_mm"], 1e-7)
        self.assertLessEqual(evidence["max_source_mapping_chord_error_bound_mm"], chord_limit + 1e-12)
        transform = self.request["payload"]["boundary"]["source_to_project_transform"]
        self.assertEqual(set(transform), {"transform_id", "matrix_3x3"})
        self.assertEqual(transform["matrix_3x3"][2], [0.0, 0.0, 1.0])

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
        check_result_semantics(self.result, self.request["payload"])
        check_result_request_binding(self.result, self.request["payload"], self.request)
        self.assertEqual(topology, self.manifest["g1_topology"])
        self.assertEqual(topology["faces"], 38)
        reconciliation = self.manifest["g1_boundary_reconciliation"]
        self.assertEqual(reconciliation["method"], "source-only-request-ring-node-reconciliation-v1")
        self.assertTrue(reconciliation["all_shared_seam_endpoints_updated_by_canonical_node_id"])
        self.assertTrue(reconciliation["g1_boundary_matches_request_ring"])
        self.assertLessEqual(
            reconciliation["max_boundary_node_displacement_mm"],
            self.request["payload"]["tolerance_policy"]["values"]["curve_approximation_chord_error_mm"] + 1e-9,
        )
        self.assertEqual(
            reconciliation["adjusted_boundary_edge_count"],
            self.manifest["g0_boundary_edge_count"],
        )
        self.assertTrue(topology["unique_seams_two_sided"])
        self.assertTrue(topology["boundary_segments_single_owner"])
        self.assertTrue(topology["grade_area_conserved"])
        self.assertEqual(self.result["input_binding"]["request_sha256"], self.request["request_sha256"])
        self.assertEqual(self.result["input_binding"]["boundary_source_asset_sha256"], ARC_SHA256)
        self.assertEqual(self.result["seed_execution"]["requested_seed"], 43)
        self.assertEqual(self.result["seed_execution"]["effective_seed"], 43)
        self.assertEqual(len(self.result["seed_execution"]["seed_attempts"]), 1)
        self.assertEqual(self.result["diagnostics"]["metrics"]["source_provenance_mode"], "native_original_cad")

    def test_g1_result_boundary_segments_cover_each_native_request_mapping_exactly_once(self):
        mappings = source_mapping_index(self.request["payload"])
        check_result_source_mapping(self.result, self.request["payload"])
        segments = self.result["geometry"]["boundary_segments"]
        self.assertGreaterEqual(len(segments), len(mappings))
        self.assertEqual({item["source_mapping_id"] for item in segments}, set(mappings))
        self.assertEqual(len({item["id"] for item in segments}), len(segments))
        by_mapping = {}
        for segment in segments:
            by_mapping.setdefault(segment["source_mapping_id"], []).append(segment)
        for mapping_id, mapping in mappings.items():
            pieces = sorted(
                by_mapping[mapping_id],
                key=lambda item: min(item["source_parameter_start"], item["source_parameter_end"]),
            )
            expected_start = min(mapping["source_parameter_start"], mapping["source_parameter_end"])
            expected_end = max(mapping["source_parameter_start"], mapping["source_parameter_end"])
            cursor = expected_start
            for segment in pieces:
                self.assertEqual(segment["source_span_index"], mapping["source_span_index"])
                self.assertEqual(segment["source_direction"], mapping["source_direction"])
                low = min(segment["source_parameter_start"], segment["source_parameter_end"])
                high = max(segment["source_parameter_start"], segment["source_parameter_end"])
                self.assertAlmostEqual(low, cursor, delta=1e-9)
                self.assertGreater(high, low)
                self.assertLessEqual(high, expected_end + 1e-9)
                self.assertLessEqual(
                    segment["curve_approximation_chord_error_mm"],
                    mapping["curve_approximation_chord_error_mm"] + 1e-12,
                )
                if mapping["curve_kind"] == "LINE":
                    self.assertEqual(segment["curve_approximation_chord_error_mm"], 0.0)
                self.assertEqual(len(segment["coordinates"]), 2)
                for coordinate, parameter in (
                    (segment["coordinates"][0], segment["source_parameter_start"]),
                    (segment["coordinates"][-1], segment["source_parameter_end"]),
                ):
                    fraction = (parameter - mapping["source_parameter_start"]) / (
                        mapping["source_parameter_end"] - mapping["source_parameter_start"]
                    )
                    expected = [
                        mapping["ring_start"][axis]
                        + fraction * (mapping["ring_end"][axis] - mapping["ring_start"][axis])
                        for axis in range(2)
                    ]
                    for actual_value, expected_value in zip(coordinate, expected):
                        self.assertAlmostEqual(actual_value, expected_value, delta=1e-8)
                cursor = high
            self.assertAlmostEqual(cursor, expected_end, delta=1e-9)
        self.assertEqual(
            self.manifest["g1_result_segment_count"],
            len(segments),
        )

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
            "g1-reconciled-geometry.json",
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



MULTI_FIXTURE_OUTPUT_ENV = "NSS_G2_MULTI_FIXTURE_OUTPUT_DIR"
G212_CASES = {
    "arc": ("c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837", 38),
    "spline": ("1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87", 37),
    "bulge": ("b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61", 39),
    "hole": ("7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48", 39),
}


class G212MultiFixtureGenerationTests(unittest.TestCase):
    """Run each immutable native-CAD fixture once through real G0 and G1."""

    @classmethod
    def setUpClass(cls):
        cls.temporary = None
        configured_root = os.environ.get(MULTI_FIXTURE_OUTPUT_ENV)
        if configured_root:
            cls.output_root = Path(configured_root).resolve()
            cls.output_root.mkdir(parents=True, exist_ok=True)
            if any(cls.output_root.iterdir()):
                raise AssertionError("G2-12 multi-fixture evidence root must start empty")
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="nss-g2-12-multi-fixture-")
            cls.output_root = Path(cls.temporary.name) / "evidence"
            cls.output_root.mkdir(parents=True)

        cls.records = {}
        candidate_policy = _candidate_tolerance_policy()
        chord_limit = float(candidate_policy["values"]["curve_approximation_chord_error_mm"])

        # Deliberately continue through all four fixed cases after a failure.
        # A failed fixture is recorded and blocks the acceptance tests; it does
        # not trigger a retry, a new seed, or a substitute fixture.
        for case, (expected_sha, expected_count) in G212_CASES.items():
            record = {"case": case, "expected_sha256": expected_sha, "expected_piece_count": expected_count}
            cls.records[case] = record
            case_output = cls.output_root / case
            case_output.mkdir(parents=True, exist_ok=True)
            record["output_dir"] = case_output
            try:
                _, base, request_evidence = build_native_generation_request(case)
                record["request_evidence"] = request_evidence
                source_sha = request_evidence["source_sha256"]
                if source_sha != expected_sha:
                    raise AssertionError(f"{case}: archived source SHA does not match the frozen G2-12 matrix")
                _, source_bytes = read_source_asset_bytes(expected_sha)
                source_boundary, source_boundary_evidence = build_source_only_g1_boundary(
                    source_bytes,
                    expected_sha,
                    base["payload"]["boundary"],
                    chord_limit,
                )
                payload = deepcopy(base["payload"])
                payload["boundary"] = source_boundary
                payload["tolerance_policy"] = candidate_policy
                request = _request_with_payload(base, payload)
                record["request"] = request
                record["source_boundary_evidence"] = source_boundary_evidence

                env = os.environ.copy()
                env[OUTPUT_ENV] = str(case_output)
                env["NSS_G2_GENERATION_TASK"] = "G2-12"
                messages = _run_worker(request, env)
                record["messages"] = messages
                lifecycle = _consume(request, messages)
                record["lifecycle"] = lifecycle
                record["terminal"] = messages[-1]
                if messages[-1].get("status") == "completed":
                    record["result"] = messages[-1]["payload"]
                manifest_path = case_output / "run-manifest.json"
                if manifest_path.is_file():
                    record["manifest"] = json.loads(manifest_path.read_text(encoding="utf-8"))
                failure_path = case_output / "failure.json"
                if failure_path.is_file():
                    record["failure"] = json.loads(failure_path.read_text(encoding="utf-8"))
            except Exception as exc:
                record["exception"] = f"{type(exc).__name__}: {exc}"
                failure_path = case_output / "failure.json"
                if not failure_path.is_file():
                    failure_path.write_text(
                        json.dumps(
                            {
                                "task": "G2-12",
                                "fixture": case,
                                "stage": "request_build_or_worker_harness",
                                "error": record["exception"],
                                "generator_invoked": "unknown",
                            },
                            ensure_ascii=False,
                            sort_keys=True,
                            indent=2,
                        ) + "\n",
                        encoding="utf-8",
                    )
                if failure_path.is_file():
                    try:
                        record["failure"] = json.loads(failure_path.read_text(encoding="utf-8"))
                    except Exception:
                        pass

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def _completed_record(self, case):
        record = self.records[case]
        self.assertNotIn("exception", record, f"{case}: {record.get('exception')}")
        self.assertIn("terminal", record, f"{case}: worker did not return a terminal message")
        self.assertEqual(
            record["terminal"].get("status"),
            "completed",
            f"{case}: {json.dumps(record.get('terminal'), ensure_ascii=False)}",
        )
        self.assertEqual(record["lifecycle"].state, "completed")
        return record

    def test_all_four_frozen_fixtures_run_once_with_the_exact_preflight_matrix(self):
        self.assertEqual(set(self.records), set(G212_CASES))
        for case, (source_sha, piece_count) in G212_CASES.items():
            with self.subTest(fixture=case):
                record = self._completed_record(case)
                manifest = record["manifest"]
                geometry = json.loads((record["output_dir"] / "g0-geometry.json").read_text(encoding="utf-8"))
                report = json.loads((record["output_dir"] / "g0-report.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["task"], "G2-12")
                self.assertEqual(manifest["fixture"], case)
                self.assertEqual(manifest["source_sha256"], source_sha)
                self.assertEqual(manifest["style"], "A")
                self.assertEqual(manifest["requested_seed"], 43)
                self.assertEqual(manifest["effective_seed"], 43)
                self.assertEqual(manifest["seed_attempts"], [{"seed": 43, "returncode": 0, "pass": True}])
                self.assertEqual(manifest["generator_invoked"], True)
                self.assertEqual(manifest["generator_invocation_count"], 1)
                self.assertEqual(manifest["generator_returncode"], 0)
                self.assertEqual(manifest["piece_count"], piece_count)
                self.assertEqual(manifest["net_stock_mm"], [1170.0, 570.0])
                self.assertTrue(manifest["g0_local_pass"])
                self.assertTrue(report["local_pass"])
                self.assertTrue(report["diagnostic_only"])
                self.assertFalse(report["production_released"])
                self.assertEqual(geometry["input_sha256"], source_sha)
                self.assertEqual(geometry["style"], "A")
                self.assertEqual(geometry["seed"], 43)
                self.assertEqual(geometry["stones"], piece_count)
                self.assertEqual(report["junctions"]["four"], [])
                self.assertEqual(report["junctions"]["near"], [])
                self.assertLessEqual(float(report["overlap_mm2"]), 1e-3)
                self.assertLessEqual(abs(float(report["area_error_mm2"])), 1e-3)
                self.assertIsInstance(record["manifest"]["archived_geometry_exact_replay"], bool)

    def test_each_fixture_request_boundary_is_rebuilt_from_original_native_cad(self):
        for case, (source_sha, _) in G212_CASES.items():
            with self.subTest(fixture=case):
                record = self._completed_record(case)
                evidence = record["source_boundary_evidence"]
                self.assertEqual(evidence["source_sha256"], source_sha)
                self.assertTrue(evidence["native_source_reopened"])
                self.assertTrue(evidence["native_parameter_intervals_recomputed"])
                self.assertTrue(evidence["chord_error_recomputed"])
                self.assertEqual(evidence["source_span_coverage"], "PASS")
                self.assertGreater(evidence["source_mapping_count"], 0)
                chord_limit = float(record["request"]["payload"]["tolerance_policy"]["values"]["curve_approximation_chord_error_mm"])
                self.assertEqual(evidence["source_mapping_target_chord_error_mm"], min(0.005, chord_limit * 0.5))
                self.assertLessEqual(evidence["max_source_chord_error_mm"], evidence["source_mapping_target_chord_error_mm"] + 1e-9)
                self.assertEqual(evidence["source_mapping_refinement_algorithm"], "native-span-adaptive-sampling-v1")
                self.assertGreaterEqual(evidence["source_mapping_refinement_split_count"], 0)
                self.assertIn(evidence["source_mapping_refinement_pass_count"], (0, 1))
                if case == "spline":
                    self.assertGreater(evidence["source_mapping_refinement_split_count"], 0)
                    self.assertEqual(evidence["source_mapping_refinement_pass_count"], 1)
                self.assertEqual(evidence["source_mapping_error_bound_margin_limit_mm"], 1e-7)
                self.assertLessEqual(evidence["source_mapping_error_bound_margin_max_used_mm"], 1e-7)
                self.assertLessEqual(evidence["max_source_mapping_chord_error_bound_mm"], chord_limit + 1e-12)
                self.assertTrue(record["manifest"]["source_worker_revalidation"]["native_source_reopened"])
                self.assertTrue(record["manifest"]["source_worker_revalidation"]["native_parameter_intervals_recomputed"])
                self.assertTrue(record["manifest"]["source_worker_revalidation"]["chord_error_recomputed"])
                self.assertEqual(
                    record["request"]["payload"]["boundary"]["source_asset_sha256"],
                    source_sha,
                )
                transform = record["request"]["payload"]["boundary"]["source_to_project_transform"]
                self.assertEqual(set(transform), {"transform_id", "matrix_3x3"})
                self.assertEqual(transform["matrix_3x3"][2], [0.0, 0.0, 1.0])

    def test_each_fixture_g1_result_passes_schema_semantics_topology_and_jcs_binding(self):
        schema = json.loads((ROOT / "architecture/G1/schemas/generation-result.schema.json").read_text(encoding="utf-8"))
        for case, (source_sha, piece_count) in G212_CASES.items():
            with self.subTest(fixture=case):
                record = self._completed_record(case)
                request = record["request"]
                result = record["result"]
                errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(result))
                self.assertEqual(errors, [])
                topology = validate_g1_result_semantics(result)
                check_result_semantics(result, request["payload"])
                check_result_request_binding(result, request["payload"], request)
                self.assertEqual(topology, record["manifest"]["g1_topology"])
                self.assertEqual(topology["faces"], piece_count)
                self.assertTrue(topology["unique_seams_two_sided"])
                self.assertTrue(topology["boundary_segments_single_owner"])
                self.assertTrue(topology["grade_area_conserved"])
                self.assertEqual(result["input_binding"]["boundary_source_asset_sha256"], source_sha)
                self.assertEqual(result["input_binding"]["request_sha256"], request["request_sha256"])
                self.assertEqual(result["seed_execution"]["requested_seed"], 43)
                self.assertEqual(result["seed_execution"]["effective_seed"], 43)
                self.assertEqual(len(result["seed_execution"]["seed_attempts"]), 1)
                reconciliation = record["manifest"]["g1_boundary_reconciliation"]
                self.assertEqual(reconciliation["method"], "source-only-request-ring-node-reconciliation-v1")
                self.assertTrue(reconciliation["all_shared_seam_endpoints_updated_by_canonical_node_id"])
                self.assertTrue(reconciliation["g1_boundary_matches_request_ring"])
                self.assertEqual(reconciliation["adjusted_boundary_edge_count"], record["manifest"]["g0_boundary_edge_count"])
                self.assertLessEqual(
                    reconciliation["max_boundary_node_displacement_mm"],
                    request["payload"]["tolerance_policy"]["values"]["curve_approximation_chord_error_mm"] + 1e-9,
                )

    def test_every_native_request_mapping_is_covered_exactly_once_by_result_segments(self):
        for case in G212_CASES:
            with self.subTest(fixture=case):
                record = self._completed_record(case)
                request = record["request"]
                result = record["result"]
                mappings = source_mapping_index(request["payload"])
                check_result_source_mapping(result, request["payload"])
                segments = result["geometry"]["boundary_segments"]
                self.assertEqual({item["source_mapping_id"] for item in segments}, set(mappings))
                by_mapping = {}
                for segment in segments:
                    by_mapping.setdefault(segment["source_mapping_id"], []).append(segment)
                for mapping_id, mapping in mappings.items():
                    cursor = min(mapping["source_parameter_start"], mapping["source_parameter_end"])
                    expected_end = max(mapping["source_parameter_start"], mapping["source_parameter_end"])
                    ordered = sorted(by_mapping[mapping_id], key=lambda item: min(item["source_parameter_start"], item["source_parameter_end"]))
                    for segment in ordered:
                        low = min(segment["source_parameter_start"], segment["source_parameter_end"])
                        high = max(segment["source_parameter_start"], segment["source_parameter_end"])
                        self.assertAlmostEqual(low, cursor, delta=1e-9)
                        self.assertGreater(high, low)
                        self.assertEqual(segment["source_span_index"], mapping["source_span_index"])
                        self.assertEqual(segment["source_direction"], mapping["source_direction"])
                        self.assertLessEqual(
                            segment["curve_approximation_chord_error_mm"],
                            mapping["curve_approximation_chord_error_mm"] + 1e-12,
                        )
                        if mapping["curve_kind"] == "LINE":
                            self.assertEqual(segment["curve_approximation_chord_error_mm"], 0.0)
                        self.assertEqual(len(segment["coordinates"]), 2)
                        for coordinate, parameter in (
                            (segment["coordinates"][0], segment["source_parameter_start"]),
                            (segment["coordinates"][-1], segment["source_parameter_end"]),
                        ):
                            fraction = (parameter - mapping["source_parameter_start"]) / (
                                mapping["source_parameter_end"] - mapping["source_parameter_start"]
                            )
                            expected = [
                                mapping["ring_start"][axis]
                                + fraction * (mapping["ring_end"][axis] - mapping["ring_start"][axis])
                                for axis in range(2)
                            ]
                            for actual_value, expected_value in zip(coordinate, expected):
                                self.assertAlmostEqual(actual_value, expected_value, delta=1e-8)
                        cursor = high
                    self.assertAlmostEqual(cursor, expected_end, delta=1e-9)

    def test_each_fixture_has_separate_hash_indexed_evidence_and_one_terminal_job(self):
        required = (
            "input-source.dxf",
            "g0-geometry.json",
            "g1-reconciled-geometry.json",
            "g0-report.json",
            "g0-network.dxf",
            "g1-generation-request.json",
            "g1-generation-result.json",
            "g1-result-envelope.json",
        )
        for case in G212_CASES:
            with self.subTest(fixture=case):
                record = self._completed_record(case)
                output_dir = record["output_dir"]
                manifest = record["manifest"]
                for name in required:
                    path = output_dir / name
                    self.assertTrue(path.is_file(), name)
                    self.assertEqual(
                        manifest["output_hashes"][name]["sha256"],
                        __import__("hashlib").sha256(path.read_bytes()).hexdigest(),
                    )
                self.assertTrue((output_dir / "job-messages.jsonl").is_file())
                self.assertTrue((output_dir / "generator-stdout.txt").is_file())
                self.assertTrue((output_dir / "generator-stderr.txt").is_file())
                messages = record["messages"]
                self.assertEqual(len(messages), 5)
                self.assertEqual(sum(1 for item in messages if item.get("status") in ("completed", "failed", "cancelled")), 1)
                self.assertEqual(messages[-1]["status"], "completed")
                self.assertEqual(manifest["transport_terminal_status"], "completed")
                self.assertEqual(manifest["transport_message_count"], 5)

    def test_four_fixture_diagnostic_results_never_promote_production_qa(self):
        for case in G212_CASES:
            with self.subTest(fixture=case):
                record = self._completed_record(case)
                result = record["result"]
                self.assertFalse(record["manifest"]["production_ready"])
                self.assertFalse(record["manifest"]["production_released"])
                self.assertEqual(result["qa"]["design"]["result"], "NOT VERIFIED")
                self.assertEqual(result["qa"]["fabrication"]["result"], "NOT VERIFIED")
                self.assertEqual(result["qa"]["delivery"]["result"], "NOT VERIFIED")
                self.assertEqual(result["input_binding"]["tolerance_policy_status"], "candidate")

    def test_g2_11_arc_only_scope_rejects_spline_before_g0_invocation(self):
        _, base, _ = build_native_generation_request("spline")
        with patch.dict(os.environ, {OUTPUT_ENV: "", "NSS_G2_GENERATION_TASK": "G2-11"}, clear=False):
            messages = handle_transport_request(base)
        lifecycle = _consume(base, messages)
        self.assertEqual(lifecycle.state, "failed")
        self.assertEqual(messages[-1]["error"]["code"], "G0_GENERATION_SCOPE_REJECTED")
        self.assertFalse(messages[-1]["error"]["details"]["generator_invoked"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
