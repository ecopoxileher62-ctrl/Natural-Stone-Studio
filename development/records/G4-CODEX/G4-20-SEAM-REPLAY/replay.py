"""Replay compliant curve proposals on each residual seam of the B sample."""
import json
from collections import Counter, defaultdict
from itertools import chain
from pathlib import Path

import curve_trial
import regions
from shapely.geometry import LineString
from shapely.ops import unary_union
from junctions import audit
from grade_bands import large_band_upper_mm
from largest_stone_scale import largest_stone_in_stock
from planar_joint import profile_arcs, shoulders
from planar_speed import install, set_largest_board
from shared_seam_runtime import _owner_violations, seam_quality, thresholds

base = Path(__file__).resolve().parents[1]/"G4-19-LOCAL-CLEARANCE/B1200-both-sides"
doc = json.loads(next(base.rglob("geometry.json")).read_bytes())
net = tuple(doc["net_mm"])
limits = dict(maximum_length_mm=max(net), maximum_width_mm=min(net))
rules = thresholds("B")
install()
set_largest_board("B", largest_stone_in_stock("B", net)["factor"], large_band_upper_mm(*net))
edges = doc["edges"]
lines = [LineString(e["points"]) for e in edges]
incident = defaultdict(list)
for i, edge in enumerate(edges):
    for owner in edge["owners"]:
        incident[owner].append(i)
faces = {o: regions.stone([lines[i] for i in links])["face"] for o, links in incident.items()}

rows = []
for issue in doc["joint_selection"]["shared_seam_unresolved"]:
    i = issue["edge"]
    edge = edges[i]
    owners = edge["owners"]
    domain = unary_union([faces[o] for o in owners])
    original = lines[i]
    attempts = []
    globally_feasible = False
    for proposal in chain(profile_arcs(edge["points"], rules), shoulders(edge["points"], rules)):
        pts = proposal["points"]
        if not seam_quality.seam_metrics(pts, rules, "B")["passed"]:
            continue
        line = LineString(pts)
        # Any portion outside the union crosses the far boundary of either owner.
        spill = line.difference(domain).length
        lines[i] = line
        errors = [_owner_violations(lines, incident, o, limits, net) for o in owners]
        if spill <= 1e-6 and not any(errors) and not globally_feasible:
            globally_feasible = audit(lines, (120e6 / doc["stones"])**.5)["ok"]
        lines[i] = original
        over = any(any(v.startswith("hard:") and any(int(x.split("=")[1]) > 8
                       for x in v.split(":")[1:]) for v in reasons) for reasons in errors)
        attempts.append(dict(family=proposal["family"], outside_mm=spill, edge_over=over, owners=errors))
    inside = [r for r in attempts if r["outside_mm"] <= 1e-6]
    if not attempts:
        cause = "no_compliant_candidate"
    elif not inside:
        cause = "net_clearance"
    elif all(r["edge_over"] for r in inside):
        cause = "edge_budget"
    elif any(not any(r["owners"]) for r in inside):
        cause = "globally_feasible" if globally_feasible else "global_topology"
    else:
        cause = "mixed_or_other"
    rows.append(dict(edge=i, owners=owners, start_mm=edge["points"][0], cause=cause, candidates=attempts))
assert len(rows) == 121
print(json.dumps(dict(counts=Counter(r["cause"] for r in rows), seams=rows), indent=2))
