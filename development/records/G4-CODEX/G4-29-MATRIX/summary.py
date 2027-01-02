"""Read saved artifacts, distinguish retry seeds and gross vs net area."""
from matrix import root, json, planar
from shapely.geometry import Polygon
import hashlib
from paving_controls import audit_joints

def read(f):
    return json.loads(f.read_bytes())

def check(directory):
    result=read(directory/'result.json')
    if 'failure' in result:
        print(directory.name, result['failure'].splitlines()[-1])
        return []
    rows=[]
    for path in sorted(directory.glob('*/layout.json')):
        layout=read(path)
        report=read(path.parent/'actual/report.json')
        geometry=read(path.parent/'actual/geometry.json')
        audit_joints(layout)
        grades={f['id']:f['grade'] for f in layout['faces']}
        edges=[e['owners'] for e in geometry['edges'] if len(e['owners'])==2]
        pairs=[sorted((grades[i],grades[j])) for i,j in edges]
        net={k:sum(Polygon(f.get('net_ring',f['ring'])).area for f in layout['faces']
                   if f['grade']==k) for k in 'PMS'}
        gross=layout['grade_distribution']
        row=dict(case=directory.name,region=path.parent.name,
                 seed=layout.get('effective_seed',layout['request']['seed']),
                 local=report['local_pass'],area_error=report.get('area_error_mm2'),
                 count=len(grades),remaining_mm=layout['scale']['remaining_mm'],
                 gross=gross['area_share'],target=gross['target_area_share'],
                 grade_pass=gross['passed'],net={k:v/sum(net.values()) for k,v in net.items()},
                 PS=pairs.count(['P','S']),SS=pairs.count(['S','S']),
                 deviations=len(layout['deviations']),seams=len(edges),
                 geometry=hashlib.sha256(json.dumps(layout['seams']).encode()).hexdigest(),
                 seconds=result['seconds'])
        rows.append(row)
        print(directory.name,row['seed'],row['count'],round(row['remaining_mm'],1),
              [round(100*x,2) for x in row['gross'].values()],row['grade_pass'],
              row['PS'],row['SS'],row['deviations'],row['geometry'][:7])
    return rows

if __name__=='__main__':
    rows=[row for path in sorted(root.glob('*/result.json')) for row in check(path.parent)]
    (root/'summary.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
