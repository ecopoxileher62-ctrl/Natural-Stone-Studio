"""Circular semantic corners for frozen machining analysis, no geometry edits."""
from shapely.geometry.polygon import orient
from natural_stone_studio.core import semantic_geometry as geometry

WINDOW = geometry.DEFAULT_MERGE_WINDOW_MM
TURN = geometry.DEFAULT_MIN_TURN_DEG
if (WINDOW, TURN) != (140., .15):
    raise RuntimeError("Unexpected reference thresholds")


def ring_groups(face):
    """Start a scan at a true barrier. Never join clusters across a concavity."""
    if face.geom_type != 'Polygon' or not face.is_valid or face.is_empty or face.interiors:
        raise ValueError("Expected one valid simple stone")
    # Reference collinearity filter on the measurement copy alone.
    ring = orient(face, 1.0).exterior.coords
    points = geometry._collapse_collinear(geometry._clean_ring(ring))
    turns, perimeter = geometry._vertex_turns(points)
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
    turns, perimeter = geometry._vertex_turns(points[anchor:]+points[:anchor])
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
    return [group for group in clusters if sum(t for _,t,_ in group)+1e-12 >= TURN]


def corners(face):
    return tuple(max(g,key=lambda v:v[1])[2] for g in ring_groups(face))


def count(face):
    return len(ring_groups(face))
