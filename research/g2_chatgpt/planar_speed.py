"""Desktop-only acceleration. Preserve clip order and all final geometry gates."""
import time
from collections import defaultdict
from shapely.geometry import LineString
import numpy as np
from shapely.geometry import Polygon


def power_cells(centres, weights, domain):
    from prototype import clip
    lo, bottom, hi, top = domain.bounds
    planes = ((centres**2).sum(axis=1)-weights)/2
    maximum = max(weights)
    result = []
    for i, centre in enumerate(centres):
        vertices = [(lo,bottom),(hi,bottom),(hi,top),(lo,top)]
        distances = ((centres-centre)**2).sum(axis=1)
        for k, j in enumerate(np.argsort(distances)):
            if i == j:
                continue
            if k and k % 8 == 0:
                # Every point in the convex cell is within R. A remaining
                # site at D cannot win if (D-R)^2-max_w > R^2-w_i.
                radius = max(np.hypot(x-centre[0], y-centre[1]) for x,y in vertices)
                guard = 1e-7 * max(1.,abs(lo),abs(bottom),abs(hi),abs(top),np.sqrt(abs(maximum)))
                if np.sqrt(distances[j]) > radius + np.sqrt(radius**2 + (maximum-weights[i])) + guard:
                    break
            vertices = clip(vertices, *(centres[j]-centre), planes[j]-planes[i])
            if len(vertices) < 3:
                break
        result.append(Polygon(vertices).intersection(domain) if len(vertices)>=3 else Polygon())
    return result


def phase(folder, name):
    with (folder / "phases.log").open("a", encoding="utf8") as log:
        print(time.monotonic(), name, file=log)



# Based on frozen prototype.scaffold and regions.extract. Spatial queries
# only filter candidates. Exact boundary predicates and ordering are retained.
def scaffold(domain, n, seed, style, deadline):
    from math import sqrt
    from time import monotonic
    from prototype import relax_centres
    from shapely.affinity import scale, translate
    from shapely import contains_xy, STRtree
    unit = sqrt(domain.area/n)
    x0, y0, _, _ = domain.bounds
    normalized = scale(translate(domain,-x0,-y0),1/unit,1/unit,origin=(0,0))
    rng = np.random.default_rng(seed)
    xmin,ymin,xmax,ymax = normalized.bounds
    centres = []
    for _ in range(n):
        pool = rng.uniform([xmin,ymin],[xmax,ymax],(256,2))
        pool = pool[contains_xy(normalized, *pool.T)]
        if not len(pool):
            raise ValueError('No interior seed candidate')
        if centres:
            distances = ((pool[:,None,:]-np.array(centres))**2).sum(axis=2).min(axis=1)
            centres.append(pool[np.argmax(distances)])
        else:
            centres.append(pool[0])
    centres = np.array(centres)
    centres = relax_centres(centres,weights=np.zeros(n),region=normalized,deadline=deadline)
    weights = np.zeros(n)
    target = np.interp(np.linspace(.065,.955,n), np.linspace(0,1,len(style['area_quantiles'])),
                       style['area_quantiles'])
    rng.shuffle(target)
    target *= n/target.sum()
    for iteration in range(20):
        if monotonic() > deadline:
            raise TimeoutError('Scaffold budget')
        cells = power_cells(centres,weights,normalized)
        actual = np.array([p.area for p in cells])
        if min(actual) <= 1e-7:
            raise ValueError('Empty scaffold cell')
        jac = np.eye(n)*.0001
        boundaries = [cell.boundary for cell in cells]
        tree = STRtree(boundaries)
        for i in range(n):
            # Preserve the original summation order, skipping disjoint boxes.
            for j in sorted(int(k) for k in tree.query(boundaries[i]) if k < i):
                length = boundaries[i].intersection(boundaries[j]).length
                if length == 0:
                    continue
                conductance = length/(2*np.linalg.norm(centres[i]-centres[j]))
                jac[i,i] += conductance
                jac[j,j] += conductance
                jac[i,j] -= conductance
                jac[j,i] -= conductance
        step = np.linalg.solve(jac,target-actual)
        for damping in (1.,.5,.25,.125):
            trial = power_cells(centres,weights+damping*step,normalized)
            if min(p.area for p in trial) > .02 and sum((p.area-t)**2 for p,t in zip(trial,target)) < sum((actual-target)**2):
                weights += damping*step
                break
        else:
            break
    cells = power_cells(centres,weights,normalized)
    if any(p.geom_type != 'Polygon' or p.interiors for p in cells):
        raise ValueError('Disconnected or holed scaffold cell')
    return [translate(scale(p,unit,unit,origin=(0,0)),x0,y0) for p in cells], unit


