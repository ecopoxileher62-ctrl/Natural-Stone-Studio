"""Summarize persisted output, including rejected or missing cases."""
from matrix import root, json, cases
def read(path):
    return json.loads(path.read_bytes())

rows=[]
for i in range(15):
    out=root/"runs"/str(i)
    folder=out/"1"
    row=dict(case=i, style="ABCDE"[i%5], shape=list(cases)[(i%5+i//5)%3],
             scale=["standard","small","large"][i//5], stock=[1800,1200] if i%2==0 else [1500,1000])
    rows.append(row)
    if not (out/"audit.json").exists():
        row.update(status="missing audit")
        continue
    data=read(folder/"layout.json")
    report=read(folder/"actual/report.json")
    audit,=read(out/"audit.json")["regions"]
    request=data["request"]
    assert (request["style"],request["size"],request["stone_scale"])==(row["style"],row["stock"],row["scale"])
    assert audit["holes"]==(2 if row["shape"]=="holes" else 0)
    assert audit["cells"]==len(data["faces"])
    grade=data["grade_distribution"]
    row["shape_repair"]=(folder/"failed-seeds").is_dir()
    row["refit_accepted"]=(folder/"before-refit").is_dir()
    row.update(status="exported",seed=data.get("effective_seed",request["seed"]),
               local=report["local_pass"],grade=grade["passed"],share=grade["area_share"],
               deviations=len(data["deviations"]),**audit)
    print(i,row["seed"],row["grade"],row["local"],audit["closure_error_mm2"],audit["coverage_error_mm2"])
(root/"summary.json").write_text(json.dumps(rows,indent=2))
