"""Compare actual owner adjacency, counting each neighbouring pair once."""
from full import *
def metrics(path):
    layout=json.loads((path/'layout.json').read_bytes())
    data=json.loads((path/'actual/geometry.json').read_bytes())
    grades={f['id']:f['grade'] for f in layout['faces']}
    pairs={tuple(sorted(e['owners'])) for e in data['edges'] if len(e['owners'])==2}
    from collections import Counter
    frequencies=Counter(''.join(sorted((grades[a],grades[b]))) for a,b in pairs)
    small={k for k,v in grades.items() if v=='S'}
    groups=[]
    while small:
        group={small.pop()}
        while True:
            near={v for edge in pairs if group.intersection(edge) for v in edge}&small
            if not near: break
            group.update(near)
            small-=near
        groups.append(sorted(group))
    groups.sort(key=len,reverse=True)
    return dict(groups=groups,boards=len(grades),grades=dict(Counter(grades.values())),
                neighbours=len(pairs),pairs=dict(frequencies),deviations=len(layout['deviations']),
                shares=layout['grade_distribution']['area_share'])

if __name__=='__main__':
    rows={}
    for name,folder in [('previous',root.parent/'G4-47-NJ'/'full'),('new',root/'balanced'),('regen',root/'regen')]:
        r=metrics(folder/'25')
        rows[name]=r
        print(name,r)
    (root/'distribution.json').write_text(json.dumps(rows,indent=2))
