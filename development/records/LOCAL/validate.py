import json
from dataclasses import asdict
from pathlib import Path
from shapely import from_wkb
from shapely.geometry import box
from natural_stone_studio.core.topology import build_shared_seam_topology,validate_closed_regions
from natural_stone_studio.core.engine import PavingEngine,EngineInput
from natural_stone_studio.reference_paving import write_preview
out=Path(__file__).parent
stones={k:from_wkb(bytes.fromhex(v)) for k,v in json.loads((out/'geometry.json').read_text()).items()}
boundary=box(0,0,3000,2000)
topology=build_shared_seam_topology(boundary,stones)
adjacency=tuple(sorted({tuple(sorted(u.stone_id for u in s.uses)) for s in topology.seams.values() if not s.is_boundary}))
validated=PavingEngine().validate_and_commit(EngineInput(boundary,stones,adjacency=adjacency,topology=topology,revision_label='local-diagnostic'))
report=dict(closure_errors=validate_closed_regions(boundary,stones,topology),validation=asdict(validated),topology=asdict(topology))
(out/'validation.json').write_text(json.dumps(report,default=lambda x:x.wkb_hex if hasattr(x,'wkb_hex') else str(x),indent=2))
write_preview(boundary,topology,out/'failed-preview.svg',stones=stones,numbers={k:'U'+k[1:] for k in stones})
print('closed',report['closure_errors'],'accepted',validated.accepted)
