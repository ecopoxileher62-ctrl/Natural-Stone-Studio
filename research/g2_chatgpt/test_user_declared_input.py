"""G2 closeout tests: user-declared parameters and approved tolerance policy.

Owner ruling 2026-12-17: vendor stock/processing parameters are entered by the
user, not pre-set, and are not a prerequisite for general software technical
release. Missing required inputs must never be silently guessed.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from user_declared_input import (
    UserDeclaredInputError,
    assess_user_declared_input,
    build_user_declared_fabrication,
)
from precision_release import load_approved_policy, approved_policy_key

ROOT = Path(__file__).resolve().parents[2]


def _declaration():
    return {
        "spec_revision": 1,
        "process_policy_version": "user-declared-1.0",
        "stock_id": "USER-STOCK-01",
        "length_mm": 1200.0, "width_mm": 600.0, "height_mm": 100.0,
        "kerf_mm": 5.0, "allowance_mm": 10.0,
        "usable_length_mm": 1170.0, "usable_width_mm": 570.0,
        "usable_height_mm": 60.0, "finished_thickness_mm": 30.0,
        "quantity_available": 240,
        "process": "diamond_saw", "cutting_directions": ["X", "Y"],
        "allow_rotation": True, "allow_mirror": False,
        "vendor": "用户在项目中录入的厂家", "specification_code": "USER-SPEC-A",
        "stone_limits": {
            "maximum_area_mm2": 400000.0, "maximum_length_mm": 1100.0,
            "maximum_width_mm": 550.0, "minimum_effective_width_mm": 200.0,
        },
    }


class UserDeclaredInputTests(unittest.TestCase):
    def test_complete_user_input_is_accepted_and_completeness_passes(self):
        result = assess_user_declared_input(_declaration())
        self.assertEqual(result["parameter_origin"], "user_declared")
        self.assertEqual(result["user_input_completeness_status"], "PASS")
        self.assertEqual(result["user_missing_fields"], [])
        self.assertEqual(result["user_failures"], [])
        self.assertEqual(result["stone_limits_status"], "PASS")

    def test_vendor_bytes_are_independent_not_a_software_release_gate(self):
        result = assess_user_declared_input(_declaration())
        self.assertEqual(result["vendor_data_status"], "NOT VERIFIED")
        self.assertTrue(any("vendor" in f for f in result["vendor_only_missing_fields"]))

    def test_missing_required_input_is_rejected_not_guessed(self):
        for key in ("usable_width_mm", "finished_thickness_mm", "kerf_mm", "vendor", "specification_code"):
            decl = _declaration()
            decl.pop(key)
            with self.subTest(missing=key), self.assertRaises(UserDeclaredInputError) as caught:
                assess_user_declared_input(decl)
            self.assertEqual(caught.exception.code, "MISSING_REQUIRED_INPUT")

    def test_no_legacy_derivation_for_usable_net(self):
        decl = _declaration()
        decl.pop("usable_length_mm")
        with self.assertRaises(UserDeclaredInputError) as caught:
            assess_user_declared_input(decl)
        self.assertEqual(caught.exception.code, "MISSING_REQUIRED_INPUT")

    def test_2d_net_fit_against_gross_is_enforced(self):
        decl = _declaration()
        decl["usable_length_mm"] = 1300.0  # > gross 1200
        with self.assertRaises(UserDeclaredInputError) as caught:
            assess_user_declared_input(decl)
        self.assertEqual(caught.exception.code, "USABLE_EXCEEDS_GROSS")

    def test_thickness_within_usable_height_is_enforced(self):
        decl = _declaration()
        decl["finished_thickness_mm"] = 70.0  # > usable height 60
        with self.assertRaises(UserDeclaredInputError) as caught:
            assess_user_declared_input(decl)
        self.assertEqual(caught.exception.code, "THICKNESS_EXCEEDS_USABLE")

    def test_invalid_range_and_flags_rejected(self):
        for key, value, code in (
            ("length_mm", -1.0, "NONPOSITIVE"),
            ("quantity_available", 0, "INVALID_QUANTITY"),
            ("cutting_directions", [], "INVALID_DIRECTIONS"),
            ("allow_rotation", "yes", "INVALID_FLAGS"),
        ):
            decl = _declaration()
            decl[key] = value
            with self.subTest(key=key), self.assertRaises(UserDeclaredInputError) as caught:
                assess_user_declared_input(decl)
            self.assertEqual(caught.exception.code, code)

    def test_declaration_digest_is_stable_and_fabrication_is_bound(self):
        a = assess_user_declared_input(_declaration())
        b = assess_user_declared_input(_declaration())
        self.assertEqual(a["user_declaration_sha256"], b["user_declaration_sha256"])
        self.assertEqual(len(a["user_declaration_sha256"]), 64)
        fab = build_user_declared_fabrication(_declaration())
        self.assertEqual(fab["stock_specs"][0]["parameter_origin"], "user_declared")
        self.assertEqual(a["fabrication_sha256"], b["fabrication_sha256"])


class ApprovedToleranceTests(unittest.TestCase):
    def test_approved_policy_loads_with_nine_values_and_approved_status(self):
        policy = load_approved_policy()
        self.assertEqual(policy["status"], "approved")
        self.assertTrue(policy["production_approved"])
        self.assertEqual(len(policy["values"]), 9)

    def test_approved_values_match_adjudicated_candidates_no_loosening(self):
        policy = load_approved_policy()
        expected = {
            "coordinate_snap_grid_mm": 0.000001,
            "endpoint_join_tolerance_mm": 0.0000001,
            "curve_approximation_chord_error_mm": 0.01,
            "closure_tolerance_mm": 0.000001,
            "intersection_tolerance_mm": 0.000001,
            "area_conservation_tolerance_mm2": 0.00001,
            "semantic_edge_angle_threshold_deg": 0.15,
            "semantic_edge_merge_window_mm": 140,
            "minimum_seam_length_mm": 0.01,
        }
        self.assertEqual(policy["values"], expected)

    def test_approved_key_is_policy_id_and_version(self):
        policy = load_approved_policy()
        self.assertEqual(approved_policy_key(policy), ("NSS-G2-PRECISION-APPROVED", "1.0.0"))

    def test_hard_gates_preserved(self):
        policy = load_approved_policy()
        gates = policy["scope_and_limits"]["hard_gates_unchanged"]
        joined = " ".join(gates)
        self.assertIn(">= 5", joined)
        self.assertIn("<= 8", joined)


if __name__ == "__main__":
    unittest.main(verbosity=2)
