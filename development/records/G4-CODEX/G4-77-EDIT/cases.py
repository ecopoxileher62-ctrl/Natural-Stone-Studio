import json
from pathlib import Path
from selection_geometry import vertices
from board_edit import edit
root=Path(__file__).resolve().parent
data=json.loads((root.parent/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())

if __name__=="__main__":
    nodes=vertices(data,[f["number"] for f in data["faces"]])
    by_node={k:sorted(f["number"] for f in data["faces"] if list(k) in f["ring"]) for k in nodes}
    from collections import Counter
    errors=Counter()
    cases={}
    for start in nodes:
        names=by_node[start]
        near=[q for q in by_node if q!=start and len(set(names)&set(by_node[q]))==2]
        if not near or "R1-M04" in names:
            continue
        for mode,selected in (("node",names),("group",sorted(set(names+by_node[near[0]])))):
            if mode in cases or "R1-M04" in selected:
                continue
            spec=dict(number=selected[0],mode=mode,amount=1,click=dict(selected=selected,start=list(start),end=[start[0]+6,start[1]+4]))
            try:
                out=edit(data,**spec)
                print(spec,out["manual_edits"][-1]["affected"])
                cases[mode]=spec
            except ValueError as ex:
                errors[str(ex)]+=1
        if len(cases)==2:
            break
    print(errors.most_common(3))
    member=data["faces"][12]
    split=edit(data,member["number"],"split",1,member["center"])
    seam=split["seams"][-1]
    old={f["number"] for f in data["faces"]}
    selected=sorted(set(split["manual_edits"][-1]["affected"])&old)
    spec=dict(number=member["number"],mode="cut",amount=1,click=dict(selected=selected,start=seam[0],end=seam[-1]))
    print(spec)
    out=edit(data,**spec)
    cases["cut"]=spec
    (root/"cases.json").write_text(json.dumps(cases))
