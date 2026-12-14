"""Independent audit of actual polylines, including intersections away from endpoints."""
from collections import defaultdict
from itertools import combinations
import numpy as np
from scipy.spatial import cKDTree
from shapely import STRtree

# Candidate policy in units of sqrt(domain_area/stone_count).
SHORT=.30
ALIGNED=.45
COS=np.cos(np.deg2rad(30))

def audit(lines,unit):
    if unit<=0 or not np.isfinite(unit):raise ValueError('bad scale')
    arms=defaultdict(list)
    bad=[]
    for i,line in enumerate(lines):
        xy=np.array(line.coords)
        if not line.is_simple or not line.length or np.any(np.linalg.norm(np.diff(xy,axis=0),axis=1)==0):
            bad.append(['degenerate',i])
        for end in (0,-1):
            pt=tuple(xy[end])
            vec=xy[-1-end]-xy[end]
            arms[pt].append((i,vec/max(np.linalg.norm(vec),1.e-12)))
    tree=STRtree(lines)
    for i,line in enumerate(lines):
        for j in tree.query(line,predicate='intersects'):
            if j<=i:continue
            other=lines[j]
            hit=line.intersection(other)
            if hit.geom_type!='Point' or hit.coords[0] not in (line.coords[0],line.coords[-1]) or hit.coords[0] not in (other.coords[0],other.coords[-1]):
                bad.append(['cross_or_overlap',i,int(j),list(hit.bounds)])
    nodes=[p for p,v in arms.items() if len(v)==3]
    four=[p for p,v in arms.items() if len(v)>=4]
    close=[]
    if nodes:
        for i,j in sorted(cKDTree(nodes).query_pairs(ALIGNED*unit)):
            a,b=nodes[i],nodes[j]
            length=float(np.linalg.norm(np.subtract(a,b))/unit)
            common={k for k,_ in arms[a]} & {k for k,_ in arms[b]}
            va=[v for k,v in arms[a] if k not in common]
            vb=[v for k,v in arms[b] if k not in common]
            rays=va+vb
            aligned=any(min(-float(x@y),-float(z@w))>=COS
                        for x,y,z,w in combinations(rays,4)
                        for x,y,z,w in ((x,y,z,w),(x,z,y,w),(x,w,y,z)))
            if length<=SHORT or aligned:close.append([a,b,length,aligned])
    distance=float(cKDTree(nodes).query(nodes,k=2)[0][:,1].min()/unit) if len(nodes)>1 else None
    return dict(four=four,near=close,intersections=bad,minimum_spacing=distance,
                ok=not (four or close or bad))
