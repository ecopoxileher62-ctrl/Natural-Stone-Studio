"""Arc-length sites for perimeter stones, retaining the native curve binding."""
import numpy as np
from shapely.geometry import LineString, Point


def curved_runs(domain):
    xy = np.asarray(domain.exterior.coords[:-1])
    delta = np.roll(xy, -1, axis=0)-xy
    length = np.linalg.norm(delta, axis=1)
    if np.any(length == 0):
        return
    unit = delta/length[:, None]
    corners = np.flatnonzero((unit*np.roll(unit, 1, axis=0)).sum(axis=1) < .85)
    if not len(corners) and len(xy) >= 16:
        yield LineString(domain.exterior.coords)
        return
    for a, b in zip(corners, np.r_[corners[1:], corners[:1]+len(xy)]):
        if b-a >= 4 and np.ptp(unit[np.arange(a,b)%len(xy)], axis=0).max() > 1e-6:
            yield LineString(xy[np.arange(a,b+1)%len(xy)])


def convex_spans(domain):
    """Contiguous convex arc samples in a boundary with mixed curvature."""
    from shapely.geometry.polygon import orient
    xy = np.asarray(orient(domain).exterior.coords)
    delta = np.diff(xy, axis=0)
    angles = np.angle(delta[:,0]+1j*delta[:,1])
    turn = np.angle(np.exp(1j*(angles-np.roll(angles,1))))
    active = (turn > 1.e-6) & (turn < np.pi/6)
    for start in np.flatnonzero(active & ~np.roll(active,1)):
        stop = start
        while active[stop % len(active)]:
            stop += 1
        if stop-start >= 3:
            yield LineString(xy[np.arange(start-1,stop+1)%len(active)])


def convex_rim_capacity(domain, runs):
    """Budget for small closed convex rims and a staggered interior."""
    if (domain.interiors or len(runs) != 1 or not runs[0].is_ring
            or domain.area > 2*560 * domain.length or not domain.equals(domain.convex_hull)):
        return 0
    # A many-sided polygon can also be a ring without a sharp corner.
    # Do not allocate curved-wall sites across genuine straight stretches.
    xy = np.asarray(domain.exterior.coords)
    if np.linalg.norm(np.diff(xy, axis=0), axis=1).max() > 140:
        return 0
    core = domain.buffer(-850)
    if core.is_empty:
        return 0
    rim = int(np.ceil(domain.length/560))
    return rim + max(1, int(np.ceil(core.area/(850*560))))


def boundary_capacity(paths, count):
    """Reserve sites when the stock-based layout cannot cover a curved rim."""
    from shapely.geometry import Polygon
    # Eliminate the duplicated endpoint within the registered node join
    # tolerance for estimating capacity only, not in the native CAD source.
    outer = max((Polygon(path[:-1] if np.linalg.norm(np.subtract(path[0], path[-1])) < 1e-7
                         else path) for path in paths), key=lambda p: p.area)
    runs = list(curved_runs(outer))
    if not runs:
        return count
    if len(paths) == 1 and len(runs) == 1:
        count = max(count, convex_rim_capacity(outer, runs))
    if len(paths)==1 and len(runs)>=2 and 2*outer.area <= 3*560*outer.length:
        convex = list(convex_spans(outer))
        if convex and sum(run.length for run in convex) >= .15*outer.length:
            # Allow four corner windows per boundary site and enough interior
            # sites to avoid stretching them right through a narrow return.
            # Only the actual convex runs need the full rim density.
            rim = sum(int(np.ceil(run.length/560)) for run in convex)
            free_area = max(0.,outer.area - rim*560**2)
            # Opposing runs already anchor both sides of the corridor.
            # A solitary run needs a supporting row on the free side.
            pitch = 2*560 if len(convex)>1 else 1.2*560
            return max(count, rim + int(np.ceil(free_area/pitch**2)))
    if len(paths)==2 and len(runs)==1 and runs[0].is_ring:
        hole = min((Polygon(path) for path in paths), key=lambda p: p.area)
        if hole.area >= .3*outer.area:
            # One site per four frozen corner windows plus the deep interior.
            deep = outer.buffer(-850).difference(hole).area
            # The inner row serves the depth beyond the 850 mm rim. Its
            # catchment spans the depth and two adjacent rim pitches.
            # Leave partial pockets with the wide outer owners.
            return max(count, int(np.ceil(outer.length/560) + np.floor(deep/(850*1120))))
    return count


