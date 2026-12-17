from copy import deepcopy
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabrication_binding import make_request_envelope
from g2_worker_process_adapter import G2WorkerProcessAdapter, G2WorkerTransportError
from native_boundary_runtime import build_native_generation_request


def capabilities_request():
    return make_request_envelope(
        "capabilities",
        {
            "schema_version": "1.0",
            "client": {"name": "G2 process adapter test", "version": "0.1.0", "build_sha": None},
            "supported_protocol_versions": ["1.0"],
            "required_operations": ["capabilities"],
        },
        str(uuid4()),
    )


class G2WorkerProcessAdapterTests(unittest.TestCase):
    def test_capabilities_uses_real_worker_and_reports_narrow_diagnostic_scope(self):
        adapter = G2WorkerProcessAdapter()
        payload = adapter.capabilities()

        self.assertEqual(payload["supported_operations"], ["capabilities", "validate_boundary", "generate"])
        self.assertTrue(payload["feature_flags"]["native_source_resolver"])
        self.assertTrue(payload["feature_flags"]["generic_managed_source_diagnostic_generation"])
        self.assertFalse(payload["feature_flags"]["production_generation"])
        self.assertEqual(adapter.last_run.operation, "capabilities")
        self.assertEqual(adapter.last_run.events[0]["event"], "job.started")
        self.assertEqual(adapter.last_run.status, "completed")
        self.assertIn("NOT VERIFIED", adapter.state_label())

    def test_candidate_tolerance_production_request_fails_before_g0_invocation(self):
        _, generation_request, _ = build_native_generation_request("arc")
        payload = deepcopy(generation_request["payload"])
        payload["parameters"]["diagnostic_only"] = False
        production_request = make_request_envelope(
            "generate", payload, generation_request["request_id"]
        )

        adapter = G2WorkerProcessAdapter()
        terminal = adapter.generate(production_request)

        self.assertEqual(terminal["status"], "failed")
        self.assertEqual(terminal["error"]["code"], "GENERATION_REQUEST_SCHEMA_INVALID")
        self.assertFalse(terminal["error"]["details"]["generator_invoked"])
        self.assertEqual(terminal["error"]["details"]["generator_invocation_count"], 0)
        self.assertEqual(adapter.last_run.operation, "generate")
        self.assertEqual(adapter.last_run.events[0]["event"], "job.started")
        self.assertEqual(adapter.last_run.status, "failed")

    def test_unsupported_operation_is_returned_without_mock_or_generator_fallback(self):
        request = make_request_envelope(
            "analyze_reference",
            {"schema_version": "1.0"},
            str(uuid4()),
        )
        adapter = G2WorkerProcessAdapter()
        run = adapter.run_request(request)

        self.assertEqual(run.status, "failed")
        self.assertEqual(run.terminal["error"]["code"], "OPERATION_NOT_SUPPORTED")
        self.assertEqual(run.terminal["error"]["details"]["generator_invoked"], False)

    def test_invalid_jcs_request_is_rejected_before_starting_worker(self):
        request = capabilities_request()
        request["request_sha256"] = "0" * 64
        adapter = G2WorkerProcessAdapter()

        with patch("g2_worker_process_adapter.subprocess.run") as process:
            with self.assertRaises(G2WorkerTransportError) as caught:
                adapter.run_request(request)
            process.assert_not_called()

        self.assertEqual(caught.exception.code, "INVALID_G1_REQUEST")
        self.assertFalse(caught.exception.details["worker_invoked"])

    def test_partial_host_asset_configuration_is_rejected_before_worker_start(self):
        with self.assertRaises(G2WorkerTransportError) as caught:
            G2WorkerProcessAdapter(environment={"NSS_ASSET_ROOT": "/tmp/nss-assets"})
        self.assertEqual(caught.exception.code, "ASSET_HOST_CONFIGURATION_INCOMPLETE")

    def test_malformed_worker_stdout_is_rejected(self):
        adapter = G2WorkerProcessAdapter(
            command=[sys.executable, "-c", "print('not-json')"],
            environment={},
        )
        with self.assertRaises(G2WorkerTransportError) as caught:
            adapter.run_request(capabilities_request())
        self.assertEqual(caught.exception.code, "WORKER_OUTPUT_INVALID_JSON")


if __name__ == "__main__":
    unittest.main(verbosity=2)
