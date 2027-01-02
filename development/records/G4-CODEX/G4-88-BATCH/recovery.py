"""Actual mixed batch, invalid joint range, successful change and targeted regeneration."""
import hashlib
from batch import cfg, root, raw, planar, json

def signatures(rows):
    return {r["request"]["region"]:hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()
            for r in rows}

def audit(rows, name):
    assert len(rows)==5
    result=planar.export_plan(raw,rows,root/(name+".dxf"))
    assert len(result["regions"])==5
    assert sum(r["holes"] for r in result["regions"])==2
    assert all(r["closure_error_mm2"]==r["coverage_error_mm2"]==0 for r in result["regions"])
    return dict(hashes=signatures(rows),audit=result)

before=json.loads((root/"batch.json").read_bytes())["layouts"]
if (root/"refit.json").exists():
    updated,=json.loads((root/"refit.json").read_bytes())
    if updated["grade_distribution"]["passed"]:
        before=[updated,*before[1:]]
evidence={"start":audit(before,"start")}
errors={}
settings=dict(cfg)
settings["2"]=dict(cfg["2"],joint_mode="variable",joint_mm=6,joint_max_mm=3)
settings["5"]=dict(cfg["5"],joint_mode="equal",joint_mm=2,joint_max_mm=2)
partial=planar.generate(raw,settings,root/"changes",43,print,previous=before,
                        changed_only=True,region_ids=(1,2,4,5),failures=errors)
print(errors)
assert set(errors)=={2}
assert signatures(before)[5]!=signatures(partial)[5]
assert signatures(before[:4])==signatures(partial[:4])
evidence.update(rejection=errors,partial=audit(partial,"partial"))
errors={}
retry=planar.generate(raw,cfg,root/"retry",43,print,previous=partial,region_id=2,failures=errors)
assert not errors and retry==partial
evidence["retry"]=audit(retry,"retry")
(root/"recovery.json").write_text(json.dumps(evidence,indent=2))
