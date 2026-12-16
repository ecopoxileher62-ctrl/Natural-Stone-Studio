import unittest
import json

from native_curve_audit import audit_all


class G2NativeCadCurveAuditTests(unittest.TestCase):
    def test_native_cad_source_hash_mapping_and_independent_curve_error(self):
        result = audit_all()
        self.assertEqual(result["case_count"], 4)
        self.assertTrue(result["all_source_hashes_match"])
        self.assertTrue(result["all_source_intervals_covered"])
        self.assertLessEqual(result["max_vertex_error_mm"], 1e-6)
        self.assertLessEqual(result["max_endpoint_error_mm"], 1e-6)
        self.assertLessEqual(result["max_chord_error_mm"], 0.01 + 1e-9)
        self.assertFalse(result["production_released"])
        print("G2-04 NATIVE CAD AUDIT " + json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
