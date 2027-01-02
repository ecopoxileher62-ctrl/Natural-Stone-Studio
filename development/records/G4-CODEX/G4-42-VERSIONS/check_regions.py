from pathlib import Path
from nss_app.services import planar,project_store
import json
here=Path(__file__).resolve().parent
p,assets,warnings=project_store.open_project(here/"regions.nssproj")
raw=planar.calculation_view(assets[p.workspace["cad"]],True)
layouts=planar.generate(raw,p.workspace["settings"],here/"actual",43,print)
for item,mode in zip(layouts,["equal","variable"],strict=True):
    print(item["request"],len(item["faces"]),min(item["joint_widths_mm"]),max(item["joint_widths_mm"]))
    assert item["request"]["joint_mode"]==mode
print(planar.export_plan(raw,layouts,here/"regions.dxf"))
