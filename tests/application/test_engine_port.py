from __future__ import annotations

import unittest

from ._bootstrap import REPO_ROOT  # noqa: F401
from nss_app.domain.canon import CANONICALIZATION_ID
from nss_app.domain.engine_port import EnvelopeError, MockEngineAdapter, build_request, verify_request


class EnginePortTests(unittest.TestCase):
    def test_request_digest_binding(self) -> None:
        request = build_request("generate", {"project_id": "P1", "seed": 42}, request_id="REQ-1")
        self.assertEqual(request["protocol_version"], "1.0")
        self.assertEqual(len(request["request_sha256"]), 64)
        self.assertTrue(verify_request(request))
        tampered = dict(request)
        tampered["payload"] = {"project_id": "P1", "seed": 43}
        self.assertFalse(verify_request(tampered))

    def test_mock_never_claims_real_results(self) -> None:
        adapter = MockEngineAdapter()
        caps = adapter.capabilities()
        self.assertTrue(caps["result"]["feature_flags"]["mock"])
        self.assertFalse(caps["result"]["feature_flags"]["production_engine_available"])
        self.assertEqual(caps["result"]["verification"], "NOT VERIFIED")
        result = adapter.generate(build_request("generate", {"project_id": "P1"}))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"]["code"], "ENGINE_NOT_AVAILABLE_MOCK")
        self.assertTrue(all(v == "NOT VERIFIED" for v in result["gate_states"].values()))
        with self.assertRaises(EnvelopeError):
            adapter.generate({"protocol_version": "1.0", "request_id": "x", "operation": "generate", "request_sha256": "bad", "payload": {}})

    def test_canonicalization_identity_is_disclosed(self) -> None:
        self.assertIn(CANONICALIZATION_ID, ("RFC8785-JCS", "LOCAL-DETERMINISTIC-JSON-v1"))


if __name__ == "__main__":
    unittest.main()
