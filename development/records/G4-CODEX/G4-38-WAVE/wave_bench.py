"""Alternate the old and new wave gate on identical C curves, same process."""
from pathlib import Path
import json, time, subprocess, statistics, importlib
import curve_trial, planar_speed, shared_seam_runtime as runtime
root=Path(__file__).resolve().parent
edges,style,*_=json.loads((root.parent/'G4-32-PERF/baseline/input.json').read_bytes())
points=[e['points'] for e in edges if len(e['owners'])==2]
old={'__file__':planar_speed.__file__}
src=subprocess.check_output(['git','show','bf1d741:research/g2_chatgpt/planar_speed.py'],cwd=root)
exec(compile(src,'baseline_speed.py','exec'),old)
q=runtime.seam_quality
times={'before':[],'after':[]}
first=None
for name in ('before','after','after','before','before','after'):
    importlib.reload(q)
    (old['install_seam_math'] if name=='before' else planar_speed.install_seam_math)()
    start=time.perf_counter()
    rows=[q.mechanical_profile(p) for p in points]
    times[name].append(time.perf_counter()-start)
    if first is None:
        first=rows
    assert first==rows
for name,ts in times.items():
    print(name,len(points),ts,'median',statistics.median(ts))