def extract(cells,domain,n):
    from regions import network, EPS, linemerge, polygonize_full
    from shapely import STRtree
    paths=network(cells,domain)
    strip=domain.boundary.buffer(EPS)
    walls=[l for l in paths if strip.covers(l)]
    inner=linemerge([l for l in paths if not strip.covers(l)])
    lines=walls+([inner] if inner.geom_type=='LineString' else list(inner.geoms))
    polys,*rest=polygonize_full(lines)
    faces=[p for p in polys.geoms if domain.covers(p.representative_point())]
    if len(faces)!=n or any(not g.is_empty for g in rest):
        raise ValueError('Incomplete partition')
    boundaries = [face.boundary for face in faces]
    tree = STRtree(boundaries)
    nodes={};adj={}
    for j,line in enumerate(lines):
        key=tuple(nodes.setdefault(x,len(nodes)) for x in (line.coords[0],line.coords[-1]))
        owners=sorted(int(i) for i in tree.query(line) if boundaries[i].covers(line))
        if len(owners)!=(1 if j<len(walls) else 2) or key in adj or key[::-1] in adj or key[0]==key[1]:
            raise ValueError('Ambiguous scaffold')
        adj[key]=owners
    points=np.array(list(nodes))
    for k,q in enumerate(points):
        for r in [domain.exterior,*domain.interiors]:
            xy=np.array(r.coords)
            index=np.argmin(np.linalg.norm(xy-q,axis=1))
            if np.linalg.norm(xy[index]-q)<EPS:
                points[k]=xy[index]
                break
            x,y=xy[:-1],xy[1:]
            d=y-x
            t=np.clip(np.sum((q-x)*d,axis=1)/np.sum(d*d,axis=1),0,1)
            nearest=x+t[:,None]*d
            pos=np.argmin(np.linalg.norm(nearest-q,axis=1))
            if np.linalg.norm(nearest[pos]-q)<EPS:
                points[k]=nearest[pos]
                break
    return points,adj,np.array([p.area for p in faces])


def install():
    import field_limits, field_sample, regions
    from functools import lru_cache
    import prototype, joint_select, field_joint
    joint_select.reselect_seams = reselect_seams
    prototype.power_cells = regions.power_cells = power_cells
    regions.scaffold = scaffold
    regions.extract = extract
    original = batched_fit
    cached = lru_cache(maxsize=4096)(original)

    def fit(points, length=1200., width=600., tolerance=1e-7):
        return cached(tuple(map(tuple, points)), length, width, tolerance)

    field_joint.exact_stock_fit = fit
    regions.exact_stock_fit = field_sample.exact_stock_fit = field_limits.exact_stock_fit = fit

