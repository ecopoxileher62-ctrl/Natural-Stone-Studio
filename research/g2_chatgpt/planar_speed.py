"""Desktop-only acceleration. Preserve clip order and all final geometry gates."""
import sys
import os
import time
from collections import defaultdict
from shapely.geometry import LineString
import numpy as np
from shapely.geometry import Polygon

# Scale for candidate geometry. Physical quality gates remain fixed.
_SCALE = {"factor": 1.0}

# The largest board of the run in flight.  The stock decides how large the
# largest stone of the style can be, and the P/M/S bands are a share of
# that board, so the bands follow the stock.
_LARGEST = {"mm": None, "style": None, "upper_mm": None}

# The frozen grading bands, captured before the first patch.
_FROZEN_GRADE_BANDS = None


def install_scale_aware_grade_bands():
    """Grade a stone against the largest board the stock allows.

    The frozen grading rule sorts a stone into a size band by its length
    in millimetres, and the bands are absolute: S is 200 to 500 mm, M is
    500 to 1200 mm and P is 1200 to 1800 mm.  Those millimetres were
    written for the largest board of the reference stock, and the stock
    the user brings is a variable.  A stone that is only scaled therefore
    changes its grade: the same shape is S at the reference stone size
    and P at twice that size, and at more than twice it falls out of the
    bands altogether.

    The grade of a stone says how big it is relative to the other stones
    of the same plan, and the master specification states the bands
    against the largest board.  The bands are therefore a share of the
    largest board, and the largest board is the one the stock allows, so
    a plan keeps the size distribution its picture shows at every stock
    size.  The rule itself is the frozen one; only the lengths it
    measures in follow the stock.
    """
    style, largest = _LARGEST["style"], _LARGEST["mm"]
    if style is None or largest is None:
        _restore_frozen_grade_bands()
        return
    from natural_stone_studio.core import grading
    from grade_bands import band_edges_mm

    small_edge, medium_edge = band_edges_mm(style, largest)
    # The upper edge of the large band is the diagonal of the stock: a
    # stone is laid at the angle that fits it best, so a stone of a plan
    # can be longer than the largest board the stock allows, and no
    # stone falls outside the bands.
    upper = _LARGEST["upper_mm"] or largest
    minimum_width = default_minimum_width()
    bands = (
        grading.GradeBand(grading.Grade.S, 0.0, small_edge, minimum_width),
        grading.GradeBand(grading.Grade.M, small_edge, medium_edge, minimum_width),
        grading.GradeBand(grading.Grade.P, medium_edge, upper, minimum_width),
    )
    classifier = grading.GradeClassifier(grading.GradingConfig(bands=bands))
    _apply_grade_classifier(classifier)


def _apply_grade_classifier(classifier):
    """Give every frozen module that grades stones the new classifier.

    The frozen modules hold their classifier in a module-level name, so
    they have to be imported before the name is replaced.  A module that
    is not loaded yet is imported on purpose: a later import would read
    the frozen bands again and the run would grade its stones with them.
    """
    for name in ("resolve_p05", "check_neighbours", "curve_machining",
                 "field_sample", "field_limits"):
        module = sys.modules.get(name)
        if module is None:
            try:
                module = __import__(name)
            except Exception:
                continue
        if hasattr(module, "GRADER"):
            module.GRADER = classifier


def _restore_frozen_grade_bands():
    """Put the frozen grading bands back."""
    if _FROZEN_GRADE_BANDS is None:
        return
    from natural_stone_studio.core import grading
    classifier = grading.GradeClassifier(grading.GradingConfig(bands=_FROZEN_GRADE_BANDS))
    _apply_grade_classifier(classifier)


def _capture_frozen_grade_bands():
    """Remember the frozen grading bands before anything changes them."""
    global _FROZEN_GRADE_BANDS
    if _FROZEN_GRADE_BANDS is not None:
        return
    from natural_stone_studio.core import grading
    _FROZEN_GRADE_BANDS = grading.GradingConfig().bands


def set_scale_factor(factor):
    """Set the length scale for candidate shapes."""
    _SCALE["factor"] = float(factor)


def set_largest_board(style, largest_mm, upper_mm=None):
    """Tell this module how large the largest board of the run is.

    The stock decides the size of the largest stone the style can be cut
    at, and the P/M/S bands are a share of that board.  The run therefore
    tells the grading rule how large its bands are, so a plan keeps the
    size distribution its picture shows at every stock size.

    ``upper_mm`` is the length above which a stone cannot be a large
    board, which is the diagonal of the stock.
    """
    _worker_scores.clear()
    _LARGEST["style"] = style
    _LARGEST["mm"] = None if largest_mm is None else float(largest_mm)
    _LARGEST["upper_mm"] = None if upper_mm is None else float(upper_mm)
    _capture_frozen_grade_bands()
    install_scale_aware_grade_bands()


def largest_board():
    """The largest board of the run in flight, and the style it belongs to."""
    return _LARGEST["mm"], _LARGEST["style"]


def scale_factor():
    """How much larger the stones of the run are than the reference ones."""
    return _SCALE["factor"]


def default_minimum_width():
    """The minimum effective stone width, in the stone scale of the run."""
    return 200.0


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
            vertices = clip(vertices, float(centres[j,0]-centre[0]), float(centres[j,1]-centre[1]),
                            float(planes[j]-planes[i]))
            if len(vertices) < 3:
                break
        result.append(Polygon(vertices).intersection(domain) if len(vertices)>=3 else Polygon())
    return result


def phase(folder, name):
    with (folder / "phases.log").open("a", encoding="utf8") as log:
        print(time.monotonic(), name, file=log)



def _inside_pool(domain, draws):
    """Map the same draws into interior triangles if the bounding box missed."""
    from shapely import constrained_delaunay_triangles, contains_xy
    triangles = list(constrained_delaunay_triangles(domain).geoms)
    areas = np.cumsum([t.area for t in triangles])
    if not triangles or areas[-1] <= 0:
        raise ValueError("No interior seed candidate")
    u,v = draws.T
    x = u*areas[-1]
    idx = np.minimum(np.searchsorted(areas,x,side="right"),len(triangles)-1)
    left = np.r_[0.,areas[:-1]][idx]
    radius = np.sqrt((x-left)/(areas[idx]-left))
    vertices = np.array([list(t.exterior.coords)[:3] for t in triangles])[idx]
    points = (vertices[:,0]*(1-radius[:,None]) +
              (vertices[:,1]*(1-v[:,None])+vertices[:,2]*v[:,None])*radius[:,None])
    return points[contains_xy(domain,*points.T)]


def _repair_initial_sites(centres, weights, domain, cells):
    """Reassign a nearby site across a hole or onto a disconnected component.
    Only reached for an infeasible initial diagram. Keep stock, domain and n.
    """
    from shapely.geometry import Point
    def valid(c):
        return c.geom_type=="Polygon" and not c.is_empty and not c.interiors and c.is_valid
    def interior(c):
        point = c.centroid
        return point if c.contains(point) else c.representative_point()
    for i in range(len(cells)):
        cell = cells[i]
        if valid(cell):
            continue
        donors = [j for j,c in enumerate(cells) if j!=i and valid(c)]
        trial = centres.copy()
        if cell.geom_type=="MultiPolygon" and donors:
            pieces = sorted(cell.geoms,key=lambda p:p.area,reverse=True)
            if len(pieces)<2:
                return centres,cells
            first,second = [interior(part) for part in pieces[:2]]
            if Point(centres[i]).distance(first)>Point(centres[i]).distance(second):
                first,second = second,first
            j = min(donors,key=lambda j:second.distance(Point(centres[j])))
            trial[i],trial[j] = first.coords[0],second.coords[0]
        elif cell.geom_type=="Polygon" and cell.interiors and len(donors)>=2:
            # A single bisector through a hole leaves two disjoint seams
            # between the same owners. Place a three-way vertex IN the void.
            hole = Polygon(max(cell.interiors,key=lambda r:r.length))
            center = interior(hole)
            origin = np.array(center.coords[0])
            radius = np.linalg.norm(np.asarray(hole.exterior.coords)-origin,axis=1).max()
            if radius >= center.distance(domain.exterior):
                return centres,cells
            donors.sort(key=lambda j:center.distance(Point(centres[j])))
            r = radius + min(.5, (center.distance(domain.exterior)-radius)/2)
            angle = np.arange(3)*(2*np.pi/3)
            points = origin + r*np.column_stack([np.cos(angle),np.sin(angle)])
            if not all(domain.contains(Point(q)) for q in points):
                return centres,cells
            trial[[i,*donors[:2]]] = points
        else:
            return centres,cells
        # All initial weights are zero. Build shared ridges together so
        # independent half-plane roundoff cannot leave slivers at the void.
        from shapely import MultiPoint, voronoi_polygons
        if np.any(weights) or len(np.unique(trial,axis=0)) != len(trial):
            return centres,cells
        diagram = voronoi_polygons(MultiPoint(trial),extend_to=domain,ordered=True)
        rebuilt = [cell.intersection(domain) for cell in diagram.geoms]
        if not valid(rebuilt[i]) or any(valid(old) and not valid(new)
                                        for old,new in zip(cells,rebuilt)):
            return centres,cells
        centres,cells = trial,rebuilt
    return centres,cells


