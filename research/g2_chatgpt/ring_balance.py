"""Jointly slide the ends of neighbouring seams along native CAD spans."""
from collections import defaultdict
from itertools import combinations
import numpy as np
from shapely.geometry import LineString


def rebalance(edges, unresolved, curves, origin, style, rules, unit, net, limits, target):
    from field_limits import GRADER
    from grade_bands import SPEC_AREA_TOLERANCE
    from junctions import audit
    from shared_seam_runtime import _owner_is_valid, _owner_shape, seam_quality

    lines = [LineString(e['points']) for e in edges]
    incident, arms = defaultdict(list), defaultdict(list)
    for i,e in enumerate(edges):
        for k in e['owners']:
            incident[k].append(i)
        for n in e['nodes']:
            arms[n].append(i)
    def measure(k, network):
        face = _owner_shape(tuple(network[i] for i in incident[k]),True)[0]
        return GRADER.classify('sample',face).grade.value, face.area

    if not all(_owner_is_valid(lines,incident,k,limits,net) for k in incident):
        return edges,[]
    stats = {k:measure(k,lines) for k in incident}
    pending = {r['edge']:r for r in unresolved}
    pairs = {i:tuple(e['owners']) for i,e in enumerate(edges) if len(e['owners'])==2}
    def objective(values):
        total = sum(a for g,a in values.values())
        shares = {k:sum(a for g,a in values.values() if g==k)/total for k in target}
        gap = sum(max(lo-shares[k],shares[k]-hi,0.) for k,(lo,hi) in SPEC_AREA_TOLERANCE.items())
        ss = sum(values[a][0]==values[b][0]=='S' for a,b in pairs.values())
        return gap,ss,sum(abs(shares[k]-target[k]) for k in target)

    from functools import lru_cache
    @lru_cache(None)
    def slide(i,owner,side,fraction):
        # Intermediate samples on a single span may be redistributed.
        # Never slide across a source vertex or a third owner's contact.
        node = edges[i]['nodes'][side]
        wall = [j for j in arms[node] if edges[j].get('source_interval')]
        if len(wall)!=2 or len(arms[node])!=3:
            return {}
        paths = {}
        for j in wall:
            e = edges[j]
            span = e['source_interval'][0]
            chain = []
            v = node
            while True:
                e = edges[j]
                _,a,b = e['source_interval']
                if e['nodes'][1]==v:
                    a,b = b,a
                chain.append((v,a))
                v = e['nodes'][1-e['nodes'].index(v)]
                if len(arms[v])!=2:
                    break
                j, = set(arms[v])-{j}
                ref = edges[j].get('source_interval')
                if not ref or ref[0]!=span:
                    break
            paths[e['owners'][0]] = span,chain,b
        if set(paths)!=set(pairs[i]):
            return {}
        span,chain,end = paths[next(k for k in pairs[i] if k!=owner)]
        s,other,far = paths[owner]
        if s!=span or chain[0][1]!=other[0][1]:
            return {}
        start = chain[0][1]
        if (far-start)*(end-start)>=0:
            return {}
        # Keep a full aligned junction window on the donor plate, even
        # when a span also contains intermediate CAD sampling vertices.
        from junctions import ALIGNED
        remaining = incident[next(k for k in pairs[i] if k!=owner)]
        fixed = [np.asarray(lines[j].coords[q]) for j in remaining if j in pairs and j!=i
                 for q in (0,-1)]
        c = curves[span]
        def safe(t):
            point = np.asarray(c.at(t))-origin
            return all(np.linalg.norm(point-u)>ALIGNED*unit+1 for u in fixed)
        bound = end
        if not safe(end):
            lo,hi = start,end
            for _ in range(12):
                mid = (lo+hi)/2
                if safe(mid):
                    lo = mid
                else:
                    hi = mid
            bound = lo
        dest = start+fraction*(bound-start)
        if abs(dest-start)<1.e-9:
            return {}
        return {v:(span,t+(dest-start)*(bound-t)/(bound-start))
                for path,bound in ((chain,end),(other,far)) for v,t in path}

    def build(moves):
        updated = {}
        for i in {j for n in moves for j in arms[n]}:
            e = edges[i]
            ref = e.get('source_interval')
            if ref:
                span,a,b = ref
                u,v = e['nodes']
                x = moves.get(u,(span,a))[1]
                y = moves.get(v,(span,b))[1]
                if (x-y)*(a-b)<=0:
                    return None
                c = curves[span]
                pts = [np.asarray(c.at(t))-origin for t in c.samples(x,y,.01)]
                if u not in moves:
                    pts[0] = e['points'][0]
                if v not in moves:
                    pts[-1] = e['points'][-1]
                updated[i] = dict(e,points=np.asarray(pts).tolist(),source_interval=[span,x,y])
            else:
                xy = np.asarray(e['points'])
                z = xy[:,0]+1j*xy[:,1]
                ends = xy[[0,-1]].copy()
                for side,n in enumerate(e['nodes']):
                    if n in moves:
                        span,t = moves[n]
                        ends[side] = np.asarray(curves[span].at(t))-origin
                a,b = ends[:,0]+1j*ends[:,1]
                w = a+(z-z[0])*(b-a)/(z[-1]-z[0])
                pts = np.column_stack((w.real,w.imag))
                pts[[0,-1]] = ends
                updated[i] = dict(e,points=pts.tolist())
        return updated

    changes = []
    edges = list(edges)
    for k in sorted(stats,key=lambda k: -stats[k][1]):
        original = objective(stats)
        if not original[0]:
            break
        if stats[k][0]=='P':
            continue
        best = None
        score = original
        seams = [i for i in incident[k] if i in pairs]
        for left,right in combinations(seams,2):
            owners = set(pairs[left]+pairs[right])
            if len(owners)!=3:
                continue
            seen = set()
            for portion in (.98,.72,.49,.25):
                for a,b in ((0,0),(1,1),(0,1),(1,0),(2,2),(2,0),(2,1),(0,2),(1,2),(3,4),(4,3),(3,3),(4,4),(3,0),(3,1),(4,0),(4,1),(0,3),(1,3),(0,4),(1,4)):
                    moves = {}
                    for i,side in ((left,a),(right,b)):
                        for end in ((0,1) if side>=2 else (side,)):
                            grow = side<3 or side-3==end
                            owner = k if grow else next(x for x in pairs[i] if x!=k)
                            moves.update(slide(i,owner,end,portion))
                    signature = tuple(sorted(moves.items()))
                    if not moves or signature in seen:
                        continue
                    seen.add(signature)
                    trial = build(moves)
                    if not trial:
                        continue
                    network = list(lines)
                    for i,e in trial.items():
                        network[i] = LineString(e['points'])
                    # Independent orientation of the same two sampled
                    # seams gives the shoulder to either neighbour.
                    base_edges, base_lines = trial,network
                    for mask in (0,3,1,2):
                        trial,network = base_edges.copy(),base_lines.copy()
                        for bit,idx in enumerate((left,right)):
                            if mask & (1<<bit) and idx in trial:
                                xy = np.asarray(trial[idx]['points'])
                                adjusted = xy[0]+xy[-1]-xy[::-1]
                                adjusted[[0,-1]] = xy[[0,-1]]
                                trial[idx] = dict(trial[idx],points=adjusted.tolist())
                                network[idx] = LineString(adjusted)
                        if not _owner_is_valid(network,incident,k,limits,net):
                            continue
                        main = measure(k,network)
                        if main[0]==stats[k][0]:
                            continue
                        if not all(_owner_is_valid(network,incident,o,limits,net) for o in owners-{k}):
                            continue
                        updated = dict(stats)
                        updated.update((o,measure(o,network)) for o in owners)
                        new = objective(updated)
                        if new>=score or new[1]>original[1]:
                            continue
                        metrics = {i:seam_quality.seam_metrics(e['points'],rules,style) for i,e in trial.items() if i in pairs}
                        if any(not m['passed'] and (i not in pending or not set(m['failures']).issubset(pending[i]['failures'])) for i,m in metrics.items()):
                            continue
                        if not audit(network,unit)['ok']:
                            continue
                        best = moves,trial,network,updated,metrics
                        score = new
        if best:
            slide.cache_clear()
            moves,trial,lines,stats,metrics = best
            for i,e in trial.items():
                edges[i] = e
            for i,m in metrics.items():
                if m['passed']:
                    pending.pop(i,None)
                else:
                    pending[i] = dict(pending[i],start_mm=edges[i]['points'][0],failures=m['failures'],
                        straight_run_mm=m['straight_run']['length_mm'],straight_run_limit_mm=m['straight_run_limit_mm'],bow_ratio=m['bow']['bow_ratio'])
            changes.extend(dict(family='area_contact',node=n,span=s,to=t,owner=k) for n,(s,t) in moves.items())
    # A common displacement can transfer area without forcing a grade
    # transition. Prefer a passing seam when both choices preserve shares.
    for i,owners in pairs.items():
        a,b = owners
        old_score = objective(stats)
        if old_score[0]==0 or (stats[a][0]==stats[b][0] and i not in pending):
            continue
        best = None
        score = old_score
        seen = set()
        for k in owners:
            for portion in (.85,.45,.16):
                for sides in ((0,1),(0,),(1,)):
                    moves = {}
                    for side in sides:
                        moves.update(slide(i,k,side,portion))
                    signature = tuple(sorted(moves.items()))
                    if not moves or signature in seen:
                        continue
                    seen.add(signature)
                    trial = build(moves)
                    if not trial:
                        continue
                    network = list(lines)
                    for j,e in trial.items():
                        network[j] = LineString(e['points'])
                    if not all(_owner_is_valid(network,incident,o,limits,net) for o in owners):
                        continue
                    updated = stats.copy()
                    updated.update((o,measure(o,network)) for o in owners)
                    new = objective(updated)
                    if new[0]>old_score[0]+1.e-10 or new[1]>old_score[1]:
                        continue
                    m = seam_quality.seam_metrics(trial[i]['points'],rules,style)
                    if not m['passed']:
                        continue
                    rank = (new[0]-(.005 if i in pending else 0.),*new[1:])
                    if rank>=score or not audit(network,unit)['ok']:
                        continue
                    score = rank
                    best = moves,trial,network,updated
        if best:
            slide.cache_clear()
            moves,trial,lines,stats = best
            for j,e in trial.items():
                edges[j] = e
            pending.pop(i,None)
            changes.extend(dict(family='area_contact',node=n,span=s,to=t,edge=i) for n,(s,t) in moves.items())
    # Shift a bend along its chord without changing endpoints, lateral
    # offsets or sample count. Recheck both complete owners and all gates.
    for i,record in list(pending.items()):
        if set(record["failures"]) != {"LONG_STRAIGHT_RUN"}:
            continue
        xy = np.asarray(edges[i]["points"])
        u = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
        u /= u[-1]
        # Parallel displacements have zero pairwise cross products. Remove
        # the shoelace-area component to conserve both face areas exactly.
        chord = xy[-1]-xy[0]
        tangent = xy[2:]-xy[:-2]
        gradient = chord[0]*tangent[:,1]-chord[1]*tangent[:,0]
        weight = u*(1-u)
        if gradient@gradient > 0:
            weight[1:-1] -= gradient*((gradient@weight[1:-1])/(gradient@gradient))
        delta = weight[:,None]*chord
        for gain in (.025,-.025,.05,-.05,.1,-.1,.2,-.2):
            points = xy+gain*delta
            if not seam_quality.seam_metrics(points,rules,style)["passed"]:
                continue
            network = lines.copy()
            network[i] = LineString(points)
            if not all(_owner_is_valid(network,incident,k,limits,net) for k in pairs[i]):
                continue
            updated = stats.copy()
            updated.update((k,measure(k,network)) for k in pairs[i])
            if any(stats[k][0]!=updated[k][0] for k in pairs[i]):
                continue
            if objective(updated)[0]>objective(stats)[0]+1.e-10 or not audit(network,unit)['ok']:
                continue
            lines,stats = network,updated
            edges[i] = dict(edges[i],points=points.tolist())
            del pending[i]
            changes.append(dict(family='ring_bend',edge=i,gain=gain))
            break
    unresolved[:] = list(pending.values())
    return edges,changes
