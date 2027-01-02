from pathlib import Path
import json,hashlib,sys
root=Path(__file__).resolve().parent
prev=root.parent/'G4-92-JOINT'
def load(folder):
    layout=json.loads((folder/'1/layout.json').read_bytes())
    print(folder.parent.name,folder.name,hashlib.sha256(json.dumps(layout,sort_keys=True).encode()).hexdigest())
    result=json.loads((folder/'result.json').read_bytes())
    print(result)
    for key in ('first','second'):
        for row in result[key]:
            assert row["closure_error_mm2"]==row["coverage_error_mm2"]==0
    for file in sorted((folder/'1').glob('*/size-generation-trace.json')):
        trace=json.loads(file.read_bytes())
        print(file.parent.name,trace["joint_layout_gate_calls"],trace["joint_candidate_scores"])
    return layout
for name in sys.argv[1:]:
    new=load(root/name)
    if name!='holes':
        old=load(prev/('after' if name=='control' else 'final'))
        print("different fields",[k for k in old if old[k]!=new.get(k)])
        assert old==new
