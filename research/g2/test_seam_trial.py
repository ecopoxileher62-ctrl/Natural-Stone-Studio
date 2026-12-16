import unittest

from seam_trial import run_cases


class SeamTrialTest(unittest.TestCase):
    def test_complementary_faces_and_repeatability(self):
        results = run_cases()
        self.assertEqual(results, run_cases())
        result = results["complementary"]
        self.assertEqual(sum(result["face_areas_mm2"]), 960000)
        self.assertEqual(result["seam_sagitta_mm"], 48)
        for key in ("outside_mm2", "uncovered_mm2", "overlap_mm2", "area_error_mm2"):
            self.assertEqual(result[key], 0)

    def test_rejected_proposals_preserve_failure_coordinates(self):
        results = run_cases()
        expected = {
            "moved_node": "endpoint_mismatch",
            "crossing": "invalid_seam",
            "boundary_touch": "seam_hits_boundary",
            "collinear_vertices": "straight_internal_seam",
        }
        for name, failure in expected.items():
            with self.subTest(name=name):
                self.assertEqual(results[name]["failure"], failure)
                self.assertTrue(results[name]["coordinates_mm"])
