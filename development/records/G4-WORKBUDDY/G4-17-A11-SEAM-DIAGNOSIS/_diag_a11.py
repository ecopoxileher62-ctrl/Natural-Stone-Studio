"""Diagnose the 11 residual added A seam deviations: failure type + why repair failed."""
import sys, json
from pathlib import Path

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/NSS-NATURAL-SEAM-QUALITY-001",
          WT / "development/records/G0-LIVE-REGION",
          WT / "development/records/G0-FIVE-JUNCTIONS",
          WT / "development/records/AB-VISUAL-RESTORE",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))

import seam_quality as SQ
from shared_seam_runtime import thresholds

RESIDUAL = [114, 171, 410, 420, 421, 454, 457, 493, 660, 663, 666]
NEW = WT / "development/records/G4-CODEX/G4-15/A-square-repaired/runs/2488e63568fb4fb39bf198d7e8c1b975/1/actual/geometry.json"
OLD = WT / "development/records/G4-CODEX/REVIEW102/matrix-final/A-1200x1200"
oldg = json.loads(next(OLD.rglob('geometry.json')).read_bytes())
g = json.loads(NEW.read_text(encoding='utf8'))
style = g['style']
rules = thresholds(style)
print('style', style, 'rules', json.dumps({k: rules[k] for k in rules if isinstance(rules[k], (int, float))}))

old_edges = oldg['edges']
new_edges = g['edges']
for idx in RESIDUAL:
    e = new_edges[idx]
    m = SQ.seam_metrics(e['points'], rules, style)
    run = m['straight_run']; bow = m['bow']
    # did the seam change from baseline?
    changed = e['points'] != old_edges[idx]['points'] if idx < len(old_edges) else None
    print(f"edge={idx:4d} owners={e['owners']} verts={m['vertices']} "
          f"fail={m['failures']} run={run['length_mm']:.1f}/{m['straight_run_limit_mm']:.1f} "
          f"bow={bow['bow_mm']:.2f} chord={bow['chord_mm']:.1f} changed_from_baseline={changed}")