def scaffold(domain, n, seed):
    from regions import power_cells, extract
    from shapely import contains_xy, points, distance
    runs = list(curved_runs(domain))
    holes = domain.interiors
    if not holes and len(runs)==1 and runs[0].is_ring:
        if n != convex_rim_capacity(domain, runs):
            return None
    # A concave arc contributes no convex turn clusters. On returning
    # outlines, keep sites available for the convex runs and the interior.
    corridor = not holes and 2*domain.area <= 3*560*domain.exterior.length
    if corridor and len(runs) >= 2:
        convex = list(convex_spans(domain))
        if convex and sum(run.length for run in convex) >= .15*domain.exterior.length:
            runs = convex
    tip = taper_sites(domain,unit=np.sqrt(domain.area/n)) if not holes else None
    if tip:
        runs = []
    if (not tip and corridor and runs and not list(convex_spans(domain))
            and any(len(run.coords)>=7 for run in runs) and not runs[0].is_ring):
        return None
    if not runs and not holes and not tip:
        return None
    if len(holes) > 1:
        return None
    unit = np.sqrt(domain.area/n)
    rng = np.random.default_rng(seed)
    sites = list(tip[0]) if tip else []
    annulus = (len(holes)==1 and len(runs)==1 and runs[0].is_ring
               and holes[0].length > .5*domain.exterior.length)
    if holes and not annulus:
        from shapely.geometry import Polygon
        hole = Polygon(holes[0])
        if len(holes[0].coords) < 9 or hole.distance(domain.exterior) >= .65*unit:
            return None
        if not hole.is_valid or hole.area < .95*hole.convex_hull.area:
            return None
        center = np.array(hole.centroid.coords[0])
        radius = np.sqrt(hole.area/np.pi)
        # Pair sites either side of each restricted passage. The bisector
        # enters the opening normally instead of skimming the concave wall.
        for sign in ((-1,-1),(-1,1),(1,-1),(1,1)):
            site = center + (radius+.29*unit)*np.asarray(sign)/np.sqrt(2)
            if not domain.contains(Point(site)):
                return None
            sites.append(site)
    for run in runs:
        # Four 140 mm corner clusters leave room for interior shoulders.
        count = int(np.ceil(run.length/(4*140)))
        if count + len(sites) >= n and not annulus:
            return None
        # Short return fillets need a common owner across the arc end.
        inset = (corridor and len(runs)==1 and not run.is_ring and
                 len(list(curved_runs(domain))) > 1 and count >= 5)
        if annulus:
            # Center a cross-strip plate at the narrowest section. Anchor
            # the stagger to geometry instead of the entity start point.
            from shapely.ops import nearest_points
            phase_origin = run.project(nearest_points(run,holes[0])[0])
        for i in range(int(inset), count-int(inset)):
            t = run.length*(i+.5)/count
            if annulus:
                # Spread a wide plate between two narrower neighbours where
                # the two rims constrain the same owner.
                t = (phase_origin+run.length*i/count) % run.length
                width = run.interpolate(t).distance(holes[0])
                fade = np.clip((1.6*unit-width)/(.6*unit),0.,1.)
                t = (t + .17*fade*(run.length/count)*np.sin(2*np.pi*i*round(count/3)/count)) % run.length
            p = np.array(run.interpolate(t).coords[0])
            v = np.array(run.interpolate(t+1).coords[0])-run.interpolate(t-1).coords[0]
            inward = np.array([-v[1],v[0]]) / np.linalg.norm(v)
            if not domain.contains(Point(p+inward)):
                inward *= -1
            offset = unit*rng.uniform(.35,.43)
            if annulus:
                offset = min(.55*unit, .42*Point(p).distance(holes[0]))
            if not domain.contains(Point(p + inward*offset)):
                continue
            sites.append(p + inward*offset)
    if annulus and len(sites) < n:
        # Place a second staggered row only in deep parts of the strip.
        # Spreading infill over the entire annulus creates thin outer plates.
        rim = domain.exterior
        probes = [rim.interpolate(t/256, normalized=True) for t in range(256)]
        inner = np.asarray([holes[0].interpolate(holes[0].project(q)).coords[0] for q in probes])
        outer = np.asarray([q.coords[0] for q in probes])
        depth = np.linalg.norm(outer-inner,axis=1)
        pool = inner + (outer-inner)*.16
        # Prefer gaps between outer sites. Let the inner row reach the
        # second and penultimate site of the wide passage.
        phase = ((np.arange(len(depth))/len(depth)-phase_origin/run.length)*count+.5) % 1.
        score = np.minimum(depth-700.,unit*1.2) - .22*unit*np.minimum(phase,1-phase)
        while len(sites) < n:
            j = int(score.argmax())
            if score[j] <= 0:
                return None
            sites.append(pool[j])
            score = np.minimum(score,np.linalg.norm(pool-pool[j],axis=1))
    if not sites or len(sites) > n or not contains_xy(domain, *np.asarray(sites).T).all():
        return None
    fixed = len(sites)
    pool = rng.uniform(domain.bounds[:2],domain.bounds[2:],(max(n*64,512),2))
    pool = pool[contains_xy(domain,*pool.T)]
    if len(pool) < n-fixed:
        return None
    if tip:
        support = tip[1]
        def safe(values):
            return np.all(np.linalg.norm(values[:,None]-support,axis=2) >=
                          np.linalg.norm(sites[0]-support,axis=1)-1.e-6,axis=1)
        pool = pool[safe(pool)]
        if len(pool) < n-fixed:
            return None
    margin = distance(points(pool),domain.boundary)
    score = 2*margin
    for i in range(n):
        if i == len(sites):
            if score.max() <= 0:
                return None
            sites.append(pool[score.argmax()])
        score = np.minimum(score,np.linalg.norm(pool-sites[i],axis=1))
    for step in range(4):
        cells = power_cells(np.array(sites),np.zeros(n),domain)
        if step==3 and any(c.geom_type!='Polygon' or c.is_empty or c.interiors for c in cells):
            return None
        if any(c.is_empty for c in cells):
            return None
        moved = np.asarray([c.centroid.coords[0] for c in cells[fixed:]])
        if tip and len(moved):
            valid = safe(moved)
            moved[~valid] = np.asarray(sites[fixed:])[~valid]
        sites[fixed:] = list(moved)
    try:
        return (*extract(cells,domain,n),unit,'taper' if tip else 'arc-sites')
    except ValueError:
        return None


