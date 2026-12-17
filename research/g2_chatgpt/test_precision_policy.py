import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator, ValidationError

from recompute_edge_sensitivity import compute_report

ROOT = Path(__file__).resolve().parents[2]
G0 = ROOT / "development/records"
G1 = ROOT / "architecture/G1"


class G2PrecisionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = compute_report()
        print("G2_EDGE_POLICY_REPORT_BEGIN")
        print(json.dumps(cls.report, ensure_ascii=False, sort_keys=True, indent=2))
        print("G2_EDGE_POLICY_REPORT_END")

    def test_sensitivity_patches_the_actual_counter_globals(self):
        self.assertEqual(self.report["candidate_grid"]["policy_count"], 12)
        self.assertEqual(len(self.report["results"]), 12)
        for result in self.report["results"]:
            self.assertEqual(result["applied_module_values"], {
                "ring_edges.WINDOW": result["merge_window_mm"],
                "ring_edges.TURN": result["min_turn_deg"],
                "semantic_geometry.DEFAULT_MERGE_WINDOW_MM": result["merge_window_mm"],
                "semantic_geometry.DEFAULT_MIN_TURN_DEG": result["min_turn_deg"],
            })
            for case in result["cases"].values():
                self.assertEqual(case["count_errors"], [])
        self.assertEqual(self.report["restored_module_values"], {
            "ring_edges.WINDOW": 140.0,
            "ring_edges.TURN": 0.15,
            "semantic_geometry.DEFAULT_MERGE_WINDOW_MM": 140.0,
            "semantic_geometry.DEFAULT_MIN_TURN_DEG": 0.15,
        })

    def test_legacy_six_policy_histogram_is_invalidated(self):
        legacy = self.report["legacy_sensitivity_assessment"]
        self.assertFalse(legacy["valid_for_parameter_sensitivity"])
        self.assertIn("never patches those globals", legacy["reason"])

    def test_g0_120m2_baseline_counts_match_archived_report(self):
        case = self.report["cases"]["G0-A-120m2-seed23"]
        self.assertEqual(case["face_count"], 761)
        self.assertEqual(case["baseline_histogram"], {5: 64, 6: 162, 7: 207, 8: 328})
        self.assertEqual(case["stored_report_histograms"]["circular_edges"], case["baseline_histogram"])
        self.assertTrue(case["baseline_matches_stored_circular_histogram"])
        self.assertNotEqual(case["stored_report_effective_histogram"], case["baseline_histogram"])
        self.assertEqual(case["baseline_over_eight_count"], 0)
        self.assertEqual(case["baseline_maximum_edges"], 8)

    def test_g0_61m2_baseline_counts_match_archived_report(self):
        case = self.report["cases"]["G0-A-61m2-seed23"]
        self.assertEqual(case["face_count"], 389)
        self.assertEqual(case["baseline_histogram"], {5: 35, 6: 81, 7: 110, 8: 163})
        self.assertEqual(case["stored_report_histograms"]["circular_edges"], case["baseline_histogram"])
        self.assertTrue(case["baseline_matches_stored_circular_histogram"])
        self.assertNotEqual(case["stored_report_effective_histogram"], case["baseline_histogram"])
        self.assertEqual(case["baseline_over_eight_count"], 0)
        self.assertEqual(case["baseline_maximum_edges"], 8)

    def test_original_bulge_nine_edge_case_is_not_clamped(self):
        baseline = next(
            x for x in self.report["results"]
            if (x["merge_window_mm"], x["min_turn_deg"]) == (140.0, 0.15)
        )
        original = baseline["cases"]["curve-bulge-corrected"]
        solved = baseline["cases"]["curve-bulge-solved"]
        self.assertEqual(original["maximum_edges"], 9)
        self.assertEqual(len(original["over_eight"]), 1)
        self.assertEqual(solved["maximum_edges"], 8)
        self.assertEqual(solved["over_eight"], [])

    def test_g1_keeps_hard_five_to_eight_effective_edge_gate(self):
        schema = json.loads((G1 / "schemas/generation-result.schema.json").read_text(encoding="utf-8"))
        example = json.loads((G1 / "examples/generation-result.valid.json").read_text(encoding="utf-8"))
        edge_schema = schema["$defs"]["face"]["properties"]["genuine_effective_edge_count"]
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
        self.assertEqual(policy["fields"]["intersection_tolerance_mm"]["candidate"], 0.000001)
        self.assertEqual(policy["fields"]["minimum_seam_length_mm"]["candidate"], 0.01)
        self.assertIn("separate style/visual short-seam quality gate", policy["fields"]["minimum_seam_length_mm"]["limitation"])
        self.assertEqual(policy["hard_gate"]["effective_edge_count_minimum"], 5)
        self.assertEqual(policy["hard_gate"]["effective_edge_count_maximum"], 8)
        edge = policy["semantic_edge_sensitivity"]
        self.assertFalse(edge["legacy_six_policy_report_valid"])
        self.assertEqual(edge["recomputed_policy_count"], 12)
        self.assertEqual(edge["g1_field_source"], "G0 report stones[].circular_edges")
        self.assertEqual(edge["baseline_policy"], {"merge_window_mm": 140, "min_turn_deg": 0.15})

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

    def test_dxf_noding_precision_is_diagnostic_only(self):
        data = json.loads((G0 / "G0-GROWTH/rim-fan/dxf-precision.json").read_text(encoding="utf-8"))
        self.assertEqual(data["precision_mm"], 0.000001)
        self.assertEqual(data["diagnostic_regions"], 18)
        self.assertTrue(data["dxf_readback_passed"])
        self.assertLess(data["max_area_delta_mm2"], 0.002)


if __name__ == "__main__":
    unittest.main()
