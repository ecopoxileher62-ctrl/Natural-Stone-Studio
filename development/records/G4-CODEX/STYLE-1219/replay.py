"""Verify final package reproduces every single 120 m² contact, not a screenshot."""
from pathlib import Path
import json
import sys
import numpy as np
import ezdxf
from shapely.affinity import translate

root = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(repo/'research/g2_chatgpt'), str(repo/'development/records/G0-LIVE-REGION')]
import curve_trial as trial
from reference_partition import partition, optimize

for key, folder in dict(A="packed/A", B="final/B", C="C", D="fix/D", E="fix/E").items():
    run, = (root/folder).glob("runs/*/1")
    geometry = json.loads((run/'actual/geometry.json').read_bytes())
    profile = json.loads((trial.LOCKED/'profiles.json').read_bytes())[key]
    curves = trial.collect(ezdxf.readfile(run/'source.dxf').modelspace())
    original, segments = trial.outline(curves)
    origin = np.array(original.bounds[:2])
    domain = translate(original,*-origin)
    w,h = domain.bounds[2:]
    n = geometry['stones']
    pts,adj,target,unit,route=partition(domain,n,43,profile,0,None)
    pts = optimize(pts,adj,w,h,n,unit,target/unit**2,trial.ALIGNED,geometry['net_mm'],domain)
    refs = trial.bind(pts,adj,segments,origin)
    trial.project(pts,curves,refs,origin)
    trial.separate(pts,adj,curves,refs,origin,unit)
    trial.project(pts,curves,refs,origin)
    assert len(adj)==len(geometry["edges"])
    for e in geometry['edges']:
        assert sorted(e['owners']) == sorted(adj[tuple(e['nodes'])])
        np.testing.assert_allclose(pts[e['nodes']], np.asarray(e['points'])[[0,-1]], rtol=0, atol=1e-7)
    print(key, n, len(adj), 'all endpoints and owners match',flush=True)

