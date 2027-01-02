from field import *
for case,idx in [('inset/3',22),('cap/14',0)]:
 g=json.loads((root/case/'actual/geometry.json').read_bytes())
 for e in g['edges']:
    if idx in e['owners']:print(e['nodes'],e['owners'],[(round(x),round(y)) for x,y in (e['points'][0],e['points'][-1])])
