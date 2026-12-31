import json,sys,traceback
from pathlib import Path
from planar_worker import run,EXECUTION_BUDGET_SECONDS
root=Path(__file__).resolve().parent
style=sys.argv[1]
folder=root.parent/"G4-84-REGIONS"/("contacts/1/1" if style=="B" else "alternate/4/1")
scale=json.loads((folder/"scale-plan.json").read_bytes())
baseline=json.loads((folder/"actual/report.json").read_bytes())["grade_distribution"]
scale.update(whole_board_targets=True,compact_owners=True)
if style=="B":
    scale.update(layout_feedback=baseline["area_share_delta"],balance_nodes=True,balance_contacts=True)
out=root/sys.argv[2]/style/"area-refit"
out.mkdir(parents=True)
try:
 print(run(folder/"source.dxf",style,43,scale["piece_count"],(1800,1200),out,folder/"limits.json",desktop=True,reference_layout=True,scale_plan=scale,budget=EXECUTION_BUDGET_SECONDS))
except Exception as exc:
 traceback.print_exc()
 for f,_ in traceback.walk_tb(exc.__traceback__):
    if f.f_code.co_name=="project":
        print({k:str(v) for k,v in f.f_locals.items() if k in ("point","match","edge","node")})
        node=f.f_locals["node"]
        print([(k,v) for k,v in f.f_locals["refs"].items() if node in k])
        selection=f.f_back.f_locals.get("selection",{})
        print([s for s in selection.get("slides",[]) if s["node"]==node])
 raise SystemExit(1)
