"""Read-only effective-edge sensitivity recomputation on archived G0 geometry."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json, sys
from pathlib import Path
from shapely.geometry import LineString
from shapely.ops import polygonize_full

ROOT=Path(__file__).resolve().parents[2]
REC=ROOT/"development/records"
AB=REC/"AB-VISUAL-RESTORE"
LIVE=REC/"G0-LIVE-REGION"
WORK=REC/"G0-CURVE-SUPPORT/work"
ANGLES=(.10,.15,.20)
WINDOWS=(100.,120.,140.,160.)
GRID=tuple((w,a) for a,w in product(ANGLES,WINDOWS))
BASE=(140.,.15)
_COUNTER=None

def counter():
    global _COUNTER
    if _COUNTER is None:
        sys.path.insert(0,str(AB))
        from field_locked import bootstrap
        bootstrap()
        import ring_edges
        from natural_stone_studio.core import semantic_geometry
        _COUNTER=(ring_edges,semantic_geometry)
    return _COUNTER

def apply_policy(window,angle):
    ring,sem=counter()
    ring.WINDOW=float(window); ring.TURN=float(angle)
    sem.DEFAULT_MERGE_WINDOW_MM=float(window)
    sem.DEFAULT_MIN_TURN_DEG=float(angle)
    got={"ring_edges.WINDOW":float(ring.WINDOW),"ring_edges.TURN":float(ring.TURN),
         "semantic_geometry.DEFAULT_MERGE_WINDOW_MM":float(sem.DEFAULT_MERGE_WINDOW_MM),
         "semantic_geometry.DEFAULT_MIN_TURN_DEG":float(sem.DEFAULT_MIN_TURN_DEG)}
    expected={"ring_edges.WINDOW":float(window),"ring_edges.TURN":float(angle),
              "semantic_geometry.DEFAULT_MERGE_WINDOW_MM":float(window),
              "semantic_geometry.DEFAULT_MIN_TURN_DEG":float(angle)}
    if got!=expected: raise AssertionError(f"threshold patch did not take effect: {got}")
    return got

def restore(original):
    ring,sem=counter()
    ring.WINDOW,ring.TURN=original[:2]
    sem.DEFAULT_MERGE_WINDOW_MM,sem.DEFAULT_MIN_TURN_DEG=original[2:]

def stored_hist(path):
    if path is None or not path.exists(): return None
    j=json.loads(path.read_text(encoding="utf-8")); stones=j.get("stones")
    if not isinstance(stones,list) or not stones or not all("effective_edges" in x for x in stones): return None
    return {
        "effective_edges": dict(sorted(Counter(int(x["effective_edges"]) for x in stones).items())),
        "circular_edges": dict(sorted(Counter(int(x["circular_edges"]) for x in stones).items())),
    }

def load_case(name,gpath,rpath=None):
    raw=gpath.read_bytes(); data=json.loads(raw); groups={}
    for e in data["edges"]:
        line=LineString(e["points"])
        if line.is_empty or line.length<=0: raise ValueError(f"{name}: zero-length edge")
        for owner in e["owners"]: groups.setdefault(int(owner),[]).append(line)
    faces={}
    for sid,lines in sorted(groups.items()):
        polys,dangles,cuts,invalid=polygonize_full(lines)
        if len(polys.geoms)!=1 or not dangles.is_empty or not cuts.is_empty or not invalid.is_empty:
            raise ValueError(f"{name}: face {sid} not independently polygonized")
        face=polys.geoms[0]
        if not face.is_valid or face.is_empty or face.interiors: raise ValueError(f"{name}: invalid face {sid}")
        faces[sid]=face
    return {"name":name,"sha256":sha256(raw).hexdigest(),"path":gpath.relative_to(ROOT).as_posix(),
            "face_count":len(faces),"faces":faces,"stored_histograms":stored_hist(rpath)}

def load_cases():
    out=[]; large=REC/"G0-FIVE-JUNCTIONS/large"
    for area in ("120m2","61m2"):
        g=large/f"A-{area}-seed23-geometry.json"; r=large/f"A-{area}-seed23-report.json"
        out.append(load_case(f"G0-A-{area}-seed23",g,r))
    for folder_name,root,suffix in (
        ("corrected",WORK/"corrected","corrected"),
        ("solved",LIVE/"solved","solved"),
    ):
        for name in ("arc","bulge","hole","spline"):
            folder=root/name
            out.append(load_case(f"curve-{name}-{suffix}",folder/"geometry.json",folder/"report.json"))
    return out

def count_case(ring,case):
    counts={}; errors=[]
    for sid,face in case["faces"].items():
        try: counts[sid]=len(ring.ring_groups(face))
        except Exception as exc: errors.append({"stone_id":sid,"error":repr(exc)})
    return {"face_count":len(case["faces"]),"counted_faces":len(counts),
            "histogram":dict(sorted(Counter(counts.values()).items())),
            "under_five":sorted(k for k,v in counts.items() if v<5),
            "over_eight":sorted(k for k,v in counts.items() if v>8),
            "minimum_edges":min(counts.values()) if counts else None,
            "maximum_edges":max(counts.values()) if counts else None,"count_errors":errors}

def compute_report():
    ring,sem=counter()
    original=(float(ring.WINDOW),float(ring.TURN),float(sem.DEFAULT_MERGE_WINDOW_MM),float(sem.DEFAULT_MIN_TURN_DEG))
    cases=load_cases(); results=[]
    try:
        for w,a in GRID:
            applied=apply_policy(w,a)
            results.append({"merge_window_mm":w,"min_turn_deg":a,"applied_module_values":applied,
                            "cases":{c["name"]:count_case(ring,c) for c in cases}})
    finally: restore(original)
    base=next(x for x in results if (x["merge_window_mm"],x["min_turn_deg"])==BASE)
    summary={}
    for c in cases:
        b=base["cases"][c["name"]]
        summary[c["name"]]={"geometry_sha256":c["sha256"],"face_count":c["face_count"],
            "baseline_histogram":b["histogram"],"stored_report_histograms":c["stored_histograms"],
            "baseline_matches_stored_circular_histogram":(
                b["histogram"]==c["stored_histograms"]["circular_edges"]
                if c["stored_histograms"] is not None else None),
            "stored_report_effective_histogram":(
                c["stored_histograms"]["effective_edges"] if c["stored_histograms"] is not None else None),
            "baseline_over_eight_count":len(b["over_eight"]),"baseline_maximum_edges":b["maximum_edges"]}
    legacy=(LIVE/"edge_policy_sensitivity.py").read_text(encoding="utf-8")
    invalid=("geometry.DEFAULT_MERGE_WINDOW_MM = window" in legacy and
             "geometry.DEFAULT_MIN_TURN_DEG = turn" in legacy and
             "ring_edges.WINDOW = window" not in legacy and "ring_edges.TURN = turn" not in legacy)
    return {"schema_version":"1.0","policy_id":"NSS-G2-03-EFFECTIVE-EDGE-RECOMPUTE",
        "generator_invoked":False,"g0_files_modified":False,
        "method":"Reconstruct archived faces once; recount immutable polygons while patching actual ring_edges globals and semantic_geometry defaults.",
        "legacy_sensitivity_assessment":{"valid_for_parameter_sensitivity":not invalid,
            "reason":"Legacy runner changes semantic_geometry defaults after ring_edges captured WINDOW/TURN at import and never patches those globals; its identical histograms are invalid sensitivity evidence." if invalid else "No stale globals detected."},
        "candidate_grid":{"angle_thresholds_deg":list(ANGLES),"merge_windows_mm":list(WINDOWS),"policy_count":len(GRID),
            "baseline":{"merge_window_mm":BASE[0],"min_turn_deg":BASE[1]}},
        "cases":summary,"results":results,
        "restored_module_values":{"ring_edges.WINDOW":float(ring.WINDOW),"ring_edges.TURN":float(ring.TURN),
            "semantic_geometry.DEFAULT_MERGE_WINDOW_MM":float(sem.DEFAULT_MERGE_WINDOW_MM),
            "semantic_geometry.DEFAULT_MIN_TURN_DEG":float(sem.DEFAULT_MIN_TURN_DEG)}}

if __name__=="__main__":
    report=compute_report()
    print("G2_EDGE_POLICY_REPORT_BEGIN")
    print(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2))
    print("G2_EDGE_POLICY_REPORT_END")
