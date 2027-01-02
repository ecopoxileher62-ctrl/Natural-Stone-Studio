"""Read generated app layouts, check retained inputs and export DXF via desktop service."""
from pathlib import Path
import sys,json
from nss_app.services import planar
planar.engine_path()
from board_clearance import reverses
for name in sys.argv[1:]:
    folder=Path(__file__).resolve().parent/name
    req=json.loads((folder/"request.json").read_bytes())
    data=json.loads((folder/"layout.json").read_bytes())
    gate=json.loads((folder/"actual/report.json").read_bytes())
    assert gate["local_pass"] and gate["native_unchanged"] and gate["area_error_mm2"]==0
    assert data.get("effective_seed",data["request"]["seed"])==req["seed"]
    assert all(data["request"][k]==v for k,v in req.items())
    report=planar.export_plan((folder/"source.dxf").read_bytes(),[data],folder/"export.dxf")
    assert report["regions"][0]["closure_error_mm2"]==0
    report["reversals"]=sum(bool(reverses(s)) for s in data["seams"])
    report["grades"]=data["grade_distribution"]
    report["maximum"]=data["scale"]["envelope_mm"]
    (folder/"readback.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(name,report["faces"],report["seams"],report["deviations"],report["reversals"],report["grades"]["area_share"],report["grades"]["passed"],report["maximum"])

