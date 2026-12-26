"""Check just the intermediate neighbour budget without repeating the desktop run."""
import json
from pathlib import Path
from time import monotonic
from unittest.mock import patch
from shapely.geometry import box
import reference_arc_layout
from reference_partition import partition

class Measured(Exception):
    pass

profile = json.loads(Path("development/records/G0-FIVE-JUNCTIONS/profiles.json").read_bytes())["B"]
score = reference_arc_layout.score_layout
interleave = reference_arc_layout.interleave_targets
scores = []

def record(points, graph, target):
    score_now = score(points, graph, target)
    scores.append(score_now)
    print(len(scores), score_now, flush=True)
    if len(scores) == 2:
        raise Measured
    return score_now

try:
    with patch.object(reference_arc_layout, "score_layout", record), patch.object(
            reference_arc_layout, "interleave_targets",
            lambda targets, graph, _: interleave(targets, graph, 6)):
        partition(box(0, 0, 12000, 10000), 306, 43, profile, monotonic()+180, None)
except Measured:
    pass
