import unittest

from piece_fit_audit import audit_archived_120m2, assert_g1_stock_height_is_mandatory


class G2ArchivedPieceFitAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = audit_archived_120m2()

    def test_all_761_archived_faces_reconstruct_and_bind_to_report_order(self):
        self.assertEqual(self.result["face_count"], 761)
        self.assertEqual(self.result["valid_face_polygons"], 761)
        self.assertEqual(self.result["report_face_order_area_binding"], "PASS")
        self.assertLessEqual(self.result["max_face_area_delta_mm2"], 0.05)

    def test_all_faces_reproduce_raw_1200x600_stock_fit(self):
        self.assertEqual(self.result["raw_stock_mm"], [1200.0, 600.0])
        self.assertEqual(self.result["raw_stock_fit"]["passed"], 761)
        self.assertEqual(self.result["raw_stock_fit"]["failed"], 0)
        self.assertEqual(self.result["stored_raw_fit_reproduced"], 761)
        for delta in self.result["max_metric_deltas"].values():
            self.assertLessEqual(delta, 1e-7)

    def test_all_faces_reproduce_historical_1170x570_net_fit(self):
        self.assertEqual(self.result["net_stock_mm"], [1170.0, 570.0])
        self.assertEqual(self.result["net_stock_fit"]["passed"], 761)
        self.assertEqual(self.result["net_stock_fit"]["failed"], 0)
        self.assertEqual(self.result["stored_net_fit_reproduced"], 761)

    def test_all_effective_widths_meet_200mm_floor(self):
        self.assertEqual(self.result["effective_width_floor_mm"], 200.0)
        self.assertEqual(self.result["effective_width_passed"], 761)
        self.assertGreaterEqual(self.result["minimum_effective_width_mm"], 200.0)

    def test_g1_piece_fit_is_not_promoted_without_real_stock_height(self):
        assert_g1_stock_height_is_mandatory()
        self.assertTrue(self.result["g1_stock_spec_requires_height_mm"])
        self.assertFalse(self.result["archived_stock_height_present"])
        self.assertFalse(self.result["g1_piece_fit_request_ready"])

    def test_original_120m2_cad_provenance_remains_not_verified(self):
        self.assertEqual(self.result["source_provenance"], "NOT VERIFIED")
        self.assertTrue(self.result["diagnostic_only"])
        self.assertFalse(self.result["g0_generator_invoked"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
