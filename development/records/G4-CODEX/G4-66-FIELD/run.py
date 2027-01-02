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
    if stage.startswith("field"):
        cases.append((s,1800,"standard",source,1))
    else:
        for stock in (1800,1500):
            for scale in ("standard","large","small"):
                cases.append((s,stock,scale,nj,8))
def run(case):
    s,l,scale,file,idx=case
    folder=root/stage/f"{s}-{idx}-{l}-{scale}"
    if folder.exists() or (len(sys.argv)>4 and folder.name not in sys.argv[4:]): return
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