def ranked_bounds(lengths, areas, edges, cumulative):
    """Choose whole-board cut points closest to the requested area fractions."""
    order = np.argsort(lengths, kind='stable')
    share = np.cumsum(areas[order])/areas.sum()
    s, m = (int(np.abs(share-q).argmin())+1 for q in cumulative)
    lo, hi = edges
    margin = (hi-lo)*.18
    lower = np.zeros_like(lengths)
    upper = np.full_like(lengths, np.inf)
    upper[order[:s]] = lo-margin
    lower[order[s:m]] = lo+margin
    upper[order[s:m]] = hi-margin
    lower[order[m:]] = hi+margin
    return lower, upper

def taper_sites(domain, unit):
    """Protect an acute tangent return with a single broad end board."""
    xy = np.asarray(domain.exterior.coords[:-1])
    for i, vertex in enumerate(xy):
        arms = xy[[i-1,(i+1)%len(xy)]] - vertex
        lengths = np.linalg.norm(arms,axis=1)
        if lengths.min() <= 0 or lengths.max() < 2*unit:
            continue
        a,b = arms[np.argsort(-lengths)]/np.sort(lengths)[::-1,None]
        if np.dot(a,b) < np.cos(np.deg2rad(10)):
            continue
        side = b-np.dot(a,b)*a
        if np.linalg.norm(side)<1.e-6:
            continue
        side /= np.linalg.norm(side)
        # A tight tangent return can put the square scaffold outside the
        # domain. Reflect the end site across two oblique shared seams.
        extent = 1.78*unit
        def at(u,v):
            return vertex+extent*(a*u+side*v)
        anchors = [at(.73,.60),at(1.27,.60),at(.73,1.40)]
        if all(domain.contains(Point(q)) for q in anchors):
            return anchors,np.array([vertex,at(1,0),at(1,1),at(0,1)])
        if not domain.contains(Point(at(.98,.45))):
            continue
        corner = at(1.30,.65)
        top, bottom = at(1.08,0), at(.70,.86)
        center = at(1.04,.43)
        def mirror(end):
            direction = end-corner
            foot = corner + direction*((center-corner)@direction)/(direction@direction)
            return 2*foot-center
        anchors = [center,mirror(top),mirror(bottom)]
        if all(domain.contains(Point(q)) for q in anchors):
            return anchors,np.array([vertex,top,corner,bottom])
    return None


def balance_return_corners(pts, adj, paths, unit, clearance):
    """Place a two-seam junction near a right angle across a taper."""
    from shapely.geometry import Polygon
    from collections import defaultdict
    inner = defaultdict(list)
    for edge, pair in adj.items():
        if len(pair)==2:
            for k in pair:
                inner[k].append(edge)
    nodes = {i for edges in inner.values() for edge in edges for i in edge}
    for owner,edges in inner.items():
        if len(edges)!=2:
            continue
        common = set(edges[0]) & set(edges[1])
        if len(common)!=1:
            continue
        j = common.pop()
        a,b = (pts[u if v==j else v] for u,v in edges)
        mid = (a+b)/2
        axis = np.array([a[1]-b[1],b[0]-a[0]])/2
        if (pts[j]-mid)@axis < 0:
            axis = -axis
        if (pts[j]-mid)@axis >= .65*(axis@axis):
            continue
        ring = pts[paths[owner]]
        if len(ring)<4:
            continue
        v = np.roll(ring,1,axis=0)-ring
        w = np.roll(ring,-1,axis=0)-ring
        cos = (v*w).sum(1)/np.maximum(1.e-9,np.linalg.norm(v,axis=1)*np.linalg.norm(w,axis=1))
        if cos.max()<.5:
            continue
        old = pts[j].copy()
        affected = [path for path in paths if j in path]
        pts[j] = mid+.85*axis
        if (min(np.linalg.norm(pts[i]-pts[j]) for i in nodes if i!=j)<clearance*unit or
                not all(Polygon(pts[path]).is_valid for path in affected)):
            pts[j] = old
