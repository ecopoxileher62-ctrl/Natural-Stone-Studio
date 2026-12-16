from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from uuid import UUID, uuid5
import ezdxf
from fabrication_binding import make_request_envelope
from g0_execution_plan import G0ExecutionPlanError, plan_g0_execution, read_source_asset_bytes
from g0_generation_runtime import FIXED_FIXTURES
from job_lifecycle import EngineJobLifecycle
from native_boundary_runtime import ROOT, _candidate_tolerance_policy, build_native_generation_request
from source_cad_ingestion import build_source_boundary_payload
from vendor_asset_resolver import NSSAssetResolver

NS=UUID("fb7a5e3a-0c9c-4c14-a85a-8b7d70c6a02a")
HOLE_SHA="7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48"
WORKER=ROOT/"research/g2_chatgpt/native_boundary_runtime.py"
OUT_ENV="NSS_G2_GENERIC_OUTPUT_DIR"

def _worker(request,env):
    p=subprocess.run([sys.executable,str(WORKER)],input=json.dumps(request,ensure_ascii=False,allow_nan=False)+"\n",capture_output=True,text=True,timeout=120,env=env,cwd=ROOT)
    if p.returncode: raise AssertionError(f"worker exit {p.returncode}: {p.stderr[-3000:]}")
    if p.stderr.strip(): raise AssertionError(p.stderr[-3000:])
    return [json.loads(x) for x in p.stdout.splitlines() if x.strip()]

def _life(request,messages):
    life=EngineJobLifecycle(request); life.accept(messages[0])
    for event in messages[1:-1]: life.record_event(event)
    if messages[-1]["status"]=="completed": life.complete(messages[-1])
    else: life.fail(messages[-1])
    return life

def _source():
    _,raw=read_source_asset_bytes(HOLE_SHA); doc=ezdxf.read(StringIO(raw.decode("utf-8")))
    if "G2_17_MANAGED_DIAGNOSTIC" not in doc.layers: doc.layers.new("G2_17_MANAGED_DIAGNOSTIC")
    stream=StringIO(); doc.write(stream); value=stream.getvalue().encode("utf-8")
    if sha256(value).hexdigest() in FIXED_FIXTURES: raise AssertionError("managed SHA collided with fixed fixture")
    return value

def _request(raw):
    digest=sha256(raw).hexdigest(); _,template,_=build_native_generation_request("hole")
    policy=_candidate_tolerance_policy(); policy["values"]["curve_approximation_chord_error_mm"]=0.005
    project=str(uuid5(NS,"g2-17-project|"+digest))
    imported=build_source_boundary_payload(raw,project_id=project,boundary_revision=1,tolerance_policy=policy)
    if len(imported["regions"]) != 1 or len(imported["regions"][0]["holes"]) != 1:
        raise AssertionError("G2-17 managed hole fixture must contain exactly one connected region and one contained hole")
    for ri,region in enumerate(imported["regions"]):
        region["id"]=str(uuid5(NS,f"g2-17-region|{digest}|{ri}"))
        for m in region["source_segment_mappings"]:
            measured=float(m["curve_approximation_chord_error_mm"]); m["curve_approximation_chord_error_mm"]=min(0.005,measured+1e-7)
            m["id"]=str(uuid5(NS,f"g2-17-map|{digest}|{m['ring_role']}|{m['ring_index']}|{m['segment_index']}"))
    b={"revision":1,"source_asset_sha256":digest,"regions":imported["regions"],"preserve_external_boundary":True,
       "source_units":imported["source_units"],"source_to_project_transform":imported["source_to_project_transform"],
       "source_entities":imported["source_entities"],"source_spans":imported["source_spans"]}
    p=deepcopy(template["payload"]); p["project"]["id"]=project; p["boundary"]=b; p["tolerance_policy"]=policy
    p["parameters"]["seed"]=43; p["parameters"]["diagnostic_only"]=True
    return make_request_envelope("generate",p,str(uuid5(NS,"g2-17-generate|"+digest)))

def _store(root,raw):
    d=root/"cad"; d.mkdir(parents=True,exist_ok=True); path=d/"managed.dxf"; path.write_bytes(raw)
    m={"schema_version":"1.0","assets":[{"uri":"nss-asset://g2-17/managed.dxf","relative_path":"cad/managed.dxf","sha256":sha256(raw).hexdigest(),"media_type":"application/dxf","asset_kind":"source_cad"}]}
    mb=json.dumps(m,sort_keys=True,separators=(",",":")).encode(); (root/"asset-manifest.json").write_bytes(mb)
    return NSSAssetResolver(root,expected_manifest_sha256=sha256(mb).hexdigest()),path

