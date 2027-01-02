from full import *
import curve_trial,planar_speed
from narrow_stone_repair import np, _measure, _owner_edges, _passes, _face

def balance_area_pairs(edges, adj, net, target_shares):
    """Combine disjoint neighbours only when the actual union passes every
    stone gate and moves the area distribution toward the reference."""
    own = _owner_edges(edges)
    measures = {k: _measure(v, edges, net) for k,v in own.items()}
    grades = tuple(target_shares)
    def vector(m):
        return np.array([m["area"] if m["grade"].split(".")[-1]==g else 0. for g in grades])
    if not all(measures.values()):
        return edges,len(own),[]
    total = sum(m["area"] for m in measures.values())
    error = sum(map(vector, measures.values())) / total - np.array(list(target_shares.values()))
    candidates = []
    for i,edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        a,b = sorted(edge["owners"])
        boundary = sorted((set(own[a]) | set(own[b])) - {i})
        if len(boundary) != len(own[a])+len(own[b])-2:
            continue
        face = _face(boundary,edges)
        if face is None or face.interiors or abs(face.area-measures[a]["area"]-measures[b]["area"])>1e-4:
            continue
        union = _measure(boundary,edges,net)
        if _passes(union):
            delta = (vector(union)-vector(measures[a])-vector(measures[b])) / total
            candidates.append((i,a,b,delta))
    dropped, mapping, records = set(), {}, []
    while candidates:
        def cost(c):
            residual = error+c[3]
            return residual@residual
        best = min(candidates,key=cost)
        if cost(best) >= error@error-1e-12:
            break
        i,a,b,delta = best
        dropped.add(i)
        mapping[b] = a
        records.append({"merged":[a,b],"area_delta":delta.tolist()})
        error += delta
        candidates = [c for c in candidates if not {a,b}.intersection(c[1:3])]
    if not dropped:
        return edges,len(own),[]
    ids = {k:i for i,k in enumerate(sorted(set(own)-mapping.keys()))}
    result = []
    for i,edge in enumerate(edges):
        key = tuple(edge["nodes"])
        if i in dropped:
            del adj[key]
            continue
        owners = sorted(ids[mapping.get(k,k)] for k in edge["owners"])
        adj[key] = tuple(owners)
        result.append(dict(edge,owners=owners))
    return result,len(ids),records
for i in [3,6,25,14]:
 d=out/str(i)
 plan=json.loads((d/'scale-plan.json').read_bytes())
 planar_speed.set_largest_board('A',plan['reference_long_mm'],2163)
 edges=json.loads((d/'actual/geometry.json').read_bytes())['edges']
 adj={tuple(t['nodes']):t['owners'] for t in edges}
 result,n,changes=balance_area_pairs(edges,adj,[1800,1200],plan['target_area_share'])
 print(i,n,len(changes),[round(sum(c['area_delta'][k] for c in changes),3) for k in range(3)])