def reselect_seams(edges, profile, seed, focus=None, sweeps=3, budget=30.0):
    """Coordinate descent over the generator's own seam variant library.

    The score is ``field_joint.cost``, the function the generator itself
    uses to rank seam shapes. Re-scoring with a different function does not
    reproduce the result, so the generator's own function is used here.
    """
    from field_joint import cost, options

    internal = [i for i, e in enumerate(edges)
                if not e.get("source_interval") and len(e["owners"]) == 2]
    if focus:
        wanted = set(focus)
        internal = [i for i in internal if wanted & set(edges[i]["owners"])]
    rng = np.random.default_rng(seed)
    variants = {}
    for j in internal:
        variants[j] = [np.asarray(v).tolist() for v in options(
            {"points": edges[j]["points"]}, profile, rng,
            rng.random() < profile["both_sides"])]

    chosen = {i: e["points"] for i, e in enumerate(edges)}

    # The coordinate-descent loop scores many alternatives for one seam.
    # Previously every score rebuilt every LineString for each owning stone
    # and rescanned the complete edge list to discover that stone's edges.
    # Geometry objects are immutable here: candidate points are never edited
    # after construction. Reuse the exact same LineString objects and preserve
    # the original owner-edge order and coordinates.
    owner_edges = defaultdict(list)
    for edge_index, edge in enumerate(edges):
        for owner in edge["owners"]:
            owner_edges[owner].append(edge_index)
    chosen_lines = [LineString(chosen[i]) for i in range(len(edges))]
    candidate_lines = {}

    def line_for(edge_index, pts):
        if pts is chosen[edge_index]:
            return chosen_lines[edge_index]
        key = (edge_index, id(pts))
        line = candidate_lines.get(key)
        if line is None:
            line = LineString(pts)
            candidate_lines[key] = line
        return line

    def lines_of(stone_id, override=None):
        indices = owner_edges[stone_id]
        if override is None:
            return [chosen_lines[k] for k in indices]
        j, pts = override
        return [line_for(k, pts) if k == j else chosen_lines[k]
                for k in indices]

    def owner_score(j, pts):
        return sum(cost(lines_of(i, (j, pts))) for i in edges[j]["owners"])

    accepted = []
    start = time.monotonic()
    for sweep in range(sweeps):
        for j in internal:
            if time.monotonic() - start > budget:
                return chosen, accepted, True
            best = owner_score(j, chosen[j])
            best_pts = chosen[j]
            for k, pts in enumerate(variants[j]):
                value = owner_score(j, pts)
                if value < best - 1e-9:
                    best, best_pts = value, pts
            if best_pts is not chosen[j]:
                best_line = line_for(j, best_pts)
                chosen[j] = best_pts
                chosen_lines[j] = best_line
                accepted.append({"sweep": sweep, "seam": j,
                                 "owner_score": round(float(best), 4)})
    return chosen, accepted, False


def _init_score():
    import sys
    from stone_limit_worker import LIVE
    sys.path.insert(0, str(LIVE))
    import curve_trial  # bootstrap frozen dependency paths


def _score_seam(task):
    from regions import score
    from field_sample import GRADER
    from stone_limit_generation import candidate_penalty
    j, alternatives, sides, key, net, limits = task
    cpu_start = time.process_time()
    preferences = [0,.03,.8,1.8,9,{'A':2.,'B':1.2,'C':.35,'D':-.4,'E':-.2}[key]]
    values = []
    for variant, preference in zip(alternatives, preferences, strict=True):
        line = LineString(variant)
        scores = []
        for side in sides:
            face = [line if edge is None else edge for edge in side]
            scores.append(score(face, net) + candidate_penalty(
                face, limits, net, grader=GRADER, stock_fit=batched_fit))
        values.append(sum(scores) + preference)
    return j, int(np.argmin(values)), len(values)*len(sides), time.process_time()-cpu_start


