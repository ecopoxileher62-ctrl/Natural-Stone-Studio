"""G2-23 admission checks only; frozen generator must not be called."""
from copy import deepcopy
import json, os
from uuid import uuid5
from g0_execution_plan import G0_FIVE, STYLE_PROFILE_NAMESPACE
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fabrication_binding import make_request_envelope
from managed_g0_generation_runtime import (
    G0GenerationRuntimeError, preflight_managed_g0_generation,
    execute_managed_g0_generation,
)
from test_g2_managed_generation_runtime import _source, _request, _store, _worker, _env, _life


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
            ("stone_limits.minimum_neck_width_mm", lambda p: p["fabrication"]["stone_limits"].update(minimum_neck_width_mm=180)),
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

    def changed_request(self):
        profiles = json.loads((G0_FIVE/"profiles.json").read_text())
        digest = profiles["B"]["sha256"]
        def change(p):
            p["style"].update(source_image_sha256=digest, profile_id=str(uuid5(STYLE_PROFILE_NAMESPACE, "g0-style-profile:"+digest.lower())))
            p["parameters"]["seed"] = 44
            p["fabrication"]["stock_specs"] = [{"stock_id":"diagnostic-only","length_mm":1200,"width_mm":600,"height_mm":40,"usable_length_mm":1180,"usable_width_mm":580}]
        return self.modified(change)

    def test_requested_style_seed_and_stock_reach_native_admission(self):
        result = preflight_managed_g0_generation(self.changed_request(), asset_resolver=self.resolver)
        plan = result["plan"]
        self.assertEqual(plan["style_profile"]["style_key"], "B")
        self.assertEqual(plan["seed"],44)
        self.assertEqual(plan["net_stock_mm"],[1180.0,580.0])
        self.assertFalse(result["production_ready"])

    def test_negative_seed_remains_unsupported(self):
        request = self.modified(lambda p: p["parameters"].update(seed=-1))
        with self.assertRaises(G0GenerationRuntimeError) as caught:
            preflight_managed_g0_generation(request, asset_resolver=self.resolver)
        self.assertEqual(caught.exception.code, "G0_NATIVE_CONSTRAINTS_INVALID")

    def test_single_real_nonfixed_parameter_execution(self):
        if os.environ.get("NSS_G2_24_RUN_ONE_SHOT","0") != "1":
            self.skipTest("bounded new interface sample; explicit opt-in only")
        request = self.changed_request()
        root = Path(os.environ.get("NSS_G2_GENERIC_OUTPUT_DIR", str(Path(self.temp.name)/"g2-24-output")))
        root.mkdir(parents=True,exist_ok=True)
        messages = _worker(request, _env(Path(self.temp.name), self.resolver.manifest_sha256, root))
        life = _life(request, messages)
        self.assertEqual(life.state, "completed", json.dumps(messages[-1],ensure_ascii=False))
        result = messages[-1]["payload"]
        evidence = json.loads((root/"run-manifest.json").read_text())
        self.assertEqual(evidence["generator_invocation_count"],1)
        self.assertEqual(evidence["style"],"B")
        self.assertEqual(evidence["effective_seed"],44)
        self.assertEqual(evidence["net_stock_mm"],[1180.0,580.0])
        self.assertEqual(result["input_binding"]["request_sha256"],request["request_sha256"])
        self.assertFalse(evidence["production_released"])
        self.assertTrue((root/"g0-network.dxf").is_file())

    def limited_request(self):
        p=deepcopy(self.changed_request()["payload"])
        p["fabrication"]["stone_limits"]={"maximum_area_mm2":300000,"maximum_length_mm":1100,"maximum_width_mm":570,"minimum_effective_width_mm":200,"maximum_aspect_ratio":2.6}
        return make_request_envelope("generate",p,self.request["request_id"])

    def test_requested_limits_change_actual_planning(self):
        plan=preflight_managed_g0_generation(self.limited_request(), asset_resolver=self.resolver)["plan"]
        self.assertEqual(plan["generation_net_mm"],[1100.,570.])
        self.assertEqual(plan["piece_count_policy"],"G2_SIZE_CAPACITY_WITH_STYLE_DENSITY_V1")
        self.assertEqual(plan["stone_limits"]["maximum_area_mm2"],300000.)

    def test_single_real_size_limited_generation(self):
        if os.environ.get("NSS_G2_25_RUN_ONE_SHOT","0") != "1":
            self.skipTest("bounded G2-25 real sample; explicit opt-in only")
        request=self.limited_request()
        root=Path(os.environ.get("NSS_G2_GENERIC_OUTPUT_DIR",str(Path(self.temp.name)/"g2-25-output")))
        root.mkdir(parents=True,exist_ok=True)
        messages=_worker(request,_env(Path(self.temp.name),self.resolver.manifest_sha256,root))
        life=_life(request,messages)
        self.assertEqual(life.state,"completed",json.dumps(messages[-1],ensure_ascii=False))
        evidence=json.loads((root/"run-manifest.json").read_text())
        self.assertEqual(evidence["generator_invocation_count"],1)
        self.assertEqual(evidence["generation_net_mm"],[1100.,570.])
        size=evidence["stone_size_evidence"]
        self.assertEqual(size["trace"]["layout_calls"],1)
        self.assertGreater(size["trace"]["allocation_candidate_scores"],0)
        self.assertGreater(size["trace"]["joint_layout_gate_calls"],0)
        self.assertFalse(size["trace"]["actual_generated_faces"]["violations"])
        self.assertFalse(size["reconciled_faces"]["violations"])
        self.assertLessEqual(size["reconciled_faces"]["maximum_area_mm2"],300000.)
        self.assertFalse(evidence["production_released"])

    def test_unregistered_production_policy_stays_closed(self):
        def change(p):
            p["parameters"]["diagnostic_only"] = False
            p["tolerance_policy"]["status"] = "approved"
        with self.assertRaises(G0GenerationRuntimeError) as caught:
            preflight_managed_g0_generation(self.modified(change), asset_resolver=self.resolver)
        self.assertEqual(caught.exception.code, "TOLERANCE_POLICY_NOT_REGISTERED")
        self.assertEqual(caught.exception.details["generator_invocation_count"], 0)