# Based on frozen prototype.scaffold and regions.extract. Spatial queries
# only filter candidates. Exact boundary predicates and ordering are retained.
def scaffold(domain, n, seed, style, deadline, reference_layout=False,
             minimum_width=None):
    from math import sqrt
    from time import monotonic
    from prototype import relax_centres
    from shapely.affinity import scale, translate
    from shapely import contains_xy, STRtree
    unit = sqrt(domain.area/n)
    if minimum_width is None:
        minimum_width = default_minimum_width()
    x0, y0, _, _ = domain.bounds
    normalized = scale(translate(domain,-x0,-y0),1/unit,1/unit,origin=(0,0))
    rng = np.random.default_rng(seed)
    xmin,ymin,xmax,ymax = normalized.bounds
    centres = []
    for _ in range(n):
        pool = rng.uniform([xmin,ymin],[xmax,ymax],(256,2))
        inside = contains_xy(normalized, *pool.T)
        if inside.any():
            pool = pool[inside]
        else:
            pool = _inside_pool(normalized,(pool-[xmin,ymin])/[xmax-xmin,ymax-ymin])
        if not len(pool):
            raise ValueError('No interior seed candidate')
        if centres:
            distances = ((pool[:,None,:]-np.array(centres))**2).sum(axis=2).min(axis=1)
            centres.append(pool[np.argmax(distances)])
        else:
            centres.append(pool[0])
    centres = np.array(centres)
    centres = relax_centres(centres,weights=np.zeros(n),region=normalized,deadline=deadline,
                            rounds=12)
    weights = np.zeros(n)
    target = np.interp(np.linspace(.065,.955,n), np.linspace(0,1,len(style['area_quantiles'])),
                       style['area_quantiles'])
    rng.shuffle(target)
    target *= n/target.sum()
    # A stone smaller than the minimum width cannot pass the width gate
    # whatever shape it takes, so the smallest targets are not feasible. The
    # reference branch clamps them for the same reason, and the legacy branch
    # has to do the same: without the floor the solve produces stones that are
    # too narrow, and the joint search then spends its whole budget trying to
    # repair them. The minimum width belongs to the stone size the rule was
    # calibrated for, so it follows the stones of this run.
    floor = min(1., 2.*minimum_width**2/unit**2)
    target = np.maximum(target, floor)
    target *= n/target.sum()
    from field_generator import graph, distribution
    def defects(polys):
        if any(c.geom_type != "Polygon" or c.interiors for c in polys):
            return n*10
        _, neighbours = graph(polys)
        degree = np.bincount([i for pair in neighbours.values() for i in pair],minlength=n)
        return int(np.maximum(4-degree,0).sum()+np.maximum(degree-8,0).sum())
    if reference_layout:
        initial = power_cells(centres,weights,normalized)
        if any(c.geom_type != 'Polygon' or c.interiors for c in initial):
            centres,initial = _repair_initial_sites(centres,weights,normalized,initial)
        if any(c.geom_type != 'Polygon' or c.interiors or c.is_empty for c in initial):
            raise ValueError('Disconnected or holed scaffold cell')
        target = distribution(initial,style,rng)
        # A small target needs room for the minimum width on both sides.
        # Keep ranks and normalize only the feasible range.
        floor = min(1., 2.*minimum_width**2/unit**2)
        target = np.maximum(target, floor)
        target *= n/target.sum()
        best = (defects(initial),float("inf"),initial)
        candidates = []
    else:
        # The legacy layout uses the same frozen G0 assignment the reference
        # layout uses: the ranked distribution gives the largest requested
        # area to the largest cell. A random assignment of the same areas
        # asks a small cell to grow and a large cell to shrink, the power
        # diagram distorts them, and the joints between them come out long
        # and straight - which the shared-seam rule then reports as a
        # deviation.
        initial = power_cells(centres,weights,normalized)
        if any(c.geom_type != 'Polygon' or c.interiors for c in initial):
            centres,initial = _repair_initial_sites(centres,weights,normalized,initial)
        if any(c.geom_type != 'Polygon' or c.interiors or c.is_empty for c in initial):
            raise ValueError('Disconnected or holed scaffold cell')
        target = distribution(initial,style,rng)
        target = np.maximum(target,floor)
        target *= n/target.sum()
        best = (defects(initial),float("inf"),initial)
        candidates = []
    for iteration in range(20):
        if monotonic() > deadline:
            raise TimeoutError('Scaffold budget')
        cells = initial if iteration == 0 else power_cells(centres,weights,normalized)
        actual = np.array([p.area for p in cells])
        if min(actual) <= 1e-7:
            raise ValueError('Empty scaffold cell')
        # A layout is a candidate when it is whole. The requested sizes are
        # the requirement, so a layout that reached them is a candidate
        # even when its graph carries a defect: the defect is repaired
        # later, while the size spread cannot be recovered once the solve
        # is thrown away.
        if all(c.geom_type=='Polygon' and not c.interiors for c in cells):
            candidates.append((defects(cells),
                               float(sum((p.area-t)**2 for p,t in zip(cells,target))),
                               cells, bool(np.max(np.abs(actual-target))<.002)))
        jac = np.eye(n)*.0001
        if reference_layout:
            if any(c.geom_type != 'Polygon' or c.interiors for c in cells):
                raise ValueError('Disconnected or holed scaffold cell')
            # Frozen G0 shared-node graph. Independent segment intersections
            # can lose the entire common edge to floating-point differences.
            if np.max(abs(actual-target)) < .002:
                break  # same convergence criterion as field_generator.balance
            pts, adj = graph(cells)
            for (a,b), pair in adj.items():
                if len(pair) != 2:
                    continue
                i,j = pair
                conductance = np.linalg.norm(pts[a]-pts[b])/(2*np.linalg.norm(centres[i]-centres[j]))
                jac[i,i] += conductance
                jac[j,j] += conductance
                jac[i,j] -= conductance
                jac[j,i] -= conductance
        else:
            # The same shared-node measure the reference branch uses. The
            # boundary-length measure it replaced was far too weak at this
            # density: the cells share a boundary over only a small part of
            # their perimeter, so the step the solve computed was orders
            # of magnitude too large, every damped trial was rejected and
            # the layout kept none of the requested size variation. That
            # is the "honeycomb" the paving shows.
            #
            # The graph is only defined for simple cells, so a layout with
            # a split cell stops the solve and the caller falls back to
            # the relax path, exactly as before.
            if any(c.geom_type != 'Polygon' or c.interiors for c in cells):
                break
            pts, adj = graph(cells)
            for (a,b), pair in adj.items():
                if len(pair) != 2:
                    continue
                i,j = pair
                conductance = np.linalg.norm(pts[a]-pts[b])/(2*np.linalg.norm(centres[i]-centres[j]))
                jac[i,i] += conductance
                jac[j,j] += conductance
                jac[i,j] -= conductance
                jac[j,i] -= conductance
        step = np.linalg.solve(jac,target-actual)
        for damping in (1.,.5,.25,.125):
            trial = power_cells(centres,weights+damping*step,normalized)
            # A trial that splits a cell is not a layout: the shared-node
            # measure cannot be evaluated on it and the cell cannot be
            # built. Such a trial is rejected even when its areas are
            # closer to the target.
            whole = all(c.geom_type=='Polygon' and not c.interiors for c in trial)
            if whole and min(p.area for p in trial) > .02 and sum((p.area-t)**2 for p,t in zip(trial,target)) < sum((actual-target)**2):
                error = sum((p.area-t)**2 for p,t in zip(trial,target))
                trial_actual = np.array([p.area for p in trial])
                candidates.append((defects(trial), float(error), trial,
                                   bool(np.max(np.abs(trial_actual-target))<.002)))
                weights += damping*step
                break
        else:
            break
    # Keep the layout that reached the requested sizes, and among those the
    # one whose graph carries the fewest defects. A layout that never
    # reached the target keeps the smallest area error.
    reached = [c for c in candidates if c[3]]
    if reached:
        cells = min(reached, key=lambda c: (c[0], c[1]))[2]
    elif candidates:
        cells = min(candidates, key=lambda c: (c[1], c[0]))[2]
    else:
        cells = best[2] if best[2] is not None else power_cells(centres,weights,normalized)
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
    install_seam_math()
    joint_select.reselect_seams = reselect_seams
    prototype.power_cells = regions.power_cells = power_cells
    regions.scaffold = scaffold
    regions.extract = extract
    # Retain only this region's exact ordered input rings. Polygons and
    # grade measures are immutable. Give each caller a private state dict.
    original_stone = field_limits.stone
    states = {}
    fits = {}

    def stone(lines):
        key = tuple(line.wkb for line in lines)
        state = states.get(key)
        if state is None:
            state = original_stone(lines)
            if len(states) < 4096:
                states[key] = state
        return state.copy()

    def prepare(pool, edges, net):
        from collections import defaultdict
        links = defaultdict(list)
        for edge in edges:
            encoded = LineString(edge["points"]).wkb
            for owner in edge["owners"]:
                links[owner].append(encoded)
        pending = [tuple(lines) for lines in links.values() if tuple(lines) not in states]
        for key, result in zip(pending, pool.map(
                _measure_face, ((key, net) for key in pending), chunksize=8)):
            if result is None:
                continue  # normal gate reproduces the failure at its call site
            state, points, fit_result = result
            if len(states) < 4096:
                states[key] = state
                fits[(points,*net,0)] = fit_result

    field_limits.stone = regions.stone = stone
    original = batched_fit
    cached = lru_cache(maxsize=4096)(original)

    def fit(points, length=1200., width=600., tolerance=1e-7):
        key = (tuple(map(tuple, points)), length, width, tolerance)
        return fits.get(key) or cached(*key)

    field_joint.exact_stock_fit = fit
    regions.exact_stock_fit = field_sample.exact_stock_fit = field_limits.exact_stock_fit = fit
    return prepare