# Same RNG calls as regions.allocate. Edges sharing an owner are ordered
# exactly as before. Each batch contains only mutually independent edits.
def allocate(pts,adj,key,seed,style,unit,net,deadline,walls, limits, trace, folder):
    from regions import bend, options, flowing
    from concurrent.futures import ProcessPoolExecutor
    import os
    rng=np.random.default_rng(seed)
    lines=[];links=defaultdict(list);variants={}
    for j,((a,b),owners) in enumerate(adj.items()):
        for i in owners:links[i].append(j)
        xy=pts[[a,b]]
        if len(owners)==2:
            xy=bend(*xy,style,rng,unit)
            variants[j]=options({'points':xy},style,rng,rng.random()<style['both_sides'])
            variants[j].append(flowing(pts[a],pts[b],style,rng))
            for variant in variants[j]:
                variant[[0,-1]]=pts[[a,b]]
        lines.append(walls[(a,b)] if walls and (a,b) in walls else LineString(xy))
    owners=list(adj.values())
    workers = min(6, max(1, (os.cpu_count() or 2)//2))
    trace["processes"] = workers
    with ProcessPoolExecutor(workers, initializer=_init_score) as pool:
        for sweep, order in enumerate((list(variants), list(variants)[::-1])):
            levels = defaultdict(list)
            last = defaultdict(int)
            for j in order:
                level = 1 + max(last[i] for i in owners[j])
                levels[level].append(j)
                for owner in owners[j]:
                    last[owner] = level
            done = 0
            for group in levels.values():
                if time.monotonic() > deadline:
                    raise TimeoutError("Shape allocation timeout")
                tasks = []
                for j in group:
                    sides = [[None if t == j else lines[t] for t in links[i]] for i in owners[j]]
                    tasks.append((j, variants[j], sides, key, net, limits))
                for j, k, calls, cpu in pool.map(_score_seam, tasks):
                    trace["score_cpu"] = trace.get("score_cpu", 0.) + cpu
                    lines[j] = LineString(variants[j][k])
                    trace["allocation_candidate_scores"] += calls
                done += len(group)
                phase(folder, f"分缝{1+sweep}/2（{done}/{len(variants)}）")
    return lines


# Frozen slide.optimize with a sparse clearance neighborhood.
def optimize(pts,adj,w,h,n,unit,target,clearance,net,domain=None):
    from slide import minimize, rings
    from scipy.spatial import cKDTree
    base=pts/unit
    # Extend the accepted #49 objective by parameterizing each boundary
    # contact with a distance along its original immutable segment.
    frame=np.tile(np.eye(2),(len(pts),1,1))
    free=np.ones_like(pts,dtype=bool)
    lo=-base
    hi=np.array([w,h])/unit-base
    if domain is None:raise ValueError('Source outline required')
    corners=set()
    contacts=[]
    owner={}
    for ring in [domain.exterior,*domain.interiors]:
        coords=np.array(ring.coords)
        for x,y in zip(coords,coords[1:]):
            delta=y-x
            length=np.linalg.norm(delta)
            axis=delta/length
            t=(pts-x)@axis
            distance=abs((pts-x)@np.array([-axis[1],axis[0]]))
            hit=(distance<2.e-5)&(t>=-2.e-5)&(t<=length+2.e-5)
            found=[]
            for k in np.flatnonzero(hit):
                if min(abs(t[k]),abs(t[k]-length))<2.e-5:
                    free[k]=False
                    corners.add(k)
                elif k not in corners:
                    frame[k,0]=axis
                    free[k,1]=False
                    lo[k,0]=-t[k]/unit
                    hi[k,0]=(length-t[k])/unit
                    owner[int(k)]=id(axis)
                found.append((float(t[k]),int(k)))
            contacts.append((axis,length,found))
    # A boundary contact may only slide inside its own source edge. Two
    # contacts on the same edge must also keep their order and stay apart:
    # without this a contact can slide onto its neighbour, which collapses
    # the boundary edge to zero length and leaves nothing to bind back to
    # the source curve.
    for axis,length,found in contacts:
        if not found:continue
        found.sort()
        for j,(tk,k) in enumerate(found):
            if not free[k,0] or owner.get(k)!=id(axis):continue
            tp=found[j-1][0] if j>0 else 0.
            tn=found[j+1][0] if j+1<len(found) else length
            margin=max(min(.25*(tk-tp),.25*(tn-tk)),1e-3)
            lo[k,0]=max(lo[k,0],(tp+margin-tk)/unit)
            hi[k,0]=min(hi[k,0],(tn-margin-tk)/unit)
    def unpack(x):
        displacement=np.zeros_like(base)
        displacement[free]=x
        return base+np.einsum('ni,nij->nj',displacement,frame)
    paths=rings(adj,n)
    for r in paths:
        q=base[r]
        if np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1))<0:r.reverse()
    prev,mid,nxt,face=np.array([(r[k-1],x,r[(k+1)%len(r)],i) for i,r in enumerate(paths) for k,x in enumerate(r)]).T
    size=max(map(len,paths))
    ids=np.array([r+[r[0]]*(size-len(r)) for r in paths])
    a,b=np.triu_indices(len(base),1)
    limits=np.where((np.bincount(mid,minlength=len(base))[a]>=2)&(np.bincount(mid,minlength=len(base))[b]>=2),clearance+.012,.22)
    # Use common node IDs, including perimeter contacts, independent of face order.
    angles=np.arange(72)*np.pi/72
    axes=np.array([np.cos(angles),np.sin(angles)])
    ix=np.arange(n)
    def loss(x):
        p=unpack(x)
        g=p-base
        val=.5*np.sum(g*g)
        # Zero-contribution pairs are outside both cutoffs. Preserve the
        # full dot product shape and original accumulation order.
        pairs = cKDTree(p).query_pairs(float(limits.max())+1e-8, output_type='ndarray')
        i,j = pairs.T
        indices = i*(2*len(p)-i-1)//2 + j-i-1
        pos = np.sort(indices)
        d = p[a[pos]]-p[b[pos]]
        le = np.maximum(1e-9,np.linalg.norm(d,axis=1))
        eps = np.zeros_like(limits)
        eps[pos] = np.minimum(0,le-limits[pos])
        val+=240*eps@eps
        grad=480*eps[pos,None]*d/le[:,None]
        np.add.at(g,a[pos],grad);np.add.at(g,b[pos],-grad)
        l=p[prev]-p[mid];r=p[nxt]-p[mid]
        ll=np.maximum(np.linalg.norm(l,axis=1)[:,None],1e-9)
        rr=np.maximum(np.linalg.norm(r,axis=1)[:,None],1e-9)
        L,R=l/ll,r/rr
        dot=np.sum(L*R,axis=1)
        excess=np.maximum(0,dot-.22)
        val+=4*excess@excess
        gl=8*excess[:,None]*(R-dot[:,None]*L)/ll
        gr=8*excess[:,None]*(L-dot[:,None]*R)/rr
        np.add.at(g,prev,gl);np.add.at(g,nxt,gr);np.add.at(g,mid,-gl-gr)
        area=.5*np.bincount(face,p[mid,0]*p[nxt,1]-p[mid,1]*p[nxt,0])
        support=(p@axes)[ids]
        spans=np.ptp(support,axis=1)
        narrow=np.argmin(spans,axis=1)
        across=(narrow+36)%72
        side=np.argmin(spans*np.roll(spans,36,axis=1),axis=1)
        other=(side+36)%72
        major=np.where(spans[ix,side]>spans[ix,other],side,other)
        length=spans[ix,major]
        # Leave real room for shoulder curvature before allocating every seam.
        wide=np.maximum(0,spans[ix,narrow]-(net[1]-30)/unit)
        long=np.maximum(0,spans[ix,across]-(net[0]-35)/unit)
        thin=np.minimum(0,area-length*229/unit)
        aspect=np.maximum(0,length**2-2.22*area)
        gap=area-target
        val+=np.sum(30*wide**2+20*long**2+25*thin**2+2*aspect**2+.25*gap**2)
        da=50*thin-8.88*aspect+.5*gap
        np.add.at(g,mid,.5*np.stack([r[:,1]-l[:,1],l[:,0]-r[:,0]],1)*da[face,None])
        for direction,force in [(narrow,60*wide),(across,40*long),(major,8*aspect*length-50*thin*229/unit)]:
            z=support[ix,:,direction]
            direction_grad=axes[:,direction].T*force[:,None]
            np.add.at(g,ids[ix,z.argmax(1)],direction_grad)
            np.add.at(g,ids[ix,z.argmin(1)],-direction_grad)
        return val,np.einsum('nj,nij->ni',g,frame)[free]
    result=minimize(loss,np.zeros(free.sum()),jac=True,method='L-BFGS-B',
        bounds=list(zip(lo[free],hi[free])),options={'maxiter':110,'maxfun':220})
    out=unpack(result.x)*unit
    out[~free.any(axis=1)]=pts[~free.any(axis=1)]
    return out