def _env(root=None,pin=None,out=None):
    e=os.environ.copy(); e.pop("NSS_ASSET_ROOT",None); e.pop("NSS_ASSET_MANIFEST_SHA256",None); e.pop(OUT_ENV,None)
    if root is not None: e["NSS_ASSET_ROOT"]=str(root); e["NSS_ASSET_MANIFEST_SHA256"]=pin
    if out is not None: e[OUT_ENV]=str(out)
    return e

class G217ManagedSourceGenerationRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.one_shot_enabled=os.environ.get("NSS_G2_17_RUN_ONE_SHOT","1")=="1"
        cls.raw=_source(); cls.sha=sha256(cls.raw).hexdigest(); cls.request=_request(cls.raw)
        cls.tmp=tempfile.TemporaryDirectory(prefix="nss-g2-17-"); cls.root=Path(cls.tmp.name)/"store"
        cls.resolver,_=_store(cls.root,cls.raw)
        if cls.one_shot_enabled:
            configured=os.environ.get(OUT_ENV)
            if configured:
                cls.out=Path(configured).resolve(); cls.out.mkdir(parents=True,exist_ok=True)
                if any(cls.out.iterdir()): raise AssertionError("G2-17 output directory must start empty")
            else: cls.out=Path(cls.tmp.name)/"evidence"; cls.out.mkdir()
            cls.messages=_worker(cls.request,_env(cls.root,cls.resolver.manifest_sha256,cls.out))
            cls.life=_life(cls.request,cls.messages); cls.terminal=cls.messages[-1]
            if cls.terminal["status"]!="completed": raise AssertionError(json.dumps(cls.terminal,ensure_ascii=False))
            cls.result=cls.terminal["payload"]; cls.manifest=json.loads((cls.out/"run-manifest.json").read_text())
            cls.geometry=json.loads((cls.out/"g0-geometry.json").read_text()); cls.report=json.loads((cls.out/"g0-report.json").read_text())
        else:
            cls.out=None; cls.messages=[]; cls.life=None; cls.terminal=None
            cls.result=None; cls.manifest={}; cls.geometry={}; cls.report={}
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def _require_one_shot(self):
        if not self.one_shot_enabled: self.skipTest("the one-shot G0 integration run is archived; do not replay the same managed input")

    def test_managed_source_invokes_g0_once_and_keeps_production_closed(self):
        self._require_one_shot()
        self.assertEqual(self.life.state,"completed"); self.assertEqual(len(self.messages),5)
        self.assertEqual(self.manifest["generator_invocation_count"],1); self.assertEqual(self.manifest["generator_returncode"],0)
        self.assertEqual(self.manifest["style"],"A"); self.assertEqual(self.manifest["requested_seed"],43)
        self.assertEqual(self.manifest["piece_count"],39); self.assertEqual(self.manifest["net_stock_mm"],[1170.0,570.0])
        self.assertEqual(self.geometry["stones"],39)
        self.assertEqual(len(self.request["payload"]["boundary"]["regions"][0]["holes"]),1)
        self.assertEqual(self.manifest["source_asset"]["asset_store"],"NSS_MANAGED_ASSET_STORE")
        self.assertEqual(self.manifest["source_asset"]["asset_kind"],"source_cad")
        self.assertEqual(self.manifest["source_asset"]["source_sha256"],self.sha); self.assertNotIn(self.sha,FIXED_FIXTURES)
        self.assertEqual(self.geometry["input_sha256"],self.sha); self.assertTrue(self.report["local_pass"])
        self.assertFalse(self.manifest["production_ready"]); self.assertFalse(self.manifest["production_released"])
        self.assertEqual(self.result["qa"]["design"]["result"],"NOT VERIFIED")
        self.assertEqual(self.result["qa"]["fabrication"]["result"],"NOT VERIFIED")
        self.assertEqual(self.result["qa"]["delivery"]["result"],"NOT VERIFIED")
    def test_native_source_mapping_and_g1_result_semantics(self):
        self._require_one_shot()
        check=self.manifest["source_worker_revalidation"]
        self.assertEqual(check["source_span_coverage"],"PASS"); self.assertEqual(check["source_native_re_evaluation"],"PASS")
        self.assertLessEqual(check["max_native_chord_error_mm"],0.005+1e-9)
        self.assertEqual(self.manifest["g0_source_compatibility"]["g0_native_reader_compatibility"],"PASS")
        topology=self.manifest["g1_topology"]
        self.assertTrue(topology["unique_seams_two_sided"]); self.assertTrue(topology["boundary_segments_single_owner"]); self.assertTrue(topology["grade_area_conserved"])
        self.assertEqual(self.manifest["native_curve_evidence"]["request_mapping_coverage"],"PASS")
        self.assertEqual(self.result["input_binding"]["request_sha256"],self.request["request_sha256"])
        self.assertEqual(self.result["input_binding"]["boundary_source_asset_sha256"],self.sha)
    def test_evidence_artifacts_are_hash_indexed(self):
        self._require_one_shot()
        names=("asset-manifest.json","source-asset-reference.json","source-boundary-validation.json","input-source.dxf","generator-stdout.txt","generator-stderr.txt","g0-geometry.json","g1-reconciled-geometry.json","g0-report.json","g0-network.dxf","g1-generation-request.json","g1-generation-result.json","g1-result-envelope.json")
        for name in names:
            self.assertTrue((self.out/name).is_file(),name)
            self.assertEqual(self.manifest["output_hashes"][name]["sha256"],sha256((self.out/name).read_bytes()).hexdigest())
        self.assertEqual(self.manifest["transport_terminal_status"],"completed")
    def test_missing_resolver_fails_before_g0(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out"; out.mkdir(); err=_worker(self.request,_env(out=out))[-1]["error"]
        self.assertEqual(err["code"],"MANAGED_SOURCE_RESOLVER_REQUIRED")
        self.assertFalse(err["details"]["generator_invoked"]); self.assertEqual(err["details"]["generator_invocation_count"],0)
    def test_tampered_mapping_fails_before_g0(self):
        p=deepcopy(self.request["payload"]); p["boundary"]["regions"][0]["source_segment_mappings"][0]["source_parameter_end"]+=0.0001
        request=make_request_envelope("generate",p,self.request["request_id"])
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out"; out.mkdir(); err=_worker(request,_env(self.root,self.resolver.manifest_sha256,out))[-1]["error"]
        self.assertFalse(err["details"]["generator_invoked"]); self.assertEqual(err["details"]["generator_invocation_count"],0)
    def test_candidate_tolerance_cannot_run_as_production(self):
        p=deepcopy(self.request["payload"]); p["parameters"]["diagnostic_only"]=False
        request=make_request_envelope("generate",p,self.request["request_id"])
        # First isolate the planner with the same valid resolver. This proves
        # the exact admission gate independently of the transport adapter.
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(request,source_asset_resolver=self.resolver)
        # G1's frozen if/then schema rule runs before the planner's
        # semantic policy check, so the planner reports schema invalid first.
        self.assertEqual(caught.exception.code,"SCHEMA_INVALID")
        # The transport layer must preserve this schema rejection distinctly
        # from a G0 generator failure and prove zero generator invocations.
        err=_worker(request,_env(self.root,self.resolver.manifest_sha256))[-1]["error"]
        self.assertEqual(err["code"],"GENERATION_REQUEST_SCHEMA_INVALID",json.dumps(err,ensure_ascii=False,sort_keys=True))
        self.assertEqual(err["details"]["validation_stage"],"g1-generation-request-schema")
        self.assertFalse(err["details"]["generator_invoked"],json.dumps(err,ensure_ascii=False,sort_keys=True))
        self.assertEqual(err["details"]["generator_invocation_count"],0,json.dumps(err,ensure_ascii=False,sort_keys=True))

    def test_approved_but_unregistered_tolerance_policy_cannot_run_as_production(self):
        p=deepcopy(self.request["payload"]); p["parameters"]["diagnostic_only"]=False
        p["tolerance_policy"]["status"]="approved"
        request=make_request_envelope("generate",p,self.request["request_id"])
        # The G1 contract field is "version"; the runtime must use that exact
        # field when looking up the host-approved policy registry.
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(request,source_asset_resolver=self.resolver)
        self.assertEqual(caught.exception.code,"TOLERANCE_POLICY_NOT_REGISTERED")
        err=_worker(request,_env(self.root,self.resolver.manifest_sha256))[-1]["error"]
        self.assertEqual(err["code"],"TOLERANCE_POLICY_NOT_REGISTERED",json.dumps(err,ensure_ascii=False,sort_keys=True))
        self.assertFalse(err["details"]["generator_invoked"],json.dumps(err,ensure_ascii=False,sort_keys=True))
        self.assertEqual(err["details"]["generator_invocation_count"],0,json.dumps(err,ensure_ascii=False,sort_keys=True))
    def test_changed_managed_bytes_fail_hash_resolution_before_g0(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"store"; resolver,path=_store(root,self.raw); path.write_bytes(self.raw+b"\n")
            out=Path(tmp)/"out"; out.mkdir(); err=_worker(self.request,_env(root,resolver.manifest_sha256,out))[-1]["error"]
        self.assertIn(err["code"],("SOURCE_ASSET_HASH_MISMATCH","SOURCE_ASSET_NOT_FOUND"))
        self.assertFalse(err["details"]["generator_invoked"]); self.assertEqual(err["details"]["generator_invocation_count"],0)

if __name__=="__main__": unittest.main(verbosity=2)
