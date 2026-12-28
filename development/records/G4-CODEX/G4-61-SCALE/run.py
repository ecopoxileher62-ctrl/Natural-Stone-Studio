from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from nss_app.services import planar
import os,sys,traceback,json
root=Path(__file__).resolve().parent
os.environ["NSS_FIXED_SEED_TEST"]="1"
stage=sys.argv[1]
source=root.parent/"G4-29-MATRIX/B43.dxf"
nj=root.parent/"G4-48-NJ/南京大区碎拼.dxf"
cases=[]
for s in sys.argv[2]:
    if stage!="grid":
        cases.append((s,1200 if stage=="square" else 1800,"standard",source,1))
    if stage in ("grid","pilot","pairs","contrast"):
        for stock in ([1800,1500] if stage=="grid" else [1800]):
            for scale in (["standard","small","large"] if stage=="grid" else ["standard"]):
                if stage=="grid" and s in "DE" and stock==1800 and scale=="standard":
                    continue  # already measured with the corresponding 120 m² run
                cases.append((s,stock,scale,nj,8))

def run(case):
    s,l,scale,file,idx=case
    folder=root/stage/f"{s}-{idx}-{l}-{scale}"
    folder.mkdir(exist_ok=False,parents=True)
    cfg=dict(style=s,size=[l,l if stage=="square" else l*2//3],stone_scale=scale,layout="reference")
    try:
        raw=planar.calculation_view(file.read_bytes(),True)
        planar.generate(raw,{"all":cfg},folder,43,lambda msg:None,region_ids=(idx,))
        d=json.loads((folder/str(idx)/"layout.json").read_bytes())
        assert d["request"]["reference"]==planar.references()[s][1] and d["request"]["seed"]==43
        print(folder.name,len(d["faces"]),d["grade_distribution"]["passed"],len(d["deviations"]),flush=True)
    except Exception as e:
        (folder/"failed.txt").write_text(traceback.format_exc(),encoding="utf8")
        print(folder.name,"FAILED",str(e)[:100],flush=True)
with ThreadPoolExecutor(int(sys.argv[3])) as pool:
    list(pool.map(run,cases))