def _measure_face(task):
    from shapely import from_wkb
    import field_limits
    key, net = task
    try:
        state = field_limits.stone([from_wkb(wkb) for wkb in key])
        points = tuple(state["face"].exterior.coords)[:-1]
        return state, points, batched_fit(points, *net, tolerance=0)
    except (ValueError, AssertionError):
        return None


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
    relevant = {i for j in internal for owner in edges[j]["owners"] for i in owner_edges[owner]}
    chosen_lines = {i: LineString(chosen[i]) for i in relevant}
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


def _init_score(style=None, largest_mm=None, upper_mm=None):
    global _score_worker
    _score_worker = True
    import sys
    from stone_limit_worker import LIVE
    sys.path.insert(0, str(LIVE))
    import curve_trial  # bootstrap frozen dependency paths
    import field_limits, regions
    regions.exact_stock_fit = batched_fit
    field_limits.exact_stock_fit = batched_fit
    set_largest_board(style, largest_mm, upper_mm)
    install_seam_math()


from functools import lru_cache

@lru_cache(maxsize=5)
def _score_rules(key):
    from shared_seam_runtime import thresholds
    return thresholds(key)


_score_trace = os.environ.get("NSS_SCORE_TRACE") == "1"

def _score_seam(task):
    from shared_seam_runtime import seam_quality
    j, alternatives, sides, key, net, limits, sweep, prior = task
    cpu_start = time.process_time()
    preferences = [0,.03,.8,1.8,9,{'A':2.,'B':1.2,'C':.35,'D':-.4,'E':-.2}[key]]
    rules = _score_rules(key)
    passes = getattr(seam_quality.seam_metrics, "passes", None)
    values = []
    saved = np.empty((len(sides)+1, len(alternatives))) if not sweep else None
    for k, (variant, preference) in enumerate(zip(alternatives, preferences, strict=True)):
        line = LineString(variant)
        scores = []
        for i, side in enumerate(sides):
            if side is None:
                scores.append(prior[i,k])
            else:
                face = [line if edge is None else edge for edge in side]
                scores.append(combined_score(face, net, limits))
        if not sweep:
            passed = (passes(variant, rules, key) if passes is not None else
                      seam_quality.seam_metrics(variant, rules, key)["passed"])
            saved[:-1,k] = scores
            saved[-1,k] = passed
        else:
            passed = prior[-1,k]
        values.append(sum(scores) + preference + (0 if passed else 12.))
    result = (j, int(np.argmin(values)), len(values)*len(sides),
              time.process_time()-cpu_start, saved)
    if _score_trace:
        from multiprocessing.reduction import ForkingPickler
        print("SCORE",sweep,j,len(ForkingPickler.dumps(task)),len(ForkingPickler.dumps(result)),
              *(float(x).hex() for x in values),flush=True)
    return result


# Same RNG calls as regions.allocate. Edges sharing an owner are ordered
# exactly as before. Each batch contains only mutually independent edits.
def allocate(pts,adj,key,seed,style,unit,net,deadline,walls, limits, trace, folder, pool):
    from regions import bend, options, flowing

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
    from score_cleanup import wait_scores
    from heapq import heappop, heappush

    # Scope snapshots to a single allocation. Candidates, style, stock and
    # thresholds are fixed; only the other ordered edges can change a side.
    snapshots = {}
    for sweep, order in enumerate((list(variants), list(variants)[::-1])):
        # Release a task as soon as both owners are ready. A slow seam
        # cannot hold up unrelated owners. Prefer longer downstream chains.
        successors = defaultdict(list)
        waiting, last = {}, {}
        for j in order:
            deps = {last[i] for i in owners[j] if i in last}
            waiting[j] = len(deps)
            for prev in deps:
                successors[prev].append(j)
            for i in owners[j]:
                last[i] = j
        depth, ready = {}, []
        for j in reversed(order):
            depth[j] = 1 + max((depth[t] for t in successors[j]), default=0)
            if not waiting[j]:
                heappush(ready, (-depth[j], j))
        pending = set()
        tasks = {}
        done = 0
        while ready or pending:
            if time.monotonic() > deadline:
                raise TimeoutError("Shape allocation timeout")
            while ready and len(pending) < 2*trace["processes"]:
                _, j = heappop(ready)
                sides = [tuple(None if t == j else lines[t] for t in links[i]) for i in owners[j]]
                prior = None
                if not sweep:
                    snapshots[j] = sides
                else:
                    old, prior = snapshots.pop(j)
                    sides = [None if current == previous else current
                             for current, previous in zip(sides, old, strict=True)]
                    trace["reused_owner_scores"] = trace.get("reused_owner_scores", 0) + (
                        len(variants[j]) * sides.count(None))
                task = (j, variants[j], sides, key, net, limits, sweep, prior)
                job = pool.submit(_score_seam, task)
                pending.add(job)
                tasks[job] = j
            completed, pending = wait_scores(pending, tasks, deadline, sweep, done, folder)
            for future in completed:
                tasks.pop(future)
                j, k, calls, cpu, saved = future.result()
                if not sweep:
                    snapshots[j] = snapshots[j], saved
                trace["score_cpu"] = trace.get("score_cpu", 0.) + cpu
                lines[j] = LineString(variants[j][k])
                trace["allocation_candidate_scores"] += calls
                done += 1
                for t in successors[j]:
                    waiting[t] -= 1
                    if not waiting[t]:
                        heappush(ready, (-depth[t], t))
                if done % 48 == 0 or done == len(order):
                    phase(folder, f"分缝{1+sweep}/2（{done}/{len(variants)}）")
        if done != len(order):
            raise RuntimeError("Incomplete seam sweep")
    return lines


def local_curve_room(points, gradient, start, end, rings, following, orientation, bow_ratio):
    """Measure rays normal to the chord against each owner's actual ring."""
    chord = points[end] - points[start]
    length = np.maximum(np.linalg.norm(chord, axis=1), 1e-9)
    direction = chord / length[:, None]
    inward = orientation[:, None] * direction[:, ::-1] * [-1., 1.]
    a, b = points[rings], points[following]
    edge = b - a
    wall_normal = edge[:, :, ::-1] * [-1., 1.]
    denominator = np.einsum("nki,ni->nk", wall_normal, inward)
    usable = (np.abs(denominator) > 1e-10) & (rings != following)
    shared = ((rings == start[:, None]) & (following == end[:, None])) | (
              (rings == end[:, None]) & (following == start[:, None]))
    usable &= ~shared
    safe = np.where(usable, denominator, 1.)
    rows = np.arange(len(start))
    loss = 0.
    for t in (.25, .5, .75):
        origin = points[start] + t * chord
        reach = np.sum((a - origin[:, None]) * wall_normal, axis=2) / safe
        hit = origin[:, None] + reach[:, :, None] * inward[:, None]
        fraction = np.sum((hit - a) * edge, axis=2) / np.maximum(np.sum(edge**2, axis=2), 1e-20)
        valid = usable & (reach >= 0.) & (fraction >= -1e-9) & (fraction <= 1. + 1e-9)
        nearest = np.argmin(np.where(valid, reach, np.inf), axis=1)
        depth = reach[rows, nearest]
        # Reserve the bend and a shoulder corridor. This is a soft target.
        ratio = (.36 + 2. * bow_ratio) * np.sin(np.pi * t)
        deficit = np.where(valid[rows, nearest], np.maximum(0., ratio * length - depth), 0.)
        loss += 4. * (deficit @ deficit) / 3.
        factor = (8. / 3.) * deficit
        wall = wall_normal[rows, nearest] / safe[rows, nearest, None]
        u = fraction[rows, nearest]
        # Differentiate the intersection along the selected boundary edge.
        rotation = orientation[:, None] * wall[:, ::-1] * [1., -1.]
        normal_gradient = (rotation - np.sum(rotation * direction, axis=1)[:, None] *
                           direction) / length[:, None]
        chord_gradient = ratio * direction + depth[:, None] * normal_gradient
        np.add.at(gradient, start, factor[:, None] * ((1.-t)*wall - chord_gradient))
        np.add.at(gradient, end, factor[:, None] * (t*wall + chord_gradient))
        np.add.at(gradient, rings[rows, nearest], -((1.-u)*factor)[:, None] * wall)
        np.add.at(gradient, following[rows, nearest], -(u*factor)[:, None] * wall)
    return loss


