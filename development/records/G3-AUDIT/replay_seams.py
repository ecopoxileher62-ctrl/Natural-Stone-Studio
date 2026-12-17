"""Bounded replay of archived G3 A43/44 shared lines, no new layout."""
import json
from pathlib import Path
import sys

import ezdxf
import numpy as np
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[3]
REC = ROOT / "development/records"
sys.path[:0] = [str(ROOT / "research/g2_chatgpt"), str(REC / "G0-LIVE-REGION")]
import curve_trial as native
from shared_seam_runtime import coordinate, audit_written

ARCHIVE = REC / "G3-WORKBUDDY/G2-27-MULTI-OUTER-DIAGNOSTIC-20261217"


def replay(index, root):
    out = root / f"region-{index:03}"
    out.mkdir(parents=True, exist_ok=False)
    original = ARCHIVE / "batch" / out.name
    data = json.loads((original / "g0-geometry.json").read_bytes())
    style, seed, n = data["style"], data["seed"], data["stones"]
    profile = json.loads((REC / "G0-FIVE-JUNCTIONS/profiles.json").read_bytes())[style]
    if data["style_sha"] != profile["sha256"]:
        raise ValueError("Original style changed")
    net = tuple(data["net_mm"])
    edges, changes = coordinate(data["edges"], style, profile, seed, net, {})
    adj = {tuple(e["nodes"]): e["owners"] for e in edges}
    refs = {tuple(e["nodes"]): e["source_interval"] for e in edges if e.get("source_interval")}
    lines = [LineString(e["points"]) for e in edges]
    doc = ezdxf.readfile(original / "input-source.dxf")
    curves = native.collect(doc.modelspace())
    world, domain, mapping = native.write_read(doc, curves, np.asarray(data["origin_mm"]),
                                               {}, adj, refs, lines, out)
    check = native.check(domain, world, adj, n, net)
    cad = native.readback(world, domain, (0, 0), n)
    gate = audit_written(out / "network.dxf", style, len(adj) - len(refs))
    for e, old in zip(edges, data["edges"]):
        if (e["points"][::len(e["points"])-1] != old["points"][::len(old["points"])-1]
                or (len(old["owners"]) == 1 and e != old)):
            raise ValueError("Wall or endpoint changed")
    report = dict(style=style, seed=seed, stones=n, changes=changes, mapping=mapping, check=check,
                  cad=cad, curvature=gate, diagnostic_only=True, production_released=False)
    native.save(out / "readback.json", report)
    print(index, seed, len(changes), check["local_pass"], cad, gate)
    return gate["passed"] and check["local_pass"] and cad["cad_faces"] == n


if __name__ == "__main__":
    results = [replay(i, Path(sys.argv[1])) for i in (1, 2)]
    sys.exit(0 if all(results) else 1)
