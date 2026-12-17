"""G2-26 real dual-region diagnostic: two separately placed instances of verified CAD."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4, uuid5

from fabrication_binding import make_request_envelope
from source_cad_ingestion import build_source_boundary_payload
from test_g2_managed_generation_runtime import _source, _request, _store, NS
from project_region_generation import generate_project_regions
from managed_g0_generation_runtime import place_verified_geometry
from g0_execution_plan import G0_FIVE, STYLE_PROFILE_NAMESPACE


class MultiRegionGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.raw=_source()
        cls.first=_request(cls.raw)
        cls.resolver,_=_store(Path(cls.temp.name)/"assets",cls.raw)

    def second(self, offset=5000):
        p=deepcopy(self.first["payload"])
        previous=p["boundary"]
        matrix=previous["source_to_project_transform"]["matrix_3x3"]
        origin=[-matrix[0][2]-offset,-matrix[1][2]]
        native=build_source_boundary_payload(self.raw,project_id=p["project"]["id"],
            boundary_revision=previous["revision"],tolerance_policy=p["tolerance_policy"],origin_mm=origin)
        region=native["regions"][0]
        region["id"]=str(uuid5(NS,"g2-26-region-two"))
        for mapping in region["source_segment_mappings"]:
            mapping["id"]=str(uuid5(NS,"g2-26:"+str(mapping["id"])))
            mapping["curve_approximation_chord_error_mm"]=min(0.005,mapping["curve_approximation_chord_error_mm"]+1e-7)
        native["source_to_project_transform"]["transform_id"]="g2-26-region-two-transform"
        for key in ("regions","source_entities","source_spans","source_to_project_transform"):
            previous[key]=native[key]
        profiles=json.loads((G0_FIVE/"profiles.json").read_text())
        digest=profiles["B"]["sha256"]
        p["style"].update(source_image_sha256=digest,profile_id=str(uuid5(STYLE_PROFILE_NAMESPACE,"g0-style-profile:"+digest.lower())))
        p["parameters"]["seed"]=44
        p["fabrication"]["stock_specs"]=[{"stock_id":"diagnostic-only","length_mm":1200,"width_mm":600,"height_mm":40,"usable_length_mm":1180,"usable_width_mm":580}]
        return make_request_envelope("generate",p,str(uuid4()))

    def test_geometry_translation_not_native_mutation(self):
        g={"origin_mm":[10,20],"edges":[{"points":[[0,0],[1,2]]}]}
        result=place_verified_geometry(g,{"native_domain_origin_mm":[10,20],"source_project_origin_mm":[-90,20]})
        self.assertEqual(result["edges"][0]["points"],[[100,0],[101,2]])
        self.assertEqual(g["edges"][0]["points"],[[0,0],[1,2]])

    def test_overlap_fails_before_any_generation(self):
        with TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError,"overlap or touch"):
                generate_project_regions([self.first,self.second(0)],asset_resolver=self.resolver,output_directory=folder)
            failure=json.loads((Path(folder)/"batch-failure.json").read_text())
            self.assertEqual(failure["generator_invocation_count"],0)
            self.assertFalse((Path(folder)/"combined-network.dxf").exists())

    def test_two_actual_regions(self):
        if os.environ.get("NSS_G2_26_RUN_ONE_SHOT")!="1":
            self.skipTest("bounded G2-26 actual multi-region run, opt-in only")
        root=Path(os.environ["NSS_G2_26_OUTPUT_DIR"])
        result=generate_project_regions([self.first,self.second()],asset_resolver=self.resolver,output_directory=root)
        self.assertEqual(result["generator_invocation_count"],2)
        self.assertEqual(len(result["regions"]),2)
        self.assertEqual(result["seams"],result["layer_counts"]["OF-填充"])
        self.assertFalse(result["production_released"])
        self.assertTrue((root/"combined-network.dxf").is_file())
        first=json.loads((root/"region-001/g1-generation-result.json").read_text())
        second=json.loads((root/"region-002/g1-generation-result.json").read_text())
        self.assertLess(max(n["x_mm"] for n in first["geometry"]["nodes"]),min(n["x_mm"] for n in second["geometry"]["nodes"]))
