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
    for a, b in zip(corners, np.r_[corners[1:], corners[:1]+len(xy)]):
        if b-a >= 4 and np.ptp(unit[np.arange(a,b)%len(xy)], axis=0).max() > 1e-6:
            yield LineString(xy[np.arange(a,b+1)%len(xy)])


def scaffold(domain, n, seed):
    from regions import power_cells, extract
    from shapely import contains_xy, points, distance
    runs = list(curved_runs(domain))
    holes = domain.interiors
    if not runs and not holes:
        return None
    if len(holes) > 1:
        return None
    unit = np.sqrt(domain.area/n)
    rng = np.random.default_rng(seed)
    sites = []
    if holes:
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
        if count + len(sites) >= n:
            return None
        for i in range(count):
            t = run.length*(i+.5)/count
            p = np.array(run.interpolate(t).coords[0])
            v = np.array(run.interpolate(t+1).coords[0])-run.interpolate(t-1).coords[0]
            inward = np.array([-v[1],v[0]]) / np.linalg.norm(v)
            if not domain.contains(Point(p+inward)):
                inward *= -1
            sites.append(p + inward*unit*rng.uniform(.35,.43))
    if len(sites) >= n or not contains_xy(domain, *np.asarray(sites).T).all():
        return None
    fixed = len(sites)
    pool = rng.uniform(domain.bounds[:2],domain.bounds[2:],(max(n*64,512),2))
    pool = pool[contains_xy(domain,*pool.T)]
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
        if any(c.geom_type!='Polygon' or c.is_empty or c.interiors for c in cells):
            return None
        sites[fixed:] = [np.array(c.centroid.coords[0]) for c in cells[fixed:]]
    try:
        return (*extract(cells,domain,n),unit,'arc-sites')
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