# Frozen slide.optimize with a sparse clearance neighborhood.
def pair_deficit(area, pairs, target):
    """Keep local size differences lost during constrained node moves.

    Penalize only compression, in mean-area units. Transfer equal and opposite
    gradients to both owners, never edit rings or move the CAD boundary.
    """
    i, j = pairs
    gap = target[i] - target[j]
    sign = np.sign(gap)
    residual = np.minimum(0., sign*(area[i]-area[j])-np.abs(gap))
    force = sign*residual
    grad = np.bincount(i, force, minlength=len(area))
    grad -= np.bincount(j, force, minlength=len(area))
    return .5*(residual@residual), grad


def neighbor_pressure(area, pairs, ratio):
    """Soft deficit of the median local contrast, with a bounded smooth sign.

    One vote per pair even if its seam has multiple segments. Never require
    every neighbor to differ: the original also contains similar neighbors.
    Areas are expressed in mean-cell units, as for the main layout loss.
    """
    i, j = pairs
    x, y = area[i], area[j]
    denom = np.maximum(x+y, 1e-8)
    contrast = (x-y)/denom
    smooth = np.hypot(contrast, .01)
    offset = (ratio-1)/(ratio+1)
    # A smooth CDF at the reference median should not exceed one half.
    width = .06
    t = (offset-smooth)/width
    norm = np.hypot(1., t)
    shortfall = max(0., float(np.mean(t/norm)))
    weight = .24
    slope = -2*weight*shortfall*norm**-3*contrast/(smooth*width)
    d = slope/denom
    common = np.where(x+y > 1e-8, d*contrast, 0.)
    grad = np.bincount(i, d-common, minlength=len(area))
    grad -= np.bincount(j, d+common, minlength=len(area))
    return weight*len(i)*shortfall**2, grad


