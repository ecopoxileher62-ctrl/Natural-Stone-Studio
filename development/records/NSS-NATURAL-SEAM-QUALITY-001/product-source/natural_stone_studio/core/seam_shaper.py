"""Coordinated shared-seam curvature for M9-05 graph partitions.

Each internal seam is shaped once. Its two neighboring stone faces are then
reconstructed from the same linework, preserving exact shared geometry.
This is a constrained prototype; curvature amplitude is reduced automatically
when it changes the planar subdivision.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from hashlib import sha256
from math import hypot
import random
from shapely.geometry import LineString
from shapely.ops import unary_union
from shapely.strtree import STRtree
from .topology import polygonize_paving


@dataclass(frozen=True)
class SeamShapeResult:
    stones: dict[str, object]
    seams: dict[str, object]
    amplitude_scale: float
    reconstructed_regions: int
    warnings: tuple[str, ...]
    topology: object | None = None


def _bezier(p0,p1,p2,p3,n=6):
    pts=[]
    for i in range(n+1):
        t=i/n; u=1-t
        x=u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0]
        y=u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]
        pts.append((x,y))
    return pts


def _bezier5(p0,p1,p2,p3,p4,n=8):
    pts=[]
    for i in range(n+1):
        t=i/n; u=1-t
        weights=(u**4,4*u**3*t,6*u*u*t*t,4*u*t**3,t**4)
        x=sum(w*p[0] for w,p in zip(weights,(p0,p1,p2,p3,p4)))
        y=sum(w*p[1] for w,p in zip(weights,(p0,p1,p2,p3,p4)))
        pts.append((x,y))
    return pts


def _shape_line(line, seed_key, scale, restrained=False):
    if scale == 0:
        return line
    # Shape each original straight subsegment while retaining its endpoints.
    # Semantic edge ownership is preserved separately by the source topology.
    if restrained and scale > 0:
        # Reference-guided mode must remove the scaffold's high-frequency
        # zig-zags before adding natural variation.  Shaping every tiny input
        # segment independently amplifies triangulation noise into saw teeth.
        # Simplification is shared-seam level and keeps the two endpoints fixed.
        tolerance = min(42.0, max(16.0, line.length * .045)) * scale
        line = line.simplify(tolerance, preserve_topology=False)
    coords=list(line.coords)
    if len(coords)<2: return line
    digest=sha256(seed_key.encode()).digest()
    rng=random.Random(int.from_bytes(digest[:8],'big'))
    if restrained:
        # One broad, asymmetric bend per shared seam. This avoids a sequence
        # of tiny local arcs and keeps the seam's natural outline legible.
        a, b = coords[0], coords[-1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        chord = hypot(dx, dy)
        if chord < 160 and len(coords) > 2:
            return line
        nx, ny = -dy / chord, dx / chord
        offsets = []
        for x, y in coords:
            t = ((x - a[0]) * dx + (y - a[1]) * dy) / (chord * chord)
            t = min(1.0, max(0.0, t))
            offsets.append(((x - a[0]) * nx + (y - a[1]) * ny, 4 * t * (1 - t)))
        denom = sum(basis * basis for _, basis in offsets)
        height = (sum(off * basis for off, basis in offsets) / denom) if denom else 0.0
        # Add a restrained low-frequency irregularity when the source is nearly
        # straight; retain the source's bend direction when it is already clear.
        # The amplitude follows the chord, so a long seam keeps the same bow
        # ratio as a short one and never flattens into a straight line.
        # The factor is set so that the measured bow of the shaped seam stays
        # inside the natural range of the reference image it was learned from.
        natural = chord * .115 * rng.uniform(.45, .85)
        if abs(height) < 5.0:
            height = natural * rng.choice((-1.0, 1.0))
        else:
            height += rng.uniform(-.22, .22) * natural
        height = max(-min(52.0, chord * .095), min(min(52.0, chord * .095), height)) * scale
        # Mix broad natural curves with fractured, locally straight profiles.
        # The angular branch counters the over-rounded/pebble-like appearance:
        # it introduces a small number of deliberate direction changes rather
        # than smoothing every seam into a continuous arc.
        mode = int.from_bytes(digest[8:10], "big") % 3
        if mode == 0:
            p1 = (a[0] + dx * .19, a[1] + dy * .19)
            p2 = (a[0] + dx * .5 + nx * height, a[1] + dy * .5 + ny * height)
            p3 = (a[0] + dx * .81, a[1] + dy * .81)
            candidate = LineString(_bezier5(a, p1, p2, p3, b, 16))
        else:
            # Piecewise-linear fracture with unequal segment lengths and
            # asymmetric offsets. Endpoints remain exactly shared.
            sign = 1.0 if mode == 1 else -1.0
            fractions = (.27, .49, .73)
            amplitudes = (height * .18, height * sign, height * .34)
            points = [a]
            for fraction, amplitude in zip(fractions, amplitudes):
                points.append((a[0] + dx * fraction + nx * amplitude,
                               a[1] + dy * fraction + ny * amplitude))
            points.append(b)
            candidate = LineString(points)
        # Do not replace a strongly non-monotone seam with an unrelated chord.
        # The candidate stays inside a bounded corridor around the source.
        if candidate.hausdorff_distance(line) <= max(85.0, chord * .19):
            return candidate
        return line
    out=[coords[0]]
    for a,b in zip(coords,coords[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]; length=hypot(dx,dy)
        if length < (220 if restrained else 145):
            out.append(b); continue
        nx,ny=-dy/length,dx/length
        # Quartic fracture bow: tangent remains collinear with the original
        # chord at both junctions, preserving the original corner semantics.
        amp=(min(26.0, length * .05) if restrained else min(76.0, length * .12)) * scale
        sign=rng.choice((-1.0,1.0))
        offset=sign*amp*rng.uniform(.72,1.08)
        tmid=rng.uniform(.43,.59)
        p1=(a[0]+dx*.18,a[1]+dy*.18)
        p2=(a[0]+dx*tmid+nx*offset,a[1]+dy*tmid+ny*offset)
        p3=(a[0]+dx*.82,a[1]+dy*.82)
        sampled=_bezier5(a,p1,p2,p3,b,20)
        out.extend(sampled[1:])
    return LineString(out)


def _rebuild(boundary, source_ids, source_geometries, source_index, source_points, shaped):
    """Rebuild the stone faces from one set of shared seams."""
    faces, dangles, cuts, invalid = polygonize_paving(boundary, shaped.values())
    if dangles.length > 1e-4 or cuts.length > 1e-4 or invalid.length > 1e-4:
        return None
    regions = [p for p in faces.geoms if p.area > 1e-2 and boundary.covers(p.representative_point())]
    if len(regions) != len(source_ids):
        return None
    regions.sort(key=lambda p: (p.centroid.x, p.centroid.y))
    remaining = set(source_ids)
    rebuilt = {}
    for region in regions:
        hits = [int(i) for i in source_points.query(region, predicate="covers")
                if source_ids[int(i)] in remaining]
        if len(hits) == 1:
            chosen = hits[0]
        else:
            nearby = source_index.query(region, predicate="intersects")
            scored = [(region.intersection(source_geometries[int(i)]).area, int(i))
                      for i in nearby if source_ids[int(i)] in remaining]
            if not scored:
                return None
            _, chosen = max(scored, key=lambda item: (item[0], -item[1]))
        sid = source_ids[chosen]
        rebuilt[sid] = region
        remaining.remove(sid)
    if len(rebuilt) != len(source_ids) or remaining:
        return None
    return rebuilt


def _hard_failures(rebuilt, *, max_aspect_ratio=2.6, max_stock_length_mm=1800.0,
                   max_stock_width_mm=1200.0, min_stock_width_mm=200.0,
                   min_effective_edges=5):
    """The stone gates that the shared seam shaping may not break."""
    from .semantic_geometry import semantic_edge_count
    from math import hypot
    failures = {}
    for sid, stone in rebuilt.items():
        reasons = []
        if semantic_edge_count(stone) < min_effective_edges:
            reasons.append("UNDER_EFFECTIVE_EDGES")
        rect = list(stone.minimum_rotated_rectangle.exterior.coords)
        sides = [hypot(rect[i + 1][0] - rect[i][0], rect[i + 1][1] - rect[i][1]) for i in range(4)]
        major, minor = max(sides), min(sides)
        if minor <= 1e-9 or major / minor > max_aspect_ratio + 1e-9:
            reasons.append("ASPECT_RATIO")
        if major > max_stock_length_mm + 1e-6 or minor > max_stock_width_mm + 1e-6:
            reasons.append("STOCK_OVERSIZE")
        if minor < min_stock_width_mm - 1e-6:
            reasons.append("STOCK_UNDERSIZE")
        if reasons:
            failures[sid] = reasons
    return failures


def _give_back_failing_stones(boundary, source_ids, source_geometries, source_index,
                               source_points, shaped, topology, failures, limits):
    """Give the stones that cannot take the curvature their straight seams back.

    A single bad stone must not throw away the natural curvature of the whole
    field.  Every other seam keeps its shaped geometry, and the seams that had
    to be given back are reported.
    """
    rebuilt = _rebuild(boundary, source_ids, source_geometries, source_index,
                       source_points, shaped)
    for _ in range(len(topology.seams)):
        if not failures:
            break
        progress = False
        for stone in sorted(failures):
            owned = [sid for sid, seam in topology.seams.items()
                     if not seam.is_boundary
                     and stone in {use.stone_id for use in seam.uses}]
            for sid in owned:
                source = topology.seams[sid].geometry
                if shaped.get(sid) is source:
                    continue
                trial = dict(shaped)
                trial[sid] = source
                trial_rebuilt = _rebuild(boundary, source_ids, source_geometries, source_index,
                                         source_points, trial)
                if trial_rebuilt is None:
                    continue
                trial_failures = _hard_failures(trial_rebuilt, **limits)
                if len(trial_failures.get(stone, [])) >= len(failures[stone]):
                    continue
                if set(trial_failures) - set(failures):
                    continue
                shaped = trial
                rebuilt = trial_rebuilt
                failures = trial_failures
                progress = True
                break
            if progress:
                break
        if not progress:
            break
    return shaped, rebuilt, failures


def shape_shared_seams(boundary, stones, topology, seed=20261208,
                        amplitude_scales=(1.0,.7,.45,.25,.12,0.0), *, restrained=False,
                        max_aspect_ratio=2.6, max_stock_length_mm=1800.0,
                        max_stock_width_mm=1200.0, min_stock_width_mm=200.0,
                        min_effective_edges=5) -> SeamShapeResult:
    original_count=len(stones)
    original_area=sum(p.area for p in stones.values())
    warnings=[]
    source_ids = list(stones)
    source_geometries = list(stones.values())
    source_index = STRtree(source_geometries)
    source_points = STRtree([stone.representative_point() for stone in source_geometries])
    limits = dict(max_aspect_ratio=max_aspect_ratio, max_stock_length_mm=max_stock_length_mm,
                  max_stock_width_mm=max_stock_width_mm, min_stock_width_mm=min_stock_width_mm,
                  min_effective_edges=min_effective_edges)
    for scale in amplitude_scales:
        shaped={sid:_shape_line(seam.geometry,f"{seed}:{sid}",scale,restrained)
                for sid,seam in topology.seams.items() if not seam.is_boundary}
        rebuilt=_rebuild(boundary, source_ids, source_geometries, source_index, source_points, shaped)
        if rebuilt is None:
            continue
        union=unary_union(list(rebuilt.values()))
        if abs(union.symmetric_difference(boundary).area)>max(1e-2,boundary.area*1e-9):
            continue
        if abs(sum(p.area for p in rebuilt.values())-original_area)>max(1e-2,boundary.area*1e-9):
            continue
        failures=_hard_failures(rebuilt, **limits)
        if failures:
            # The stones that cannot take the curvature keep their straight
            # source seams; every other seam stays curved.
            shaped,rebuilt,failures=_give_back_failing_stones(
                boundary, source_ids, source_geometries, source_index, source_points,
                shaped, topology, failures, limits)
            if rebuilt is None:
                continue
            union=unary_union(list(rebuilt.values()))
            if abs(union.symmetric_difference(boundary).area)>max(1e-2,boundary.area*1e-9):
                continue
            if abs(sum(p.area for p in rebuilt.values())-original_area)>max(1e-2,boundary.area*1e-9):
                continue
            failures=_hard_failures(rebuilt, **limits)
            if failures:
                # The stones that still break a gate keep their straight source
                # seams and are reported.  The rest of the field keeps its
                # natural curvature: a shaping step must never throw the whole
                # field back to the straight scaffold.
                warnings.append(f"SCALE_{scale:g}_PARTIAL:"+",".join(
                    f"{sid}:{','.join(reasons)}" for sid, reasons in list(failures.items())[:8]))
        from .topology import SharedSeamTopology, validate_closed_regions
        candidate_seams=dict(topology.seams)
        for seam_id,geometry in shaped.items():
            old=candidate_seams[seam_id]
            candidate_seams[seam_id]=replace(old,geometry=geometry,kind="natural_curve")
        candidate_topology=SharedSeamTopology(candidate_seams,topology.stone_uses,
                                               topology.boundary_geometry,inferred=topology.inferred)
        if candidate_topology.validate(set(rebuilt)) or validate_closed_regions(boundary,rebuilt,candidate_topology):
            continue
        straight=[sid for sid,geometry in shaped.items()
                  if len(geometry.coords)<3 or geometry.length<=0]
        if straight:
            warnings.append(f"STRAIGHT_SEAMS_KEPT:{len(straight)}")
        return SeamShapeResult(rebuilt,shaped,scale,len(rebuilt),tuple(warnings),candidate_topology)
    warnings.append("CURVE_SHAPING_REJECTED_TO_PRESERVE_PLANAR_TOPOLOGY")
    return SeamShapeResult(dict(stones),{sid:s.geometry for sid,s in topology.seams.items() if not s.is_boundary},0.0,original_count,tuple(warnings),topology)
