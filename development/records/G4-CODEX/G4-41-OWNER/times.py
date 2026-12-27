from pathlib import Path
import ast,json,statistics
root=Path(__file__).resolve().parent
for folder,cases in ((root.parent/'G4-40-SCORE',['final','repeat','third']),(root,['first','repeat','third']),(root,['wider','seven'])):
    rows=[]
    print(folder.name,'case generation total seam front pending jobs')
    for case in cases:
        d=folder/case/'C1800'
        r=json.loads((d/'result.json').read_bytes())
        phases=[float(l.split()[0]) for l in (d/'1/phases.log').read_text(encoding='utf8').splitlines() if '共享缝校核' in l]
        s=ast.literal_eval(next(l[11:] for l in (d/'1/worker.log').read_text(encoding='utf8').splitlines() if l.startswith('prediction ')))
        row=(r['seconds'],r['total'],phases[-1]-phases[0],s['front_wait'],s['pending_wait'],s['submitted'])
        print(case,*[round(v,3) for v in row])
        rows.append(row)
    if len(rows)==3:
        print('mean',*[round(statistics.mean(col),3) for col in zip(*rows)])
