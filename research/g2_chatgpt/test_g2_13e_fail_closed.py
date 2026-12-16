"""G2-13E cross-gate regression for missing production provenance and evidence.

Uses only frozen G0 artifacts and existing diagnostic request fixtures.
Never invokes a generator or promotes a diagnostic result.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research" / "g2_chatgpt"))

from g0_bridge import MissingProvenanceError, build_g1_boundary, load_case
from native_boundary_runtime import build_native_generation_request
from g0_execution_plan import (
    APPROVED_TOLERANCE_POLICIES,
    G0ExecutionPlanError,
    plan_g0_execution,
)
from fabrication_binding import assess_fabrication_request, make_request_envelope


G0 = ROOT / "development" / "records"


class G213EProductionFailClosedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geometry, cls.report = load_case(
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json",
            G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json",
        )
        _, cls.arc_envelope, cls.arc_evidence = build_native_generation_request("arc")

    def test_seed23_without_original_cad_provenance_cannot_build_g1_boundary(self):
        with self.assertRaises(MissingProvenanceError):
            build_g1_boundary(self.geometry, self.report)

    def test_unknown_original_source_sha_fails_execution_preflight(self):
        payload = deepcopy(self.arc_envelope["payload"])
        payload["boundary"]["source_asset_sha256"] = "f" * 64
        request = make_request_envelope(
            "generate", payload, self.arc_envelope["request_id"]
        )
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(request)
        self.assertEqual(caught.exception.code, "SOURCE_ASSET_NOT_FOUND")

    def test_nonapproved_tolerance_and_supplier_document_remain_hard_blockers(self):
        self.assertEqual(APPROVED_TOLERANCE_POLICIES, {})
        policy = json.loads((ROOT / "research/g2_chatgpt/precision-candidate-evidence.json").read_text(encoding="utf-8"))
        self.assertEqual(policy["status"], "candidate_not_approved")
        self.assertFalse(policy["production_approved"])
        plan = plan_g0_execution(self.arc_envelope)
        self.assertNotEqual(plan["tolerance_policy_status"], "approved")
        self.assertFalse(plan["production_ready"])
        self.assertFalse(plan["generator_invoked"])
        self.assertIn("NO_APPROVED_TOLERANCE_POLICY", plan["blockers"])
        self.assertIn("SUPPLIER_DOCUMENT_NOT_VERIFIED", plan["blockers"])

    def test_missing_vendor_stock_document_and_limits_never_pass(self):
        assessment = assess_fabrication_request({
            "spec_revision": 1,
            "process_policy_version": None,
            "stock_specs": [],
            "stone_limits": {},
        })
        self.assertEqual(assessment["input_completeness_status"], "NOT VERIFIED")
        self.assertEqual(assessment["vendor_data_status"], "NOT VERIFIED")
        self.assertEqual(assessment["stone_limits_status"], "NOT VERIFIED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
