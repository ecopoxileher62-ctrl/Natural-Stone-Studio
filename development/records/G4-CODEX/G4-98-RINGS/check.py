# Reference from 0f2371bc, shared_seam_runtime.py
import sys,math,json,time
from pathlib import Path
from shapely.geometry import Polygon
from stone_limit_worker import LIVE
sys.path.insert(0,str(LIVE))
import curve_trial
from shared_seam_runtime import _turn_block,_circular_count
def reference(face, canonical=None):
    """Reuse each signed turn after rotating to the frozen concavity anchor."""
    from ring_edges import geometry, WINDOW, TURN, orient, count
    from shapely import get_coordinates
    points = get_coordinates(orient(face, 1.)).tolist()[:-1]
    # Fuse cleaning, collinearity detection, lengths and signed turns.
    # If either cleanup would change a vertex, use the frozen algorithm
    # including all subsequent collapse passes and its exact anchor rules.
    tol = geometry._COLLINEAR_REL_TOL
    turns = []
    anchor = None
    ax = points[0][0] - points[-1][0]
    ay = points[0][1] - points[-1][1]
    la = math.hypot(ax, ay)
    for xy, nxt in zip(points, points[1:] + points[:1]):
        bx, by = nxt[0] - xy[0], nxt[1] - xy[1]
        lb = math.hypot(bx, by)
        cross, dot = ax * by - ay * bx, ax * bx + ay * by
        if lb <= 1e-12 or (dot > 0 and abs(cross) <= tol * la * lb):
            return count(face)
        angle = math.degrees(math.atan2(cross, dot))
        if angle < -TURN and (anchor is None or (angle, xy) < turns[anchor][:2]):
            anchor = len(turns)
        turns.append((angle, xy, lb))
        ax, ay, la = bx, by, lb
    if anchor is None:
        return count(face)
    rotated = turns[anchor:] + turns[:anchor]
    # Accumulate again from the anchor in the original order. Do not
    # subtract prefix lengths: rounding could move a turn across WINDOW.
    groups = []
    group = []
    position = 0.
    for angle, _, length in rotated:
        if angle < -TURN:
            group = []
        elif angle > 0:
            if not group or position - start > WINDOW + 1e-9:
                group = []
                start = position
                groups.append(group)
            group.append(angle)
        position += length
    corners = sum(sum(g) + 1e-12 >= TURN for g in groups)
    if canonical is not None and 5 <= corners <= 8:
        # Keep the original vertex order for the independent canonical test.
        position = 0.
        rows = []
        for angle, xy, length in turns:
            rows.append((position, angle, xy))
            position += length
        perimeter = sum(row[2] for row in turns)
        canonical.append(sum(sum(row[1] for row in group)+1e-12 >= TURN
                             for group in geometry._cluster_convex_turns(rows, perimeter, WINDOW)))
    return corners



root=Path(__file__).resolve().parent.parent/'G4-96-NEIGHBOR'
faces=[]
for name in ['C2','E2']:
    data=json.loads((root/name/'1/layout.json').read_bytes())
    for row in data['faces']:
        ring=row['ring'][:-1]
        for k in (0,len(ring)//2):
            for delta in (0., .01, -.01):
                points=list(ring)
                x,y=points[k]
                points[k]=[x+delta,y]
                faces.append(Polygon(points))
for n in range(3,162):
    pts=[(math.cos(2*math.pi*i/n),math.sin(2*math.pi*i/n)) for i in range(n)]
    faces.extend([Polygon(pts),Polygon(pts[::-1])])
def run(fn):
    start=time.perf_counter()
    rows=[]
    for face in faces:
        canonical=[]
        rows.append((fn(face,canonical),canonical))
    print(fn.__name__,len(rows),time.perf_counter()-start)
    return rows
assert run(reference)==run(_circular_count)
print('identical',_turn_block.cache_info())
