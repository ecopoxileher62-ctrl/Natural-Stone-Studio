from batch import json,root
def load(path):
    return json.loads(path.read_bytes())
records=[]
for i in range(1,6):
    original=load(root/"all"/str(i)/"layout.json")
    folder=root/("refit" if i==1 else "all")/str(i)
    data=load(folder/"layout.json")
    report=load(folder/"actual/report.json")
    assert report["local_pass"] and report["native_unchanged"]
    assert data["grade_distribution"]["passed"]
    records.append(dict(region=i,request=data["request"],seed=data.get("effective_seed",43),
                        local=report["local_pass"],unchanged=report["native_unchanged"],
                        count=len(data["faces"]),deviations=len(data["deviations"]),
                        previous_deviations=len(original["deviations"]),
                        initial=original["grade_distribution"]["area_share"],
                        final=data["grade_distribution"]["area_share"]))
print([(r["region"],r["seed"],r["count"],r["deviations"]) for r in records])
(root/"summary.json").write_text(json.dumps(records,indent=2))