def batched_fit(points, length=1200.0, width=600.0, tolerance=1e-7):
    """Continuous all-rotation fit; numerically exact, not exact arithmetic.

    Positive best_violation indicates failure; geometry remains unchanged.
    One 90-degree rotation represents the swapped length/width assignment.
    """
    from stock_fit_continuous import ANG_TOL, FitResult, convex_hull_points, _trig_roots
    from math import atan2, cos, sin, pi
    if length<=0 or width<=0:
        raise ValueError("Stock dimensions must be strictly positive")
    hull=convex_hull_points(points)
    edges=np.roll(hull,-1,axis=0)-hull
    breaks=[0.0,pi]
    for dx,dy in edges:
        phi=atan2(dy,dx)
        for offset in (0.0,pi/2):
            t=(phi+offset)%pi
            if 1e-12<t<pi-1e-12:
                breaks.append(t)
    breaks.sort()
    dedup=[breaks[0]]
    for t in breaks[1:]:
        if t-dedup[-1]>ANG_TOL:dedup.append(t)
    if pi-dedup[-1]>ANG_TOL:dedup.append(pi)
    intervals = [(a,b) for a,b in zip(dedup,dedup[1:]) if b-a >= ANG_TOL]

    def project(angles):
        # Batched matrix-vector products, not a transposed GEMM. Same
        # binary64 scalar trig and orientation as stock_fit_continuous.
        directions = np.array([(cos(t),sin(t)) for t in angles])
        perpendicular = np.column_stack((-directions[:,1],directions[:,0]))
        return ((hull @ directions[:,:,None])[:,:,0],
                (hull @ perpendicular[:,:,None])[:,:,0])

    angles = []
    horizontal, vertical = project([(a+b)/2 for a,b in intervals])
    for (start,stop),h,v in zip(intervals,horizontal,vertical):
        dx=hull[int(np.argmax(h))]-hull[int(np.argmin(h))]
        dy=hull[int(np.argmax(v))]-hull[int(np.argmin(v))]
        A,B=map(float,dx)
        C,D=float(dy[1]),float(-dy[0])
        candidates=[start,stop]
        for a,b in ((A,B),(C,D)):
            t=atan2(b,a)
            for k in range(-2,4):
                for extra in (0,pi):
                    x=t+extra+k*2*pi
                    if start-ANG_TOL<=x<=stop+ANG_TOL:
                        candidates.append(min(stop,max(start,x)))
        candidates.extend(_trig_roots(A-C,B-D,length-width,start,stop))
        angles.extend(candidates)
    h,v = project(angles)
    widths, heights = np.ptp(h,axis=1), np.ptp(v,axis=1)
    errors = np.maximum(widths-length, heights-width)
    idx = int(np.argmin(errors))
    violation = float(errors[idx])
    return FitResult(violation<=tolerance, violation, angles[idx]*180/pi,
                     float(widths[idx]), float(heights[idx]), len(angles))
