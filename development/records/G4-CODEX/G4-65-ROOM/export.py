from pathlib import Path
import json,sys
from nss_app.services import planar
root=Path(__file__).resolve().parent
raw=planar.calculation_view((root.parent/"G4-29-MATRIX/B43.dxf").read_bytes(),True)
for s in "BDEAC":
    case=root/"field"/f"{s}-1-1800-standard"/"1"
    d=json.loads((case/"layout.json").read_bytes())
    out=case/"plan.dxf"
    result=planar.export_plan(raw,[d],out)
    (case/"readback.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(s,result["faces"],result["seams"],result["deviations"],result["regions"][0]["closure_error_mm2"],flush=True)
