"""G2-23 admission checks only; frozen generator must not be called."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fabrication_binding import make_request_envelope
from managed_g0_generation_runtime import (
    G0GenerationRuntimeError, preflight_managed_g0_generation,
    execute_managed_g0_generation,
)
from test_g2_managed_generation_runtime import _source, _request, _store


class ManagedAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        raw = _source()
        cls.request = _request(raw)
        cls.resolver, _ = _store(Path(cls.temp.name), raw)

    def modified(self, change):
        p = deepcopy(self.request["payload"])
        change(p)
        return make_request_envelope("generate", p, self.request["request_id"])

    def test_supported_archived_input_admission_is_not_a_generation(self):
        with patch("managed_g0_generation_runtime.subprocess.run") as run:
            result = preflight_managed_g0_generation(self.request, asset_resolver=self.resolver)
            run.assert_not_called()
        self.assertEqual(result["diagnostic_admission"], "PASS")
        self.assertEqual(result["source_verification"]["source_span_coverage"], "PASS")
        self.assertFalse(result["production_ready"])
        self.assertEqual(result["generator_invocation_count"], 0)

    def test_unsupported_options_reject_preflight_and_execution(self):
        cases = (
            ("joint_width_mm", lambda p: p["parameters"].update(joint_width_mm=10)),
            ("grade_control_mode", lambda p: p["parameters"].update(grade_control_mode="enforce_targets")),
            ("style_strength", lambda p: p["parameters"].update(style_strength=0.5)),
            ("boundary_reorganization", lambda p: p["parameters"].update(boundary_reorganization="adaptive")),
            ("stone_limits.maximum_area_mm2", lambda p: p["fabrication"]["stone_limits"].update(maximum_area_mm2=500000)),
            ("process_policy_version", lambda p: p["fabrication"].update(process_policy_version="unverified")),
        )
        for expected, change in cases:
            with self.subTest(option=expected):
                request = self.modified(change)
                with patch("managed_g0_generation_runtime.subprocess.run") as run:
                    for invoke in (
                        lambda: preflight_managed_g0_generation(request, asset_resolver=self.resolver),
                        lambda: execute_managed_g0_generation(request, "test", asset_resolver=self.resolver),
                    ):
                        with self.assertRaises(G0GenerationRuntimeError) as caught:
                            invoke()
                        self.assertEqual(caught.exception.code, "G0_DIAGNOSTIC_OPTIONS_UNSUPPORTED")
                        self.assertIn(expected, caught.exception.details["unsupported_options"])
                        self.assertEqual(caught.exception.details["generator_invocation_count"], 0)
                    run.assert_not_called()

    def test_fixed_seed_scope_remains_closed(self):
        request = self.modified(lambda p: p["parameters"].update(seed=44))
        with self.assertRaises(G0GenerationRuntimeError) as caught:
            preflight_managed_g0_generation(request, asset_resolver=self.resolver)
        self.assertEqual(caught.exception.code, "G2_17_DIAGNOSTIC_SCOPE_REJECTED")
        self.assertEqual(caught.exception.details["generator_invocation_count"], 0)

    def test_unregistered_production_policy_stays_closed(self):
        def change(p):
            p["parameters"]["diagnostic_only"] = False
            p["tolerance_policy"]["status"] = "approved"
        with self.assertRaises(G0GenerationRuntimeError) as caught:
            preflight_managed_g0_generation(self.modified(change), asset_resolver=self.resolver)
        self.assertEqual(caught.exception.code, "TOLERANCE_POLICY_NOT_REGISTERED")
        self.assertEqual(caught.exception.details["generator_invocation_count"], 0)
