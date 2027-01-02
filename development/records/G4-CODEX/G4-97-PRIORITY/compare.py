from pathlib import Path
import json,sys,hashlib,ast
root=Path(__file__).resolve().parent
def load(p):
    return json.loads(p.read_bytes())
def metrics(path):
    logs=(path/'1/worker.log').read_text(encoding="utf8",errors="replace").splitlines()
    rows=[ast.literal_eval(line[len('prediction '):]) for line in logs if line.startswith('prediction ')]
    return {k:round(sum(row.get(k,0) for row in rows),4) for k in sorted(set().union(*rows))}
for label in sys.argv[1:]:
    case=label[0] if label.startswith("E") else "C"
    old=root.parent/"G4-96-NEIGHBOR"/("C2" if case=="C" else "E2")
    new=root/label
    print(label)
    for path in (old,new):
        print(path.name,load(path/"result.json")["seconds"],metrics(path))
    a,b=[load(x/'1/layout.json') for x in (old,new)]
    print('different fields',[k for k in a if a[k]!=b.get(k)])
    assert a==b
    print(hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest())
    for name in ('first','second'):
        for row in load(new/'result.json')[name]:
            assert row['coverage_error_mm2']==row['closure_error_mm2']==0
    for sub in ("actual","before-mix"):
        prev,now=[x/"1"/sub for x in (old,new)]
        for k in ("shared_seam_changes","shared_seam_unresolved"):
            assert load(prev/'geometry.json')['joint_selection'][k]==load(now/'geometry.json')['joint_selection'][k]
        if case=="E":
            trace=load(now/"size-generation-trace.json")
            print(sub,trace["completed_slides"],trace["joint_candidate_scores"])

