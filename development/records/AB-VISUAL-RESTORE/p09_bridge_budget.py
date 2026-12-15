"""Can two separate three-way joints leave room for a fifth, bridging stone?
Discrete rim budget only. No generated seams or extrapolation to other sites.
"""
from p09_sectors import sample,sites,geometry
from p09_offset import OUT,context,dist,monotonic,json,Counter
from p09_compatible import compatible_cost


def audit():
    start=monotonic()
    p,v,_,forbidden=sample()
    bg=context()[-1]
    nodes=[q for s in bg for q in (s.coords[0],s.coords[-1])]
    clear=[min(dist(q,r) for r in nodes) for q in v]
    ids=sorted(i for i in sites(p,v,forbidden) if clear[i]>=45)
    n=len(v)
    turns,_=geometry._vertex_turns(v)
    costs={}
    for i in ids:
        events=[(0.,90.,v[i])]
        s=0
        starts=[]
        for d in range(1,n):
            j=(i+d)%n
            s+=dist(v[j-1],v[j])
            if s>1260:break
            if j in ids and s>=145:
                costs[i,j]=compatible_cost(events,s,starts),s
            if clear[j]<.001:starts.append(len(events))
            events.append((s,turns[j][1],v[j]))
    # Two adjacent outer stones per Y. Each reserves a junction corner.
    # The central bridge has two separate rim arcs and both Y corners.
    pair={}
    for (i,j),(c,s) in costs.items():
        if c<=7 and s>=400:
            pair.setdefault(i,[]).append(j)
    wings=[(a,b,c) for a in pair for b in pair[a] for c in pair.get(b,[])]
    hist=Counter()
    best=None
    viable=[]
    for a,b,c in wings:
        if monotonic()-start>19:raise TimeoutError
        for d,e,f in wings:
            if a>=d or not (0<(b-a)%n<(c-a)%n<(d-a)%n<(e-a)%n<(f-a)%n):continue
            if (c,d) not in costs or (f,a) not in costs:continue
            budget=costs[c,d][0]+costs[f,a][0]+2
            hist[budget]+=1
            case=(budget,[a,b,c,d,e,f])
            if best is None or case<best:best=case
            if budget<=8:viable.append(case)
    data=dict(sites=ids,bridge_budget=hist,best=best,within_budget=len(viable),
              examples=viable[:8],scope='Discrete separated turns only. Net stock and full counters unverified.')
    print(hist,best,len(viable))
    (OUT/'bridge-budget.json').write_text(json.dumps(data,indent=2)+'\n')

if __name__=='__main__':
    audit()
