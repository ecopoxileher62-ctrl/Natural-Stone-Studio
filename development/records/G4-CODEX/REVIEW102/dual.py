from pathlib import Path
import json
from shared_seam_runtime import thresholds,seam_quality
from stone_scale_factor import scaled_thresholds,reference_unit
root=Path(__file__).resolve().parent
file=next((root.parent/'STYLE-1219/final/B').rglob('layout.json'))
layout=json.loads(file.read_bytes())
base=thresholds('B')
factor=(120e6/234)**.5/reference_unit('B')
for rules in [base,scaled_thresholds(base,factor)]:
 print(rules["long_straight_min_mm"],sum(not seam_quality.seam_metrics(s,rules,"B")["passed"] for s in layout["seams"]),len(layout["seams"]))
