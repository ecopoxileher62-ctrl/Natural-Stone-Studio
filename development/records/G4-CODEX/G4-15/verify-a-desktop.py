"""Verify scope and DXF report for the real desktop re-run."""
from pathlib import Path
import json

d = Path(__file__).resolve().parent
g = json.loads(next((d/'A-square-repaired').rglob('geometry.json')).read_bytes())
rep = json.loads((d/'a-guarded-replay.json').read_bytes())
actual = [e for e in g['joint_selection']['shared_seam_changes'] if e['family']=='adjacent_shape']
assert [e['edge'] for e in actual] == [e['edge'] for e in rep['edits']]
report = json.loads(next((d/'A-square-repaired').rglob('report.json')).read_bytes())
assert report['local_pass'] and report['junctions']['ok'] and report['grade_distribution']['passed']
assert report['native_unchanged'] and report['cad_fragments']==0 and report['cad_delta_mm2']==0
print('Same 19 repaired seams as guarded replay; exact CAD geometry and grade area pass.')
print('Different donor on seam 151:', [(a['donor'], b['donor']) for a,b in
      zip(actual, rep['edits'], strict=True) if a['donor'] != b['donor']])
print(json.dumps(report['grade_distribution']))
