"""Compare actual owner adjacency, counting each neighbouring pair once."""
from full import *
def metrics(path):
    layout=json.loads((path/'layout.json').read_bytes())
    data=json.loads((path/'actual/geometry.json').read_bytes())
    grades={f['id']:f['grade'] for f in layout['faces']}
    pairs={tuple(sorted(e['owners'])) for e in data['edges'] if len(e['owners'])==2}
    from collections import Counter
    frequencies=Counter(''.join(sorted((grades[a],grades[b]))) for a,b in pairs)
    return dict(boards=len(grades),grades=dict(Counter(grades.values())),
                neighbours=len(pairs),pairs=dict(frequencies),deviations=len(layout['deviations']),
                shares=layout['grade_distribution']['area_share'])
if __name__=='__main__':
    rows=[]
    for i in (3,4,6,9,21,25):
        old=metrics(root.parent/'G4-46-NJ'/{3:'polish',4:'refined',6:'paired',25:'refined'}.get(i,'full')/str(i))
        new=metrics(root/{3:'final'}.get(i,'full')/str(i))
        print(i,old['deviations'],new['deviations'],old['pairs'].get('SS',0),new['pairs'].get('SS',0),old['neighbours'],new['neighbours'])
        rows.append(dict(region=i,previous=old,current=new))
    (root/'distribution.json').write_text(json.dumps(rows,indent=2))
