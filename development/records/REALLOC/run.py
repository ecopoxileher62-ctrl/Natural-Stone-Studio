import json
import time
from pathlib import Path
from dataclasses import asdict
import numpy as np
from shapely import from_wkb
from shapely.geometry import box
from natural_stone_studio.core.topology import build_shared_seam_topology
from natural_stone_studio.core.size_reallocation import optimize_reallocation_iterative
from natural_stone_studio.visual_baseline.generator import _rebuild
out=Path(__file__).parent
raw=json.loads((out.parent/'LOCAL/geometry.json').read_text())
stones={k:from_wkb(bytes.fromhex(v)) for k,v in raw.items()}
boundary=box(0,0,3000,2000)
topology=build_shared_seam_topology(boundary,stones)
start=time.monotonic()
result=optimize_reallocation_iterative(boundary,boundary,np.array([0.,0.]),stones,topology,_rebuild,max_iterations=1,max_merge_candidates=8,max_split_faces=2,max_split_candidates=4,max_group_retile_groups=2,max_group_retile_candidates=2,stock_length=1800,stock_width=1200,minimum_width=200,visual_guard=True)
(out/'result.json').write_text(json.dumps(dict(elapsed=time.monotonic()-start,result=asdict(result)),default=lambda x:x.wkb_hex if hasattr(x,'wkb_hex') else str(x),indent=2))
(out/'geometry.json').write_text(json.dumps({k:p.wkb_hex for k,p in result.stones.items()}))
print('stop',result.stop_reason,'hard_pass',result.hard_pass,'steps',len(result.steps))
