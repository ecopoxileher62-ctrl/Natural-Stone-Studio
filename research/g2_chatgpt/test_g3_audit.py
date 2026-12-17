"""Regression cases for #75. No generator calls or vendor defaults."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json
import unittest
import uuid

from test_multi_outer_source import _dxf_bytes, _rect, _two_regions
from test_user_declared_input import _declaration
from test_g2_release import _seed23
from multi_outer_source import (
    MultiOuterError, build_multi_outer_boundaries, build_region_generate_requests,
    build_region_native_view, partition_source_loops, verify_region_native_view,
)
from native_boundary_runtime import _candidate_tolerance_policy, build_native_generation_request
from user_declared_input import assess_user_declared_input, UserDeclaredInputError
from g2_release import evaluate_geometry_gates, evaluate_release
from precision_release import load_approved_policy, register_into, PrecisionPolicyError
from g0_execution_plan import plan_g0_execution, G0ExecutionPlanError
from fabrication_binding import make_request_envelope

ARCHIVE = (Path(__file__).resolve().parents[2] / "development/records/G2-WORKBUDDY"
           / "G2-120M2-BASEMARK-20261217")


def archived(name):
    return json.loads((ARCHIVE / (name + ".json")).read_text(encoding="utf-8"))


def boundaries(source):
    return build_multi_outer_boundaries(source, project_id=str(uuid.uuid4()),
                                        boundary_revision=3, tolerance_policy=_candidate_tolerance_policy())


class CadTests(unittest.TestCase):
    def test_crossing_and_tangent(self):
        for left in (85, 100):
            with self.subTest(left=left), self.assertRaises(MultiOuterError):
                partition_source_loops(_dxf_bytes(lambda m: (
                    _rect(m, 0, 0, 100, 60), _rect(m, left, 10, 110, 30))))

    def test_curved_hole_grazing_edge(self):
        # The old 6 mm chords hide the circle crossing the top edge by 0.2 mm.
        with self.assertRaises(MultiOuterError):
            partition_source_loops(_dxf_bytes(lambda m: (
                _rect(m, 0, 0, 100, 60), m.add_circle((50, 40.2), 20))))

    def test_island_in_hole(self):
        source = _dxf_bytes(lambda m: (_rect(m, 0, 0, 100, 80),
                                      _rect(m, 10, 10, 90, 70), _rect(m, 20, 20, 80, 60)))
        result = boundaries(source)
        self.assertEqual([len(r["boundary_payload"]["regions"][0]["holes"])
                          for r in result["regions"]], [1, 0])

    def test_metre_source(self):
        def draw(m):
            m.doc.units = 6
            _rect(m, 10, 5, 12, 6)
            _rect(m, 14, 5, 15, 7)
        result = boundaries(_dxf_bytes(draw))
        self.assertEqual(result["partition"]["source_origin_mm"], [10000., 5000.])
        self.assertEqual(result["regions"][0]["outer_area_mm2"], 2000000.)
        matrix = result["regions"][1]["boundary_payload"]["source_to_project_transform"]["matrix_3x3"]
        self.assertEqual(matrix[0], [1000., 0., -10000.])

    def test_views_bound_to_source_and_unique_handles(self):
        src = _two_regions()
        region = boundaries(src)["regions"][0]
        handles = region["entity_handles"]
        view = build_region_native_view(src, handles)
        with self.assertRaises(MultiOuterError):
            verify_region_native_view(src, view, handles + handles[:1])
        with self.assertRaises(MultiOuterError):
            verify_region_native_view(src, view, handles,
                                      dict(region["boundary_payload"], source_asset_sha256="0" * 64))


class BindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.multi = boundaries(_two_regions())

    def test_project_and_request_identity(self):
        first = build_region_generate_requests(self.multi)["requests"][0]["generate_request"]
        bp = self.multi["regions"][0]["boundary_payload"]
        self.assertEqual(first["payload"]["project"]["id"], bp["project_id"])
        second = build_region_generate_requests(self.multi, project_revision=7)["requests"][0]["generate_request"]
        self.assertEqual(second["payload"]["project"]["revision"], 7)
        self.assertEqual(second["payload"]["boundary"]["revision"], 3)
        self.assertNotEqual(first["request_id"], second["request_id"])

    def test_no_seed_or_input_substitution(self):
        for kw in ({"seeds": []}, {"seeds": [True, 1]}, {"seeds": [2.5, 3]}, {"fabrication": {}}):
            with self.subTest(kw=kw), self.assertRaises(MultiOuterError):
                build_region_generate_requests(self.multi, **kw)

    def test_consistent_batch(self):
        for change in ("truncate", "project", "source"):
            other = deepcopy(self.multi)
            if change == "truncate":
                other["regions"].pop()
            else:
                bp = other["regions"][1]["boundary_payload"]
                if change == "project":
                    bp["project_id"] = str(uuid.uuid4())
                else:
                    bp["source_asset_sha256"] = "a" * 64
            with self.subTest(change=change), self.assertRaises(MultiOuterError):
                build_region_generate_requests(other)

    def test_user_input_reaches_g1(self):
        d = _declaration()
        d["stone_limits"].update(maximum_aspect_ratio=2.3, minimum_neck_width_mm=82)
        assessment = assess_user_declared_input(d)
        batch = build_region_generate_requests(self.multi, fabrication=assessment["fabrication"])
        for row in batch["requests"]:
            fab = row["generate_request"]["payload"]["fabrication"]
            self.assertEqual(fab["stone_limits"], d["stone_limits"])
            self.assertEqual(fab["stock_specs"][0]["usable_length_mm"], d["usable_length_mm"])

    def test_bad_user_inputs(self):
        for kw in ({"kerf_mm": -1}, {"allowance_mm": -1}, {"stock_id": False},
                   {"stone_limits": dict(_declaration()["stone_limits"], maximum_aspect_ratio=1)}):
            with self.subTest(kw=kw), self.assertRaises(UserDeclaredInputError):
                assess_user_declared_input(dict(_declaration(), **kw))


class ReleaseTests(unittest.TestCase):
    def test_incomplete_evidence(self):
        report, audit = _seed23()
        for r, a in ((dict(report, after={}), audit), (dict(report, faces=1), audit),
                     (dict(report, local_pass="false"), audit), (report, dict(audit, overlap_mm2=10)),
                     (report, dict(audit, **{"pass": "false"}))):
            with self.subTest(case=(r.get("faces"), a.get("overlap_mm2"), r["local_pass"], a["pass"])):
                self.assertFalse(evaluate_geometry_gates(r, a)["geometry_gates_pass"])

    def test_relabelled_old_report(self):
        args = (archived("basemark-summary"), _seed23()[0],
                assess_user_declared_input(_declaration()), archived("dxf-audit"))
        self.assertFalse(evaluate_release(*args)["g2_technical_pass"])

    def test_status_only_does_not_pass(self):
        args = (archived("basemark-summary"), archived("report"),
                {"user_input_completeness_status": "PASS"}, archived("dxf-audit"))
        self.assertFalse(evaluate_release(*args)["g2_technical_pass"])

    def test_policy_registration(self):
        fake = load_approved_policy()
        fake["values"]["closure_tolerance_mm"] = 50
        with self.assertRaises(PrecisionPolicyError):
            register_into({}, fake)

    def test_same_version_cannot_change_precision(self):
        _, request, _ = build_native_generation_request("arc")
        p = request["payload"]
        p["parameters"]["diagnostic_only"] = False
        p["tolerance_policy"] = load_approved_policy()
        p["tolerance_policy"]["values"]["area_conservation_tolerance_mm2"] = 500
        with patch("g0_execution_plan.APPROVED_TOLERANCE_POLICIES", register_into({})):
            with self.assertRaises(G0ExecutionPlanError) as caught:
                plan_g0_execution(make_request_envelope("generate", p, request["request_id"]))
            self.assertEqual(caught.exception.code, "TOLERANCE_POLICY_MISMATCH")


class DiagnosticIntegrationTests(unittest.TestCase):
    def test_archived_g3_source_and_declared_stock_reach_preflight(self):
        import os
        from tempfile import TemporaryDirectory
        from project_region_generation import _prepare
        from managed_g0_generation_runtime import NATIVE_VIEW_ENV, G0GenerationRuntimeError
        from test_g2_managed_generation_runtime import _store

        folder = ARCHIVE.parents[1] / "G3-WORKBUDDY" / "G2-27-MULTI-OUTER-DIAGNOSTIC-20261217"
        source = (folder / "source-multi-outer.dxf").read_bytes()
        multi = boundaries(source)
        _, template, _ = build_native_generation_request("arc")
        payload = template["payload"]
        args = {k: payload[k] for k in ("style", "parameters", "constraints", "execution")}
        fab = assess_user_declared_input(_declaration())["fabrication"]

        def requests():
            batch = build_region_generate_requests(multi, seeds=[43, 44], fabrication=fab, **args)
            return [row["generate_request"] for row in batch["requests"]]

        with TemporaryDirectory() as tmp, patch.dict(os.environ, {NATIVE_VIEW_ENV: "unrelated.dxf"}):
            resolver, _ = _store(Path(tmp), source)
            views = {r["region_id"]: folder / f"native-view-region-{i:03}.dxf"
                     for i, r in enumerate(multi["regions"], 1)}
            ready = _prepare(requests(), resolver, views)
            self.assertEqual(len(ready), 2)
            for _, _, result in ready:
                self.assertFalse(result["production_ready"])
                self.assertEqual(result["generator_invocation_count"], 0)
                self.assertEqual(result["plan"]["generation_net_mm"], [1100, 550])
            self.assertEqual(os.environ[NATIVE_VIEW_ENV], "unrelated.dxf")
            fab["stone_limits"]["minimum_neck_width_mm"] = 90
            with self.assertRaises(G0GenerationRuntimeError) as caught:
                _prepare(requests(), resolver, views)
            self.assertIn("stone_limits.minimum_neck_width_mm", caught.exception.details["unsupported_options"])

    def test_default_diagnostic_uses_registered_style_and_no_vendor_fixture(self):
        from g0_execution_plan import resolve_style_profile
        batch = build_region_generate_requests(boundaries(_two_regions()))
        for child in batch["requests"]:
            payload = child["generate_request"]["payload"]
            self.assertEqual(resolve_style_profile(payload["style"])["style_key"], "A")
            self.assertEqual(payload["fabrication"]["stock_specs"], [])
            self.assertEqual(payload["fabrication"]["stone_limits"], {})
            self.assertTrue(payload["parameters"]["diagnostic_only"])
