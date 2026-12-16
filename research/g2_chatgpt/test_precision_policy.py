import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[2]
G0 = ROOT / "development/records"
G1 = ROOT / "architecture/G1"


class G2PrecisionEvidenceTests(unittest.TestCase):
    def test_semantic_edge_sensitivity_is_stable_on_stored_fixtures(self):
        data = json.loads((G0 / "G0-LIVE-REGION/edge_policy_sensitivity.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["candidates"]), 6)
        self.assertEqual(
            {(x["merge_window_mm"], x["min_turn_deg"]) for x in data["candidates"]},
            {(140.0, 0.15), (140.0, 0.10), (140.0, 0.20), (120.0, 0.15), (160.0, 0.15), (100.0, 0.15)},
        )
        case_names = list(data["candidates"][0]["cases"])
        self.assertEqual(len(case_names), 8)
        for name in case_names:
            baseline = data["candidates"][0]["cases"][name]["histogram"]
            self.assertTrue(all(x["cases"][name]["histogram"] == baseline for x in data["candidates"]))
        for candidate in data["candidates"]:
            self.assertEqual(candidate["cases"]["bulge"]["over_eight_count"], 1)
            self.assertEqual(candidate["cases"]["bulge"]["max_edges"], 9)
            self.assertEqual(candidate["cases"]["bulge_solved"]["over_eight_count"], 0)
            self.assertEqual(candidate["cases"]["bulge_solved"]["max_edges"], 8)

    def test_g1_keeps_hard_five_to_eight_effective_edge_gate(self):
        schema = json.loads((G1 / "schemas/generation-result.schema.json").read_text(encoding="utf-8"))
        example = json.loads((G1 / "examples/generation-result.valid.json").read_text(encoding="utf-8"))
        edge_schema = schema["properties"]["geometry"]["properties"]["faces"]["items"]["properties"]["genuine_effective_edge_count"]
        self.assertEqual(edge_schema["minimum"], 5)
        self.assertEqual(edge_schema["maximum"], 8)
        changed = json.loads(json.dumps(example))
        changed["geometry"]["faces"][0]["genuine_effective_edge_count"] = 9
        with self.assertRaises(ValidationError):
            Draft202012Validator(schema).validate(changed)

    def test_candidate_policy_does_not_promote_unresolved_values(self):
        policy = json.loads((ROOT / "research/g2_chatgpt/precision-candidate-evidence.json").read_text(encoding="utf-8"))
        self.assertEqual(policy["status"], "candidate_not_approved")
        self.assertFalse(policy["production_approved"])
        self.assertIsNone(policy["fields"]["intersection_tolerance_mm"]["candidate"])
        self.assertIsNone(policy["fields"]["minimum_seam_length_mm"]["candidate"])
        self.assertEqual(policy["hard_gate"]["effective_edge_count_minimum"], 5)
        self.assertEqual(policy["hard_gate"]["effective_edge_count_maximum"], 8)

    def test_native_curve_precision_sources_are_explicit(self):
        native = (G0 / "G0-LIVE-REGION/native.py").read_text(encoding="utf-8")
        regions = (G0 / "G0-LIVE-REGION/regions.py").read_text(encoding="utf-8")
        curves = (G0 / "G0-LIVE-REGION/CURVES.md").read_text(encoding="utf-8")
        self.assertIn("JOIN=1e-7", native)
        self.assertIn("FINE=.01", native)
        self.assertIn("EPS=2e-5", regions)
        self.assertIn("drift<1e-6", regions)
        self.assertIn("delta<1e-5", regions)
        self.assertIn("overlap<1e-5", regions)
        self.assertIn("端点容差 1e-7 mm", curves)
        self.assertIn("0.01 mm 弦差控制", curves)

    def test_dxf_noding_precision_is_labeled_diagnostic_only(self):
        data = json.loads((G0 / "G0-GROWTH/rim-fan/dxf-precision.json").read_text(encoding="utf-8"))
        self.assertEqual(data["precision_mm"], 0.000001)
        self.assertEqual(data["diagnostic_regions"], 18)
        self.assertTrue(data["dxf_readback_passed"])
        self.assertLess(data["max_area_delta_mm2"], 0.002)


if __name__ == "__main__":
    unittest.main()
