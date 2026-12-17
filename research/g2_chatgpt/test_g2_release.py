"""G2 release evaluator tests, using archived verified fixtures as inputs."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from g2_release import ReleaseEvalError, evaluate_geometry_gates, evaluate_release
from precision_release import load_approved_policy

ROOT = Path(__file__).resolve().parents[2]
LARGE = ROOT / "development" / "records" / "G0-FIVE-JUNCTIONS" / "large"


def _seed23():
    return (
        json.loads((LARGE / "A-120m2-seed23-report.json").read_text(encoding="utf-8")),
        json.loads((LARGE / "A-120m2-seed23-dxf-audit.json").read_text(encoding="utf-8")),
    )


def _user_ok():
    from test_user_declared_input import _declaration
    from user_declared_input import assess_user_declared_input
    return assess_user_declared_input(_declaration())


class GeometryGateTests(unittest.TestCase):
    def test_seed23_real_report_passes_all_geometry_gates(self):
        report, audit = _seed23()
        result = evaluate_geometry_gates(report, audit)
        self.assertTrue(result["geometry_gates_pass"], result)
        self.assertEqual(result["failed_gates"], [])
        self.assertEqual(result["faces"], 761)
        self.assertEqual(result["over_eight_count"], 0)
        self.assertEqual(result["under_five_count"], 0)

    def test_over_eight_blocks_release(self):
        report, audit = _seed23()
        report["stones"][0]["circular_edges"] = 9
        result = evaluate_geometry_gates(report, audit)
        self.assertFalse(result["geometry_gates_pass"])
        self.assertIn("effective_edges_max8", result["failed_gates"])

    def test_failed_dxf_audit_blocks_release(self):
        report, _ = _seed23()
        result = evaluate_geometry_gates(report, {"pass": False})
        self.assertIn("dxf_structural_audit", result["failed_gates"])


class ReleaseDecisionTests(unittest.TestCase):
    def _basemark(self, **overrides):
        base = {
            "basemark_id": "G2-BASEMARK-test", "not_seed23": True,
            "generator_local_pass": True, "dxf_audit_pass": True,
            "dxf_audit": _seed23()[1],
        }
        base.update(overrides)
        return base

    def test_full_evidence_passes_g2(self):
        folder = LARGE.parents[1] / "G2-WORKBUDDY" / "G2-120M2-BASEMARK-20261217"
        summary, report, audit = (json.loads((folder / name).read_text(encoding="utf-8"))
                                  for name in ("basemark-summary.json", "report.json", "dxf-audit.json"))
        decision = evaluate_release(summary, report, _user_ok(), audit)
        self.assertTrue(decision["g2_technical_pass"], decision)
        self.assertEqual(decision["decision"], "PASS")
        self.assertEqual(decision["blockers"], [])
        self.assertFalse(decision["production_released"])
        self.assertIn("SHARED_SEAM_QUALITY_NOT_VERIFIED", decision["product_blockers"])
        self.assertEqual(decision["shared_seam_readback"]["failures"]["PURE_STRAIGHT_SEAM"], 41)

    def test_missing_user_input_blocks(self):
        report, audit = _seed23()
        u = dict(_user_ok(), user_input_completeness_status="NOT VERIFIED")
        decision = evaluate_release(self._basemark(), report, u, audit)
        self.assertFalse(decision["g2_technical_pass"])
        self.assertIn("USER_INPUT_INCOMPLETE", decision["blockers"])

    def test_seed23_relabel_attempt_blocks(self):
        report, audit = _seed23()
        decision = evaluate_release(self._basemark(not_seed23=False), report, _user_ok(), audit)
        self.assertIn("INDEPENDENT_120M2_BASEMARK_NOT_VERIFIED", decision["blockers"])

    def test_approved_policy_reference_is_bound(self):
        report, audit = _seed23()
        decision = evaluate_release(self._basemark(), report, _user_ok(), audit)
        self.assertEqual(decision["tolerance_policy"]["policy_id"], "NSS-G2-PRECISION-APPROVED")
        self.assertEqual(decision["tolerance_policy"]["version"], "1.0.0")
        self.assertEqual(len(decision["tolerance_policy"]["sha256"]), 64)


if __name__ == "__main__":
    unittest.main(verbosity=2)
