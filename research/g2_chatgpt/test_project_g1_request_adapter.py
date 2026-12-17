"""G2-22 package/request bridge tests. No positive generator execution."""
from copy import deepcopy
import io
import os
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

import ezdxf
from PIL import Image

import test_nssproj_asset_bundle as fixtures
from nssproj_asset_bundle import NSSProjectAssetBundle, NSSProjectAssetBundleError
from project_g1_request_adapter import build_project_requests, validate_project_boundary, ProjectRequestError
from g2_worker_process_adapter import G2WorkerProcessAdapter
from fabrication_binding import make_request_envelope
from g0_execution_plan import plan_g0_execution
from source_cad_ingestion import SourceCadIngestionError


def dxf(*, units=4, multiple=False):
    doc=ezdxf.new("R2018")
    doc.header["$INSUNITS"]=units
    doc.modelspace().add_lwpolyline([(0,0),(100,0),(100,100),(0,100)],close=True)
    if multiple:
        doc.modelspace().add_lwpolyline([(200,0),(300,0),(300,100),(200,100)],close=True)
    stream=io.StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")


class ProjectG1RequestTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.NSSProjectAssetBundleTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

    def package(self, *, change=None, cad=None, style=None):
        def actual_app_fields(p):
            r=p["regions"][0]
            r.update(code="R01", enabled=True, params={"joint_width_mm":0,"thickness_mm":30,"max_area_mm2":500000,"grade_control_mode":"style_priority"})
            r.pop("parameters",None)
            r.pop("status",None)
            b=p["boundaries"]["BND-001"]
            b.update(validation="PASS",issues=[],unsupported_entities=[])
            if change:
                change(p)
        path,_=self.fixture._make_package(cad_bytes=dxf() if cad is None else cad,style_bytes=style,project_mutator=actual_app_fields)
        return path

    def test_deterministic_payload_and_explicit_stock_metadata(self):
        with NSSProjectAssetBundle(self.package()) as bundle:
            rid=str(uuid4())
            first=build_project_requests(bundle,"REG-001",request_id=rid)
            second=build_project_requests(bundle,"REG-001",request_id=rid)
            self.assertEqual(first["generation_request"],second["generation_request"])
            p=first["generation_request"]["payload"]
            self.assertEqual(p["boundary"]["source_asset_sha256"],bundle.source_asset_for_boundary("BND-001").sha256)
            self.assertEqual(p["parameters"]["joint_width_mm"],0)
            self.assertEqual(p["fabrication"]["stock_specs"][0]["usable_length_mm"],1180)
            self.assertEqual(p["fabrication"]["stone_limits"]["maximum_area_mm2"],500000)
            self.assertFalse(first["evidence"]["supplier_document_verified"])
            plan=plan_g0_execution(first["generation_request"],source_asset_resolver=bundle.asset_resolver())
            self.assertIn("SUPPLIER_DOCUMENT_NOT_VERIFIED",plan["blockers"])
            self.assertFalse(plan["production_ready"])
            self.assertEqual(len(p["boundary"]["source_spans"]),4)

    def test_real_worker_boundary_and_production_negative(self):
        with NSSProjectAssetBundle(self.package()) as bundle:
            requests=build_project_requests(bundle,"REG-001")
            terminal=validate_project_boundary(bundle,requests)
            self.assertEqual(terminal["status"],"completed")
            self.assertEqual(terminal["payload"]["overall_validity"],"needs_review")
            self.assertEqual(terminal["payload"]["regions"][0]["source_mapping"],"complete")
            p=deepcopy(requests["generation_request"]["payload"])
            p["parameters"]["diagnostic_only"]=False
            # Keep negative-test evidence out of archived one-shot output dirs.
            env={k:v for k,v in os.environ.items() if k not in ("NSS_G2_GENERIC_OUTPUT_DIR","NSS_G2_GENERATION_OUTPUT_DIR")}
            adapter=G2WorkerProcessAdapter(environment=env,asset_root=bundle.asset_root,asset_manifest_sha256=bundle.manifest_sha256)
            result=adapter.generate(make_request_envelope("generate",p,str(uuid4())))
            self.assertEqual(result["error"]["code"],"GENERATION_REQUEST_SCHEMA_INVALID")
            self.assertEqual(result["error"]["details"]["generator_invocation_count"],0)

    def test_disabled_region_rejected(self):
        with NSSProjectAssetBundle(self.package(change=lambda p:p["regions"][0].update(enabled=False))) as bundle:
            with self.assertRaisesRegex(ProjectRequestError,"explicitly enabled"):
                build_project_requests(bundle,"REG-001")

    def test_stale_preview_rejected(self):
        def change(p):
            p["boundaries"]["BND-001"]["rings"][0]["points"][1]=[90,0]
        with NSSProjectAssetBundle(self.package(change=change)) as bundle:
            with self.assertRaises(ProjectRequestError) as c:
                build_project_requests(bundle,"REG-001")
            self.assertEqual(c.exception.code,"PROJECT_PREVIEW_SOURCE_MISMATCH")

    def test_declared_unit_conflict_rejected(self):
        with NSSProjectAssetBundle(self.package(cad=dxf(units=6))) as bundle:
            with self.assertRaises(SourceCadIngestionError) as c:
                build_project_requests(bundle,"REG-001")
            self.assertEqual(c.exception.code,"SOURCE_UNITS_MISMATCH")

    def test_multiple_outer_regions_select_only_the_matching_region(self):
        # A drawing with several disjoint outer regions is no longer refused
        # outright. The frozen multi-outer partitioner (G2-27) splits it into
        # independent outer regions with their exact native entities, and the
        # project region must match exactly one of them. Nothing is guessed:
        # the request stays bound to the original source digest and only
        # that region's own entities are selected.
        with NSSProjectAssetBundle(self.package(cad=dxf(multiple=True))) as bundle:
            with tempfile.TemporaryDirectory() as views:
                built = build_project_requests(bundle, "REG-001",
                                              native_view_directory=views)
                self.assertTrue(Path(built["native_view_path"]).is_file())
        request = built["generation_request"]
        boundary = request["payload"]["boundary"]
        self.assertEqual(len(boundary["regions"]), 1)
        self.assertEqual(len(boundary["source_asset_sha256"]), 64)
        # Only this region's own native entities and spans are carried; the
        # other outer region of the same drawing is not included.
        spans = boundary["source_spans"]
        entities = boundary["source_entities"]
        self.assertTrue(spans)
        self.assertTrue(entities)
        span_indices = {mapping["source_span_index"]
                        for mapping in boundary["regions"][0]["source_segment_mappings"]}
        self.assertTrue(span_indices)
        self.assertLessEqual(max(span_indices), len(spans) - 1)
        drawing = ezdxf.read(io.StringIO(dxf(multiple=True).decode("utf-8")))
        every_handle = {entity.dxf.handle for entity in drawing.modelspace()}
        selected_handles = {entity["handle"] for entity in entities}
        self.assertTrue(selected_handles)
        self.assertTrue(selected_handles <= every_handle)
        self.assertLess(len(selected_handles), len(every_handle))

    def test_a_region_that_matches_no_outer_region_is_still_rejected(self):
        # No guessing: a project region that does not match any outer
        # region of the drawing is refused.
        with NSSProjectAssetBundle(
            self.package(cad=dxf(multiple=True),
                         change=lambda p: p["boundaries"][p["regions"][0]["boundary_id"]]["rings"][0]["points"].append([999999.0, 999999.0]))
        ) as bundle:
            with tempfile.TemporaryDirectory() as views:
                with self.assertRaises(Exception) as c:
                    build_project_requests(bundle, "REG-001",
                                          native_view_directory=views)
        self.assertIn(getattr(c.exception, "code", ""), (
            "PROJECT_MULTI_OUTER_REGION_UNRESOLVED",
            "PROJECT_PREVIEW_SOURCE_MISMATCH",
            "PROJECT_REGION_TOPOLOGY_MISMATCH",
            "PROJECT_RING_POINT_INVALID",
        ))

    def test_unlearned_style_rejected(self):
        stream=io.BytesIO()
        Image.new("RGB",(1,1),(15,25,35)).save(stream,format="PNG")
        with NSSProjectAssetBundle(self.package(style=stream.getvalue())) as bundle:
            with self.assertRaises(NSSProjectAssetBundleError) as c:
                build_project_requests(bundle,"REG-001")
            self.assertEqual(c.exception.code,"STYLE_PROFILE_NOT_FOUND")

    def test_stock_net_exceeds_raw_rejected(self):
        with NSSProjectAssetBundle(self.package(change=lambda p:p["stock_specs"][0].update(usable_l_mm=1300))) as bundle:
            with self.assertRaises(ProjectRequestError) as c:
                build_project_requests(bundle,"REG-001")
            self.assertEqual(c.exception.code,"STOCK_NET_EXCEEDS_RAW")

    def test_missing_parameters_rejected(self):
        with NSSProjectAssetBundle(self.package(change=lambda p:p["regions"][0].pop("params"))) as bundle:
            with self.assertRaises(ProjectRequestError) as c:
                build_project_requests(bundle,"REG-001")
            self.assertEqual(c.exception.code,"PROJECT_PARAMETERS_MISSING")
