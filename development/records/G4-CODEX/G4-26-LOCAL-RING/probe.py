"""Inspect the fixed B initial graph and changes made to conflict junctions."""
import json
from pathlib import Path
from time import monotonic
from unittest.mock import patch

from shapely.geometry import box

import reference_arc_layout as arc
from reference_partition import partition

profile = json.loads(Path("development/records/G0-FIVE-JUNCTIONS/profiles.json").read_bytes())["B"]
real_score = arc.score_layout
real_relief = arc.relieve_arc_conflicts
records = {"scores": []}

def score(*args, **kwargs):
    result = real_score(*args, **kwargs)
    records["scores"].append(result)
    print(result, flush=True)
    return result

def relieve(points, adj, target, unit, baseline, experiment):
    before = {tuple(sorted(owners)) for owners in baseline["rejected"].values()}
    after = {tuple(sorted(owners)) for owners in experiment["rejected"].values()}
    records["resolved_pairs"] = sorted(before-after)
    records["new_conflicts"] = [
        dict(owners=owners, nodes=edge, xy=points[list(edge)].tolist(),
             large_owners=sorted(experiment["large"].intersection(owners)))
        for edge, owners in sorted(experiment["rejected"].items())
        if tuple(sorted(owners)) not in before
    ]
    records["moves"] = []
    return real_relief(points, adj, target, unit, baseline, experiment, moves=records["moves"])

with patch.object(arc, "score_layout", score), patch.object(arc, "relieve_arc_conflicts", relieve):
    partition(box(0,0,12000,10000), 306, 43, profile, monotonic()+240, None)
Path(__file__).with_name("conflicts.json").write_text(json.dumps(records, indent=2),encoding="utf8")
