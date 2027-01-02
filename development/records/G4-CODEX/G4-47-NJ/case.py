from pathlib import Path
import json,sys
from stone_limit_worker import run
root=Path(__file__).parent
i,tag=sys.argv[1:3]
d=root.parent/'G4-46-NJ'/('polish' if i=='3' else 'refined')/i
out=root/tag/i
out.mkdir(parents=True,exist_ok=True)
scale=json.loads((d/'scale-plan.json').read_bytes())
count=scale['piece_count']
if len(sys.argv)>3:count=int(sys.argv[3])
scale.update(piece_count=count,balance_nodes=True)
print(run(d/'source.dxf','A',43,count,(1800.,1200.),out,d/'limits.json',desktop=True,reference_layout=True,scale_plan=scale,budget=900))
