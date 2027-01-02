from pathlib import Path
import json
for d in sorted((Path(__file__).parent/'discrete').glob('[0-9]*/'),key=lambda d:int(d.name)):
 def report(sub):
    path=d/sub/'report.json'
    if not path.exists():return '-'
    r=json.loads(path.read_bytes())
    return ('OK' if r['local_pass'] else 'FAIL')+('+' if r['grade_distribution']['passed'] else '-')+str([round(x*100,1) for x in r['grade_distribution']['area_share'].values()])
 print(d.name,report('before-refit'),report('actual'),report('area-refit'),(d/'layout.json').exists())