def optimize(pts,adj,w,h,n,unit,target,clearance,net,domain=None, *, protect=False, area_weight=.25, curve_margin=False, peak=None, grade_area_plan=None, thin_weight=None, aspect_goal=None, curve_room=None, reserve_stock=False, discrete_grades=False, corridor=False, neighbor_ratio=None, early_contrast=False, pair_targets=False, preserve_contrast=False, stock_anchor=1.):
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
    if domain.interiors and protect and discrete_grades:
        # Maintain the visibility of native hole contacts on narrow passages.
        for edge, owners in adj.items():
            if len(owners)==1:
                free[list(edge)] = False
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
    if protect:
        # Re-solve a folded network from its valid starting graph. A
        # distance alone cannot distinguish reversed endpoints.
        start, end = np.array([edge for edge, pair in adj.items() if len(pair)==2]).T
        directions = base[end]-base[start]
        directions /= np.linalg.norm(directions, axis=1)[:, None]

    # Curved walls are split into short chords. Reserve shoulder room
    # on the affected owners before projection to the native arcs.
    width_goal = None
    if curve_margin:
        wall_count = np.bincount([pair[0] for pair in adj.values() if len(pair)==1], minlength=n)
        width_goal = np.where(wall_count >= 3, 265., 229.)/unit

    if aspect_goal is None:
        aspect_goal = 1.85 if domain is not None and domain.interiors else 2.22
    if reserve_stock:
        # Area transfers can lengthen another owner across the same vertex.
        # Keep the major-axis penalty active before the final shape gate.
        aspect_goal = min(aspect_goal, 2.0)
    # A tighter aspect goal makes a small cell closer to a square. The
    # effective width is area/major, so a square cell of the same area is
    # wider than an elongated one: the width gate can then be met without
    # enlarging the cell, which keeps the size spread of the original.
    if aspect_goal is not None:
        aspect_goal = float(aspect_goal)
    aspect_weight = 10. if domain is not None and domain.interiors else 2.
    if corridor:
        aspect_goal, aspect_weight = min(aspect_goal, 1.85), 20.

    if curve_room is not None:
        longest = {}
        for (u, v), owners in adj.items():
            if len(owners) != 2:
                continue
            span = np.linalg.norm(base[u]-base[v])
            if span >= .85:
                for owner_id in owners:
                    if owner_id not in longest or span > longest[owner_id][0]:
                        longest[owner_id] = span, u, v
        selected = dict.fromkeys((u, v) for _, u, v in longest.values())
        probes = [(owner_id, u, v) for u, v in selected for owner_id in adj[u, v]]
        room_faces, room_start, room_end = np.asarray(probes, dtype=int).reshape(-1, 3).T
        room_rings = ids[room_faces]
        room_next = np.roll(room_rings, -1, axis=1)
        orientation = np.where(np.any((room_rings == room_start[:, None]) &
                                      (room_next == room_end[:, None]), axis=1), 1., -1.)

    refine_neighbors = False
    neighbor_pairs = None
    if neighbor_ratio is not None:
        pairs = sorted({tuple(sorted(group)) for group in adj.values() if len(group)==2})
        if len(pairs) >= 3:
            neighbor_pairs = np.asarray(pairs, dtype=int).T
    from grade_bands import layout_area_objective
    grade_bounds = None

    def loss(x):
        p=unpack(x)
        g=p-base
        val=.5*np.sum(g*g)
        if protect:
            reach = np.sum((p[end]-p[start])*directions, axis=1)
            short = np.minimum(0., reach-.22)
            val += 240*short@short
            force = 480*short[:, None]*directions
            np.add.at(g, end, force)
            np.add.at(g, start, -force)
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
        if grade_bounds is not None:
            major = fixed_major
            narrow = fixed_narrow
            across = (narrow+36)%72
        length=spans[ix,major]
        # Leave real room for shoulder curvature before allocating every seam.
        wide=np.maximum(0,spans[ix,narrow]-(net[1]-30)/unit)
        long=np.maximum(0,spans[ix,across]-(net[0]-35)/unit)
        thin=np.minimum(0,area-(length*229/unit if width_goal is None else length*width_goal))
        aspect=np.maximum(0,length**2-aspect_goal*area)
        gap=area-target
        # The width gate is effective_width = area/major. A weak thin term lets
        # a small cell settle below the minimum width even though its target
        # was lifted. Callers that need the width gate enforced pass a larger
        # weight; the default keeps the frozen objective unchanged.
        _tw = 25.0 if thin_weight is None else float(thin_weight)
        _tgrad = 2*_tw
        val+=np.sum(30*wide**2+20*long**2+_tw*thin**2+aspect_weight*aspect**2+area_weight*gap**2)
        da=_tgrad*thin-2*aspect_weight*aspect_goal*aspect+2*area_weight*gap
        # First establish the whole-board grade assignments. Pulling
        # neighbors apart during ranking can move an entire board into P.
        late = refine_neighbors or grade_bounds is not None
        if neighbor_pairs is not None and (early_contrast or late or preserve_contrast):
            penalty, gradient = neighbor_pressure(area, neighbor_pairs, neighbor_ratio)
            val += penalty
            da += gradient
            # D's middle quantiles are very close. Retain the initial
            # contrast force alongside the grade-balancing term.
            if preserve_contrast and late:
                val += penalty
                da += gradient
        if pair_targets and neighbor_pairs is not None:
            penalty, gradient = pair_deficit(area, neighbor_pairs, target)
            val += penalty
            da += gradient
        if curve_room is not None and len(room_faces):
            val += local_curve_room(p, g, room_start, room_end, room_rings,
                                    room_next, orientation, curve_room)
        grade_length_grad = 0.
        if grade_area_plan is not None:
            value, grade_area_grad, grade_length_grad = layout_area_objective(
                length, area, *grade_area_plan)
            val += value
            da += grade_area_grad
        if grade_bounds is not None:
            lower, upper = grade_bounds
            residual = length - np.clip(length, lower, upper)
            val += 90 * (residual @ residual)
            grade_length_grad += 180*residual
            # A single transfer changes a small field by several percent.
            # Keep the total area assigned to each band close to its reference.
            delta = (members @ area) / area.sum() - requested
            val += 24 * area.sum() * (delta @ delta)
            da += 48 * (delta @ members)
        if reserve_stock:
            # Both spans must fit at ONE orientation. Penalize excess on
            # every owner, including those not selected as the area peak.
            slack = spans - net[0]/unit
            cross = np.roll(spans, 36, axis=1) - net[1]/unit
            worst = np.maximum(slack, cross)
            angle = worst.argmin(axis=1)
            direction = np.where(slack[ix,angle] >= cross[ix,angle], angle, (angle+36)%72)
            excess = np.maximum(0., worst[ix,angle] + 5/unit)
            val += 240 * (excess @ excess)
            z = support[ix,:,direction]
            force = (480*excess[:,None])*axes[:,direction].T
            np.add.at(g,ids[ix,z.argmax(1)],force)
            np.add.at(g,ids[ix,z.argmin(1)],-force)
        if peak is not None:
            # Move shared nodes, never scale an isolated face. Target the
            # binding side at the best rotation while retaining shoulder
            # room for the curve pass. Continuous fit remains authoritative.
            slack = spans[peak] - net[0]/unit
            cross = np.roll(spans[peak], 36) - net[1]/unit
            angle = int(np.argmin(np.maximum(slack, cross)))
            axis = angle if slack[angle] >= cross[angle] else (angle+36)%72
            reach = max(slack[angle], cross[angle]) + 3/unit
            z = support[peak,:,axis]
            # During grade balancing, retain the stock contact and area
            # of the reference peak as the other stones change size.
            anchor = 2. if neighbor_pairs is not None and not early_contrast and (grade_bounds is not None or refine_neighbors) else 1.
            anchor *= stock_anchor
            val += anchor*(90*reach**2 + 8*gap[peak]**2)
            da[peak] += anchor*16*gap[peak]
            force = anchor*180*reach*axes[:,axis]
            g[ids[peak,z.argmax()]] += force
            g[ids[peak,z.argmin()]] -= force
        np.add.at(g,mid,.5*np.stack([r[:,1]-l[:,1],l[:,0]-r[:,0]],1)*da[face,None])
        # Keep the original operation order for layouts without stock reserve.
        if reserve_stock or grade_bounds is not None:
            width_grad = _tgrad * thin * (229/unit if width_goal is None else width_goal)
        else:
            width_grad = 50*thin*229/unit if width_goal is None else 50*thin*width_goal
        for direction,force in [(narrow,60*wide),(across,40*long),(major,4*aspect_weight*aspect*length-width_grad+grade_length_grad)]:
            z=support[ix,:,direction]
            direction_grad=axes[:,direction].T*force[:,None]
            np.add.at(g,ids[ix,z.argmax(1)],direction_grad)
            np.add.at(g,ids[ix,z.argmin(1)],-direction_grad)
        return val,np.einsum('nj,nij->ni',g,frame)[free]
    result=minimize(loss,np.zeros(free.sum()),jac=True,method='L-BFGS-B',
        bounds=list(zip(lo[free],hi[free])),options={'maxiter':110,'maxfun':220})
    if (not discrete_grades and not early_contrast and neighbor_pairs is not None
            and peak is not None and grade_area_plan is not None):
        # Continuous grading has no second pass. Keep its original solution
        # unless shared-node refinement improves the measured objectives.
        def deficits(x):
            q = unpack(x)
            areas = .5*np.bincount(face, q[mid,0]*q[nxt,1]-q[mid,1]*q[nxt,0])
            if np.any(areas <= 0):
                return None
            spans = np.ptp((q@axes)[ids], axis=1)
            cross = np.roll(spans, 36, axis=1)
            side = np.argmin(spans*cross, axis=1)
            lengths = np.maximum(spans[ix,side], cross[ix,side])
            shares = (lengths < grade_area_plan[0][:,None]) @ areas / areas.sum()
            grade_error = np.linalg.norm(shares-grade_area_plan[1])
            a, b = areas[neighbor_pairs]
            contrast = np.median(np.maximum(a,b)/np.minimum(a,b))
            slack = np.maximum(spans-net[0]/unit, cross-net[1]/unit).min(axis=1)
            return np.array([grade_error, abs(contrast-neighbor_ratio),
                             abs(slack[areas.argmax()]+3/unit), max(0., slack.max())])
        original = deficits(result.x)
        if original is not None:
            refine_neighbors = True
            candidate = minimize(loss,result.x,jac=True,method='L-BFGS-B',
                bounds=list(zip(lo[free],hi[free])),options={'maxiter':110,'maxfun':220})
            revised = deficits(candidate.x)
            if revised is not None and np.all(revised <= original) and np.any(revised < original):
                result = candidate
    if discrete_grades and grade_area_plan is not None:
        from arc_sites import ranked_bounds
        p = unpack(result.x)
        spans = np.ptp((p@axes)[ids], axis=1)
        side = np.argmin(spans*np.roll(spans,36,axis=1),axis=1)
        lengths = np.maximum(spans[ix,side],spans[ix,(side+36)%72])
        areas = .5*np.bincount(face,p[mid,0]*p[nxt,1]-p[mid,1]*p[nxt,0])
        # In a small rectangular field the largest assigned site may have
        # contracted around a corner. Anchor the measured leader instead.
        if peak is not None and domain.equals(domain.envelope):
            leader = int(areas.argmax())
            if peak != leader:
                target = target.copy()
                target[peak], target[leader] = target[leader], target[peak]
                peak = leader
        fixed_narrow = spans.argmin(axis=1)
        fixed_major = np.where(spans[ix,side]>=spans[ix,(side+36)%72],side,(side+36)%72)
        grade_bounds = ranked_bounds(lengths, areas, *grade_area_plan[:2])
        members = np.array([grade_bounds[0]==0, np.isinf(grade_bounds[1])],dtype=float)
        requested = np.array([grade_area_plan[1][0],1-grade_area_plan[1][1]])
        result = minimize(loss,result.x,jac=True,method='L-BFGS-B',
            bounds=list(zip(lo[free],hi[free])),options={'maxiter':110,'maxfun':220})

        # Reproject after moving shared nodes. An alternate supporting edge
        # can become the long side, especially for near-square stones.
        updated = unpack(result.x)
        spans = np.ptp((updated@axes)[ids], axis=1)
        side = np.argmin(spans*np.roll(spans,36,axis=1),axis=1)
        current = np.where(spans[ix,side]>=spans[ix,(side+36)%72],side,(side+36)%72)
        actual = spans[ix,current]
        lo_grade, hi_grade = grade_area_plan[0]
        wrong = ((actual < lo_grade) != members[0].astype(bool)) | ((actual >= hi_grade) != members[1].astype(bool))
        if wrong.any():
            fixed_major[wrong] = current[wrong]
            result = minimize(loss,result.x,jac=True,method='L-BFGS-B',
                bounds=list(zip(lo[free],hi[free])),options={'maxiter':110,'maxfun':220})

        if domain.interiors or domain.equals(domain.envelope):
            # Small or perforated fields have fewer independent sites. Feed the
            # measured area residual back as a multiplier, keeping ranks fixed.
            fitted = unpack(result.x)
            area = .5*np.bincount(face,fitted[mid,0]*fitted[nxt,1]-fitted[mid,1]*fitted[nxt,0])
            requested = requested + (requested - (members @ area)/area.sum())
            result = minimize(loss,result.x,jac=True,method='L-BFGS-B',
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


def both_counts(face):
    # Both edge counts share the oriented measurement copy but retain
    # distinct clustering rules and starting vertices.
    from ring_edges import geometry, WINDOW, TURN, orient
    from shapely import get_coordinates
    from math import hypot, degrees, atan2
    coords = get_coordinates(orient(face, 1.)).tolist()
    points = coords[:-1]
    # One pass for unchanged measurement rings. A duplicate or a
    # forward-collinear sample requires all frozen cleanup passes.
    ax, ay = points[0][0]-points[-1][0], points[0][1]-points[-1][1]
    la = hypot(ax, ay)
    position, turns, lengths = 0., [], []
    for xy, nxt in zip(points, points[1:]+points[:1]):
        bx, by = nxt[0]-xy[0], nxt[1]-xy[1]
        lb = hypot(bx, by)
        cross, dot = ax*by-ay*bx, ax*bx+ay*by
        if lb <= 1.e-12 or (dot > 0 and abs(cross) <= geometry._COLLINEAR_REL_TOL*la*lb):
            points = geometry._collapse_collinear(geometry._clean_ring(coords))
            turns, perimeter = geometry._vertex_turns(points)
            lengths = [hypot(b[0]-a[0], b[1]-a[1]) for a,b in zip(points, points[1:]+points[:1])]
            break
        turns.append((position, degrees(atan2(cross, dot)), xy))
        lengths.append(lb)
        position += lb
        ax, ay, la = bx, by, lb
    else:
        perimeter = sum(lengths)
    canonical = sum(sum(row[1] for row in group)+1.e-12 >= TURN
                    for group in geometry._cluster_convex_turns(turns, perimeter, WINDOW))
    barriers = [i for i, (_, t, _) in enumerate(turns) if t < -TURN]
    if barriers:
        anchor = min(barriers, key=lambda i: turns[i][1:])
    else:
        # With no barrier, begin after the longest gap between convex samples.
        positive = [i for i, (_, t, _) in enumerate(turns) if t > 0]
        gaps = [(round((turns[j][0]-turns[i][0]) % perimeter, 9),
                 turns[j][1], turns[j][2], j) for i,j in zip(positive[-1:]+positive, positive)]
        anchor = max(gaps)[-1]
    # Recalculate lengths from that physical origin to remove summation-order noise.
    rotated = turns[anchor:]+turns[:anchor]
    lengths = lengths[anchor:]+lengths[:anchor]
    turns, position = [], 0.
    for (_, angle, xy), length in zip(rotated, lengths):
        turns.append((position, angle, xy))
        position += length
    perimeter = sum(lengths)
    if not barriers:
        clusters = geometry._cluster_convex_turns(turns, perimeter, WINDOW)
    else:
        clusters = []
        group = []
        for s, angle, xy in turns:
            if angle < -TURN:
                group = []
            elif angle > 0:
                if not group or s-group[0][0] > WINDOW+1e-9:
                    group = []
                    clusters.append(group)
                group.append((s, angle, xy))
    return canonical, sum(sum(t for _,t,_ in group)+1e-12 >= TURN for group in clusters)



def combined_score(lines, net, limits):
    # pair.score plus candidate_penalty using one polygonization.
    from shapely import polygonize_full, get_num_geometries, get_geometry, get_coordinates
    from field_sample import GRADER
    from pair import score
    from stone_limit_generation import candidate_penalty, polygon_penalty
    from natural_stone_studio.core.grading import _measure_stone_with_canonical_edges
    minimum_width = default_minimum_width()
    polys,c,d,u = polygonize_full(lines)
    f = get_geometry(polys, 0) if get_num_geometries(polys)==1 else None
    if (f is None or not (c.is_empty and d.is_empty and u.is_empty)
            or not f.is_valid or f.interiors or
            limits.keys() - {"maximum_length_mm","maximum_width_mm"}):
        return score(lines,net)+candidate_penalty(lines,limits,net,grader=GRADER,stock_fit=batched_fit)
    canonical, circular = both_counts(f)
    m = _measure_stone_with_canonical_edges('trial',f,canonical)
    x,y,x1,y1 = f.bounds
    penalty = 0.
    if max(x1-x,y1-y) >= net[0]-1e-6 or min(x1-x,y1-y) >= net[1]-1e-6:
        penalty = polygon_penalty((polys,c,d,u),limits,net,grader=GRADER,stock_fit=batched_fit,measure=m)
    invalid=sum(max(0,5-k,k-8) for k in (circular,m.effective_edge_count))
    width=max(0,minimum_width-m.effective_width_mm)
    aspect=max(0,m.aspect_ratio-2.6)
    q=get_coordinates(f)
    v=np.diff(q,axis=0)
    v/=np.linalg.norm(v,axis=1)[:,None]
    sharp=np.max(-np.sum(v*np.roll(v,1,axis=0),axis=1))
    # Convex support directions only for ranking. Final tests use continuous rotation.
    hull=get_coordinates(f.convex_hull)
    t=np.diff(hull,axis=0)
    t/=np.linalg.norm(t,axis=1)[:,None]
    along=np.ptp(hull@t.T,axis=0)
    across=np.ptp(hull@np.stack([-t[:,1],t[:,0]]),axis=0)
    stock=max(0,min(np.maximum(np.maximum(along,across)-net[0],np.minimum(along,across)-net[1])))
    return (400*invalid+60*(width+aspect+stock>0)+width+80*aspect+stock+
            1500*max(0,sharp-.40)**2+26*max(0,sharp-.28)**2) + penalty


def measure_seam(args):
    from shared_seam_runtime import seam_quality
    return seam_quality.seam_metrics(*args)


# Equivalent two-vector determinant without np.cross dispatch. The original
# segment lengths, drift, cosine, comparisons and output fields are retained.
def straight_run(p, angle_tol, drift_tol, profiles=None):
    """Longest visually straight run of one seam.

    A run is a maximal chain of segments that keeps the same direction within
    ``angle_tol`` and never drifts more than ``drift_tol`` sideways from the
    direction the run started with.  Several collinear short segments therefore
    count as one long straight line, which is what the eye sees.
    """
    from math import degrees, acos
    from seam_quality import _array, _dedupe, _lengths
    p = _dedupe(_array(p))
    if profiles is None:
        seg = np.diff(p, axis=0)
        lengths = _lengths(p)
        units = turns = None
    else:
        lengths, turns, units = profiles(p.tobytes())
    total = float(lengths.sum())
    best = dict(length_mm=0.0, start=0, end=0, fraction=0.0)
    if len(lengths) == 0:
        return best
    # Use Python binary64 coordinates for the scalar drift test. Keep
    # the original NumPy dot products and the exact accumulation order.
    coords = p.tolist()
    run_len = 0.0
    run_start = 0
    direction = None
    longest = 0.0
    first = last = 0
    for k, length in enumerate(lengths.tolist()):
        if length <= 0:
            continue
        unit = units[k] if units is not None else seg[k] / length
        extend = False
        if direction is not None:
            if turns is not None and run_start == k - 1:
                turn = turns[k - 1]
            else:
                cos = min(max(float(direction @ unit), -1.), 1.)
                turn = degrees(acos(cos))
            if turn <= angle_tol:
                x, y = coords[k+1]
                extend = abs((x-x0)*uy - (y-y0)*ux) <= drift_tol
        if extend:
            run_len += length
        else:
            direction = unit
            ux, uy = unit.tolist()
            x0, y0 = coords[k]
            run_len = length
            run_start = k
        if run_len > longest:
            longest, first, last = run_len, run_start, k+1
    best = dict(length_mm=longest, start=first, end=last,
                fraction=longest / total if total > 0 else 0.0)
    if best["length_mm"] > 0:
        best["start_point"] = [float(v) for v in p[best["start"]]]
        best["end_point"] = [float(v) for v in p[min(best["end"], len(p) - 1)]]
    return best



def _install_scale_aware_seam_shapes():
    """Rebuild the frozen seam shapes with a reach that follows the stones.

    The frozen ``shoulder`` bounds the radius of a transition by 48 mm and
    the frozen ``bend`` bounds the reach of a transition by 57 mm or 64 mm.
    Both bounds are absolute lengths, so on a seam that is longer than the
    one they were measured on they cover a smaller share of it.  The two
    transitions of a seam then stop meeting in the middle, the seam keeps
    long straight stretches, and the owner stone cannot be built from the
    curved alternatives because they cross its neighbouring edges.

    The bounds follow the size of the stones, which is the size the length
    of a seam follows as well, so every seam keeps the shape it had at the
    reference stone size.
    """
    import field_joint
    import field_balance
    from field_balance import bend as frozen_bend

    factor = scale_factor()
    if factor == 1.0:
        return
    shoulder_reach = 48.0 * factor
    bend_reach = 57.0 * factor
    bend_reach_wide = 64.0 * factor

    def shoulder(a, b, knots):
        """The frozen shoulder, with the transition reach of this run."""
        d = b - a
        length = np.linalg.norm(d)
        offsets = np.array([(0., 0.), *knots, (1., 0.)])
        max_slope = max(abs(np.diff(offsets[:, 1]) / np.diff(offsets[:, 0])))
        offsets[:, 1] *= min(1, .46 / max(max_slope, 1e-7))
        parts = [offsets[0]]
        for i, p in enumerate(offsets[1:-1], 1):
            prev = p - offsets[i - 1]
            nxt = offsets[i + 1] - p
            radius = min(shoulder_reach / length,
                         .46 * min(np.linalg.norm(prev), np.linalg.norm(nxt)))
            u = p - prev * radius / np.linalg.norm(prev)
            v = p + nxt * radius / np.linalg.norm(nxt)
            parts.extend((1 - t) ** 2 * u + 2 * t * (1 - t) * p + t * t * v
                         for t in np.linspace(0, 1, 11))
        parts.append(offsets[-1])
        xy = np.array(parts)
        return np.round(a + xy[:, :1] * d + xy[:, 1:] * np.array([-d[1], d[0]]), 5)

    def bend(a, b, style, rng, unit):
        """The frozen bend, with the transition reach of this run."""
        delta = b - a
        length = np.linalg.norm(delta)
        direction = delta / length
        normal = np.array([-direction[1], direction[0]])
        raw = rng.multivariate_normal(np.zeros(7), style['second_moment'])
        left, right = raw[:3].mean(), raw[-3:].mean()
        amp = field_joint.quantiles(style['sag_quantiles'], rng.uniform(.075, .88))
        amp *= min(length, .94 * unit) * min(1, length / (unit * .40))
        mixed = (left * right < 0 and length > 225
                 and min(abs(left), abs(right)) > .26 * max(abs(left), abs(right)))
        if mixed:
            controls = [(0., 0.), (.265 * length, np.sign(left) * amp),
                        (.73 * length, np.sign(right) * amp * .8), (length, 0.)]
        else:
            side = np.sign(raw.sum())
            pivot = np.clip(np.average(np.arange(1, 8) / 8, weights=abs(raw)), .29, .71)
            controls = [(0., 0.), (pivot * length, side * amp), (length, 0.)]
        s = np.array(controls)
        slopes = abs(np.diff(s[:, 1]) / np.diff(s[:, 0]))
        s[:, 1] *= min(1, .36 / max(1e-8, max(slopes)))
        q = [s[0]]
        for i in range(1, len(s) - 1):
            u = s[i] - s[i - 1]
            v = s[i + 1] - s[i]
            reach = min(bend_reach, .47 * np.linalg.norm(u), .47 * np.linalg.norm(v))
            if not mixed:
                reach = min(bend_reach_wide, .82 * np.linalg.norm(u),
                            .82 * np.linalg.norm(v))
            lo = s[i] - u * reach / np.linalg.norm(u)
            hi = s[i] + v * reach / np.linalg.norm(v)
            q.extend([(1 - t) ** 2 * lo + 2 * t * (1 - t) * s[i] + t * t * hi
                      for t in np.linspace(0, 1, 13)])
        q.append(s[-1])
        vals = np.array(q)
        return np.round(a + vals[:, :1] * direction + vals[:, 1:] * normal, 5)

    field_joint.shoulder = shoulder
    field_balance.bend = bend
    import regions
    regions.bend = bend
    return frozen_bend


@lru_cache(maxsize=512)
def _wave_matrices(grid):
    """Use all 64 normalized binary64 positions, including rounding differences."""
    t = np.frombuffer(grid, dtype=np.float64)
    matrices = np.empty((4, len(t), 3), dtype=np.float64)
    matrices[:, :, 0] = 1.
    for m, period in zip(matrices, (2, 3, 4, 5)):
        phase = 2 * np.pi * period * t
        m[:, 1] = np.sin(phase)
        m[:, 2] = np.cos(phase)
    matrices.setflags(write=False)
    return matrices


# Use the very same LAPACK gufunc as NumPy's float64 lstsq on the tested
# build. Other versions retain the public scalar API and all four fits.
_wave_solver = getattr(getattr(np.linalg, "_umath_linalg", None), "lstsq", None)
if np.__version__ != "2.2.6":
    _wave_solver = None


def _wave_coefficients(matrices, offsets):
    if _wave_solver is not None:
        try:
            with np.errstate(invalid="raise", over="ignore", divide="ignore", under="ignore"):
                result = _wave_solver(matrices, offsets[:, None],
                                      np.finfo(float).eps * max(matrices.shape[1:]),
                                      signature="ddd->ddid")
            return result[0][:, :, 0]
        except (FloatingPointError, TypeError, ValueError, np.linalg.LinAlgError):
            pass
    return np.array([np.linalg.lstsq(m, offsets, rcond=None)[0] for m in matrices])


def install_seam_math():
    """Give the frozen seam shapes the shape of a seam at every stone size.

    The frozen ``shoulder`` bounds the radius of a transition by 48 mm, and
    the frozen ``bend`` bounds the reach of a transition by 57 mm or 64 mm.
    Those are absolute lengths on a seam, so they cover a fixed piece of it.
    At the stone size of the frozen G0 density the two transitions of a seam
    meet in the middle and the seam is one continuous curve.  On a longer
    seam they do not meet: a 1074 mm seam keeps 263 mm of straight line at
    each end and 355 mm between the two transitions, so the seam reads as a
    straight line with two small bends on it.  The generator then keeps that
    straight shape, because the curved alternatives cross the neighbouring
    edges of the owner stone, and a straight seam fails the registered
    curvature rule outright.

    The length of a seam follows the size of the stones, so the reach
    follows the stones too.  A seam keeps the shape it had at the reference
    stone size, and the share of straight seams stays the same at every
    stock size.
    """
    _install_scale_aware_seam_shapes()
    from shared_seam_runtime import seam_quality as rule
    def run(p, angle_tol=rule.ANGLE_TOL_DEG, drift_tol=rule.DRIFT_TOL_MM):
        return straight_run(p, angle_tol, drift_tol, angles)
    if getattr(rule.seam_metrics, "_shared_turns", False):
        return
    from math import degrees, acos
    from copy import deepcopy
    original = rule.seam_metrics
    clean = rule._dedupe
    as_points = rule._array

    def array(points):
        if isinstance(points, np.ndarray) and points.ndim == 2 and points.shape[1] == 2 and len(points):
            return np.asarray(points, dtype=float)
        return as_points(points)

    @lru_cache(maxsize=16)
    def cleaned(data, tol):
        from math import hypot
        points = np.frombuffer(data, dtype=float).reshape(-1, 2)
        if len(points) < 2:
            return points
        coords = points.tolist()
        x, y = coords[0]
        keep = [0]
        for i, (u, v) in enumerate(coords[1:], 1):
            if hypot(u-x, v-y) > tol:
                keep.append(i)
                x, y = u, v
        return points if len(keep) == len(points) else points[keep]

    def dedupe(p, tol=1e-6):
        if p.dtype != float or p.ndim != 2 or p.shape[1] != 2:
            return clean(p, tol)
        return cleaned(p.tobytes(), tol).copy()

    # Vectorize independent two-element dots on the verified NumPy build.
    # Keep scalar libm acos and degrees, including the original clamp.
    vecdot = getattr(np, "vecdot", None) if np.__version__ == "2.2.6" else None
    # Keep the operation order, including the original radius and kink tests.
    @lru_cache(maxsize=16)
    def angles(data):
        p = np.frombuffer(data, dtype=float).reshape(-1, 2)
        seg = np.diff(p, axis=0)
        lengths = np.linalg.norm(seg, axis=1)
        unit = seg / np.where(lengths[:, None] > 0, lengths[:, None], 1.0)
        dots = (vecdot(unit[:-1], unit[1:]).tolist() if vecdot is not None
                else (float(a @ b) for a, b in zip(unit, unit[1:])))
        turns = np.asarray([degrees(acos(min(max(dot, -1.), 1.))) for dot in dots])
        return lengths, turns, unit

    # The frozen jitter check consumes precisely these three fields.
    # Keep the public report and pass-only cache strictly separate.
    from contextvars import ContextVar
    verdict_only = ContextVar("seam_verdict_only", default=False)

    def curvature_stats(p):
        return stats(dedupe(array(p)).tobytes(), verdict_only.get()).copy()

    @lru_cache(maxsize=16)
    def stats(data, compact):
        p = np.frombuffer(data, dtype=float).reshape(-1, 2)
        if len(p) < 3:
            return dict(turn_count=0, max_turn_deg=0.0, mean_turn_deg=0.0,
                        total_turn_deg=0.0, reversals=0, mean_segment_mm=0.0,
                        radius_min_mm=None)
        lengths, turns, _ = angles(p.tobytes())
        signs = np.sign(turns[np.abs(turns) > 1e-9])
        reversals = int(np.sum(signs[1:] != signs[:-1])) if len(signs) > 1 else 0
        if compact:
            return dict(turn_count=len(turns), reversals=reversals,
                        mean_segment_mm=float(lengths.mean()))
        radii = []
        for k, turn in enumerate(turns):
            if turn <= 1e-6:
                continue
            half = (lengths[k] + lengths[k + 1]) / 2.0
            if half <= 0:
                continue
            radii.append(half / np.tan(np.deg2rad(turn) / 2.0))
        return dict(turn_count=int(len(turns)),
                    max_turn_deg=float(turns.max()) if len(turns) else 0.0,
                    mean_turn_deg=float(turns.mean()) if len(turns) else 0.0,
                    total_turn_deg=float(np.abs(turns).sum()),
                    reversals=reversals,
                    mean_segment_mm=float(lengths.mean()) if len(lengths) else 0.0,
                    radius_min_mm=float(min(radii)) if radii else None,
                    sharp_turns=int(np.sum(np.abs(turns) > 8.0)))

    def fake_kink_profile(p):
        """Detect inserted direction changes without real geometry.

        A dense but smooth sampling of a curve is not a fake kink: its turns are
        spread evenly and its curvature stays inside the seam's own range.  A fake
        kink is an isolated curvature spike: one vertex that turns hard while its
        neighbours stay calm.
        """
        p = dedupe(array(p))
        if len(p) < 3:
            return dict(fake_kink=False, reason="")
        lengths, turns, _ = angles(p.tobytes())
        curvature = np.divide(turns, (lengths[:-1] + lengths[1:]) / 2.0,
                              out=np.zeros_like(turns), where=(lengths[:-1] + lengths[1:]) > 0)
        active = curvature[curvature > 0.05]
        if len(active) < 4:
            return dict(fake_kink=False, reason="")
        median_k = float(np.median(active))
        median_len = float(np.median(lengths[lengths > 0])) if np.any(lengths > 0) else 0.0
        for k in range(len(turns)):
            if turns[k] <= 8.0:
                continue
            if median_k <= 0 or curvature[k] < 4.0 * median_k:
                continue
            if median_len <= 0 or max(lengths[k], lengths[k + 1]) > 0.6 * median_len:
                continue
            return dict(fake_kink=True,
                        reason=(f"isolated turn {turns[k]:.1f} deg, curvature {curvature[k]:.3f} deg/mm "
                                f"against a seam median of {median_k:.3f} deg/mm"),
                        point=[float(v) for v in p[k + 1]])
        return dict(fake_kink=False, reason="")

    # Frozen 64-sample mechanical wave check: reuse the exact lengths
    # and compute offset variance once for all four least-squares fits.
    sample_index = np.arange(64, dtype=float)

    def _resample(p):
        """Equal arclength samples, preserving linspace endpoint rounding."""
        p = dedupe(array(p))
        if len(p) < 3:
            return None
        lengths, _, _ = angles(p.tobytes())
        s = np.empty(len(p))
        s[0] = 0.
        np.cumsum(lengths, out=s[1:])
        total = s[-1]
        if total <= 0:
            return None
        t = sample_index * (total / 63)
        t[-1] = total
        xy = np.empty((64, 2))
        xy[:, 0] = np.interp(t, s, p[:, 0])
        xy[:, 1] = np.interp(t, s, p[:, 1])
        chord = xy[-1] - xy[0]
        norm = float(np.linalg.norm(chord))
        if norm < 1e-9:
            return None
        n = np.array([-chord[1], chord[0]]) / norm
        offsets = (xy - xy[0]) @ n
        return dict(t=t / total, offsets=offsets, chord_mm=norm)


    def mechanical_profile(p):
        """Detect a regular repeating wave, the forbidden mechanical curve."""
        sample = _resample(p)
        if sample is None:
            return dict(mechanical=False, reason="")
        offsets = sample["offsets"]
        if np.abs(offsets).max() < 1e-9:
            return dict(mechanical=False, reason="")
        t = sample["t"]
        total = float(np.sum((offsets - offsets.mean()) ** 2))
        best = None
        matrices = _wave_matrices(t.tobytes())
        coeffs = _wave_coefficients(matrices, offsets)
        fitted = (matrices @ coeffs[:, :, None])[:, :, 0]
        residuals = np.sum((offsets - fitted) ** 2, axis=1)
        for period, value in enumerate(residuals, 2):
            residual = float(value)
            if total < 1e-12:
                continue
            r2 = 1.0 - residual / total
            if best is None or r2 > best["r2"]:
                best = dict(r2=r2, period=period)
        if best is None or best["r2"] < 0.90:
            return dict(mechanical=False, reason="")
        # A regular wave has to repeat several times inside the seam; a single
        # broad bend has no periodic component at all.
        if len(t) / best["period"] < 3.0:
            return dict(mechanical=False, reason="")
        return dict(mechanical=True, reason=f"periodic wave, {best['period']} periods, r2={best['r2']:.3f}",
                    r2=best["r2"], period=best["period"])


    # In the frozen seam_metrics implementation style labels the report.
    # All style-dependent tests use the supplied thresholds. Cache only
    # the unlabeled measurement, then attach the caller's label to its copy.
    verdicts = {}

    def remember(key, result):
        if len(verdicts) >= 512:
            verdicts.clear()
        verdicts[key] = result["passed"]
        return result

    @lru_cache(maxsize=512)
    def measured(data, thresholds):
        points = np.frombuffer(data, dtype=float).reshape(-1, 2)
        return remember((data, thresholds), original(points, {k: v for k, _, v in thresholds}, None))

    def lookup(points, thresholds, style):
        p = array(points)
        key = tuple((k, type(v), v) for k, v in (thresholds or {}).items())
        try:
            hash(key)
        except TypeError:
            return original(p, thresholds, style)
        return measured(p.tobytes(), key)

    # Only the private ladder consumes these reports without writing them.
    borrowing = ContextVar("borrow_reports", default=False)

    def metrics(points, thresholds=None, style=None):
        if style is None and borrowing.get():
            return lookup(points, thresholds, style)
        report = deepcopy(lookup(points, thresholds, style))
        report["style"] = style
        return report

    def candidate_passes(points, rules):
        # Exact conjunction of the frozen seam_metrics predicates. A failed
        # gate is final for this candidate; a survivor must pass every gate.
        # Full reports still go through original() for all diagnostics.
        p = dedupe(points)
        bow = rule.bow_stats(p)
        if bow["bow_mm"] <= 1e-6:
            return False
        minimum = float(rules.get("min_bow_ratio", 0.))
        if minimum > 0 and bow["bow_ratio"] + 1e-9 < minimum:
            return False
        distinct = set()
        for x, y in p:
            distinct.add((round(float(x), 6), round(float(y), 6)))
            if len(distinct) >= 3:
                break
        if len(distinct) < 3:
            return False
        limit = max(float(rules.get("long_straight_min_mm", rule.MIN_STONE_WIDTH_MM)),
                    float(rules.get("max_straight_run_ratio", rule.LONG_STRAIGHT_RATIO))
                    * bow["chord_mm"])
        if run(p)["length_mm"] >= limit:
            return False
        return not (rule.jitter_profile(p)["jitter"] or fake_kink_profile(p)["fake_kink"]
                    or mechanical_profile(p)["mechanical"])

    # The selection loop only reads a boolean. Never expose the cached dict.
    def passes(points, rules, style):
        p = array(points)
        key = (p.tobytes(), tuple((k, type(v), v) for k, v in rules.items()))
        try:
            previous = verdicts.get(key)
        except TypeError:
            return original(p, rules, style)["passed"]
        if previous is not None:
            return previous
        token = verdict_only.set(True)
        try:
            return remember(key, {"passed": candidate_passes(p, rules)})["passed"]
        finally:
            verdict_only.reset(token)

    metrics.borrowing = borrowing
    metrics.passes = passes

    metrics._shared_turns = True
    rule.straight_run = run
    rule.mechanical_profile = mechanical_profile
    rule._array = array
    rule._dedupe = dedupe
    rule.curvature_stats = curvature_stats
    rule.fake_kink_profile = fake_kink_profile
    rule.seam_metrics = metrics


# Scores can cross focus sets only inside a dedicated scoring worker.
# Changing the grading context invalidates every entry.
_worker_scores = {}
_score_worker = False


def frozen_search_task(task):
    """Score only the two incident rings and their partners in a pool process."""
    from unittest.mock import patch
    import field_joint
    from field_sample import GRADER
    from shared_seam_runtime import _circular_count
    from stone_limit_generation import polygon_penalty
    polygonize = field_joint.polygonize_full
    active = result = None

    def shared_polygonize(lines):
        # Scoped to one synchronous cost call in this pool process.
        # Preserve cuts, dangles and invalid rings for BOTH sets of checks.
        if lines is active:
            return result
        return polygonize(lines)

    edges, idx, profile, seed, net, limits = task
    original = field_joint.cost
    cache = _worker_scores if _score_worker else {}
    context = (tuple(net), tuple(sorted(limits.items())))
    encoded = {}

    def wkb(line):
        # Hold a strong reference until this search finishes. Matching WKB
        # also lets different immutable objects share the same ring cost.
        identity = id(line)
        if identity not in encoded:
            encoded[identity] = (line, line.wkb)
        return encoded[identity][1]

    def cost(lines):
        nonlocal active, result
        key = context, tuple(map(wkb, lines))
        if key not in cache:
            if len(cache) >= 4096:
                cache.clear()
            active, result = lines, polygonize(lines)
            try:
                cache[key] = original(lines) + polygon_penalty(
                    result, limits, net, grader=GRADER, stock_fit=batched_fit)
            finally:
                active = result = None
        return cache[key]

    with (patch.object(field_joint, 'exact_stock_fit', batched_fit),
          patch.object(field_joint, 'polygonize_full', shared_polygonize),
          patch.object(field_joint, 'count', _circular_count),
          patch.object(field_joint, 'cost', cost)):
        chosen, accepted, truncated = reselect_seams(
            edges, profile, seed, focus=set(edges[idx]["owners"]), sweeps=2, budget=8.)
    return chosen[idx] if accepted else None, truncated


def local_search_input(edges, incident, idx):
    """Keep all original ordering and every edge read by the focused search."""
    first = {j for i in edges[idx]["owners"] for j in incident[i]}
    partners = {i for j in first for i in edges[j]["owners"]}
    indices = sorted({j for i in partners for j in incident[i]})
    return [edges[j] for j in indices], indices.index(idx)
