"""Rejected local constructions, retained for diagnosis only. No automatic retry."""
from itertools import combinations
from shapely.geometry import LineString, Point
from natural_stone_studio.core.semantic_geometry import semantic_corners

def chords(zone):
    # Sample arcs between measured corner events, including smooth spans.
    rim = zone.exterior
    offsets = sorted(rim.project(Point(p)) for p, *_ in semantic_corners(zone))
    sites = []
    for a, b in zip(offsets, offsets[1:] + [offsets[0]+rim.length]):
        count = max(2, round((b-a)/35))
        sites.extend((a+(b-a)*j/count) % rim.length for j in range(count))
    points = [rim.interpolate(s) for s in sorted(sites)]
    options = []
    for a, b in combinations(points, 2):
        if a.distance(b) < 200:
            continue
        # Extend through both sides so intersections belong to the actual rim.
        dx, dy = b.x-a.x, b.y-a.y
        line = LineString([(a.x-dx, a.y-dy), (b.x+dx, b.y+dy)])
        options.append((line.distance(zone.centroid), a.distance(b), line))
    for _, _, line in sorted(options, key=lambda t: t[:2]):
        yield line


def rejected_p09_third_seams(parts, cuts):
    pts = list(parts[1].union(parts[5]).exterior.coords)[:-1]
    fixed, previous = cuts[2].coords
    pos = pts.index(previous)
    for k in [pos-i for i in range(1,31)]+[pos+i for i in range(1,31)]:
        yield cuts[:2]+[LineString([fixed,pts[k]])]+cuts[3:]


def rejected_p09_first_seams(parent, cuts):
    vertices = sorted((x,y) for x,y in parent.exterior.coords if 6091<x<6280 and y>1480)
    for p in vertices[:24]:
        yield [LineString([cuts[0].coords[0],cuts[1].coords[-1],p])]+cuts[1:]
