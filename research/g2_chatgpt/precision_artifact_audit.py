"""G2-13C independent audit of the four fixed G2-12 Actions artifacts."""
import hashlib,json,zipfile
from pathlib import Path
from collections import defaultdict,Counter
from shapely.geometry import LineString,Polygon
from shapely.strtree import STRtree

EXPECTED={
"arc":(16978792263,"87c9e8202177e42bcd8ff41f63478771127fc1300ea592b67b6666f4f40a52ad","c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837"),
"spline":(16978127969,"4b7dae6718623b7b6ab39714cb77f78d5d0ebb0a56f50b1703d49a77802bcc92","1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87"),
"bulge":(16979471316,"d21b338dfa39e6e15c5a8cc473299b89c2a503acc0ee59df3a4183ad7fbd55a2","b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61"),
"hole":(16979546123,"f9ec1171de90750d22dbb241a26c619c54993ae1967f0b2608745ee345a53bbd","7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48")}
FIELDS={"coordinate_snap_grid_mm","endpoint_join_tolerance_mm","curve_approximation_chord_error_mm","closure_tolerance_mm","intersection_tolerance_mm","area_conservation_tolerance_mm2","semantic_edge_angle_threshold_deg","semantic_edge_merge_window_mm","minimum_seam_length_mm"}
def digest(b): return hashlib.sha256(b).hexdigest()
def audit_one(path):
 raw=path.read_bytes()
 with zipfile.ZipFile(path) as z:
  names=set(z.namelist()); req={"run-manifest.json","input-source.dxf","g0-geometry.json","g1-generation-request.json","g1-generation-result.json","g1-reconciled-geometry.json","g1-result-envelope.json"}
  assert req<=names,sorted(req-names)
  m=json.loads(z.read("run-manifest.json")); q=json.loads(z.read("g1-generation-request.json"))["payload"]; r=json.loads(z.read("g1-generation-result.json")); g=r["geometry"]
  fixture=m["fixture"]; aid,zsha,srcsha=EXPECTED[fixture]
  assert digest(raw)==zsha and digest(z.read("input-source.dxf"))==srcsha==q["boundary"]["source_asset_sha256"]==json.loads(z.read("g0-geometry.json"))["input_sha256"]
  assert m["generator_invocation_count"]==1 and m["generator_returncode"]==0 and m["g0_local_pass"]
  assert not m["production_ready"] and not m["production_released"]
  assert q["tolerance_policy"]["status"]=="candidate" and set(q["tolerance_policy"]["values"])==FIELDS
  for name,e in m["output_hashes"].items(): assert name in names and len(z.read(name))==e["bytes"] and digest(z.read(name))==e["sha256"],name
  nodes={n["id"]:(n["x_mm"],n["y_mm"]) for n in g["nodes"]}; seams={s["id"]:s for s in g["seams"]}; bounds={b["id"]:b for b in g["boundary_segments"]}
  owners=defaultdict(list); lines=[]; ends=[]; maxres=0.
  for s in seams.values():
   assert s["start_node_id"] in nodes and s["end_node_id"] in nodes
   line=LineString(s["coordinates"]); assert line.length>0
   for p,nid in ((s["coordinates"][0],s["start_node_id"]),(s["coordinates"][-1],s["end_node_id"])):
    maxres=max(maxres,LineString([p,nodes[nid]]).length)
   lines.append(line); ends.append({s["start_node_id"],s["end_node_id"]})
  for f in g["faces"]:
   coords=[]; first=cur=None
   for u in f["boundary_uses"]:
    table=seams if u["reference_kind"]=="seam" else bounds
    e=table[u["reference_id"]]; a,b=e["start_node_id"],e["end_node_id"]; pts=list(e["coordinates"])
    if u["direction"]==-1: a,b=b,a; pts.reverse()
    assert cur is None or cur==a,(fixture,f["id"],"open cycle")
    if first is None:first=a
    cur=b; coords.extend(pts if not coords else pts[1:]); owners[u["reference_id"]].append((u["direction"],u["reference_kind"]))
   assert cur==first and Polygon(coords).is_valid
   assert abs(Polygon(coords).area-f["area_mm2"])<=1e-7
  for sid in seams:
   refs=owners[sid]; assert len(refs)==2 and refs[0][0]==-refs[1][0] and all(x[1]=="seam" for x in refs)
  for bid in bounds: assert len(owners[bid])==1 and owners[bid][0][1]=="boundary_segment"
  hist=Counter(f["genuine_effective_edge_count"] for f in g["faces"]); assert sum(hist.values())==len(g["faces"]) and all(5<=k<=8 for k in hist)
  tree=STRtree(lines); near={1e-6:0,1e-5:0,1e-4:0,1e-3:0}
  for i,line in enumerate(lines):
   for j in tree.query(line,predicate="dwithin",distance=.001).tolist():
    if j<=i or ends[i]&ends[j]:continue
    d=line.distance(lines[j])
    for t in near:
     if d<=t:near[t]+=1
  return {"fixture":fixture,"artifact_id":aid,"artifact_zip_sha256":digest(raw),"source_dxf_sha256":srcsha,"inner_hashes_verified":len(m["output_hashes"]),"generator_invocations":1,"faces":len(g["faces"]),"seams":len(seams),"boundary_segments":len(bounds),"nodes":len(nodes),"edge_histogram":dict(sorted(hist.items())),"max_endpoint_residual_mm":maxres,"min_complete_shared_seam_mm":min(x.length for x in lines),"max_native_chord_error_mm":m["native_curve_evidence"]["native_chord_error_max_mm"],"max_boundary_node_displacement_mm":m["g1_boundary_reconciliation"]["max_boundary_node_displacement_mm"],"near_nonadjacent_pairs":{str(k):v for k,v in near.items()},"four_way":len(m["g0_four_way_junctions"]),"near_junctions":len(m["g0_near_junctions"]),"tolerance_status":q["tolerance_policy"]["status"],"production_ready":m["production_ready"],"qa":[m["g1_design_qa"],m["g1_fabrication_qa"],m["g1_delivery_qa"]]}
def audit_directory(folder):
 found={}
 for p in Path(folder).glob("*.zip"):
  with zipfile.ZipFile(p) as z: name=json.loads(z.read("run-manifest.json"))["fixture"]
  found[name]=audit_one(p)
 assert set(found)==set(EXPECTED),sorted(found)
 return {"fixtures":found,"aggregate":{"faces":sum(x["faces"] for x in found.values()),"seams":sum(x["seams"] for x in found.values()),"max_chord_mm":max(x["max_native_chord_error_mm"] for x in found.values()),"max_node_move_mm":max(x["max_boundary_node_displacement_mm"] for x in found.values()),"max_endpoint_residual_mm":max(x["max_endpoint_residual_mm"] for x in found.values())},"production_tolerances":"ALL_NINE_CANDIDATE_NOT_APPROVED"}
if __name__=="__main__":
 import argparse
 p=argparse.ArgumentParser();p.add_argument("--artifacts-dir",required=True);p.add_argument("--json-out");a=p.parse_args();v=audit_directory(a.artifacts_dir);s=json.dumps(v,indent=2,sort_keys=True)+"\\n";Path(a.json_out).write_text(s) if a.json_out else print(s)
