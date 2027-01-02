from pathlib import Path
import json
root=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_bytes())
for sample in ('C','C2','E','E2'):
    ref=root.parent/'G4-99-MEASURE'/(sample[0]+'ref')
    for stage in ('before-mix','actual'):
        a,b=[folder/'1'/stage for folder in (ref,root/sample)]
        old,new=[read(x/'geometry.json')['joint_selection'] for x in (a,b)]
        print(sample,stage,'different fields', [k for k in old if old[k]!=new.get(k)])
        if sample.startswith("E"):
            print("trials",old.pop("trials"),new.pop("trials"))
        assert old==new
        for k in ('allocation_candidate_scores','joint_candidate_scores','completed_slides'):
            left,right=[read(x/'size-generation-trace.json').get(k) for x in (a,b)]
            if left is not None:
                print(k,left,right)
            if sample.startswith("E") and k!="allocation_candidate_scores":
                if sample=="E2":
                    assert right>=left
            else:
                assert left==right
