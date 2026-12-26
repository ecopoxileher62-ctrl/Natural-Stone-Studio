"""Replay the capacity candidates for the fixed B case with diagnostics."""
import json
from pathlib import Path
from time import monotonic
from unittest.mock import patch

from shapely.geometry import box

import reference_arc_layout
from reference_partition import partition

profile = json.loads(Path("development/records/G0-FIVE-JUNCTIONS/profiles.json").read_bytes())["B"]
score = reference_arc_layout.score_layout
calls = []

def record(points, graph, target):
    metrics = score(points, graph, target)
    calls.append(metrics)
    print(len(calls), "unplaced_arcs,small_large,small_small", metrics, flush=True)
    return metrics

with patch.object(reference_arc_layout, "score_layout", record):
    _, graph, target, _, route = partition(box(0, 0, 12000, 10000), 306, 43, profile, monotonic()+180, None)
print(route, len(graph), round(sum(target)))
