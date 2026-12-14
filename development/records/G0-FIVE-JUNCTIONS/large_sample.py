"""Formal large-sample run with the accepted five-style engine.

The five-style path is the accepted visual baseline. Its `five.generate`
works on a fixed case table, so a larger field is produced by calling the
same locked engine functions with a larger field and a matching stone count.

Stone count follows the density of the accepted case for the same style, so
the large sample carries the same visual scale as the accepted small one.

The run reports the technical gates; whether it counts as the formal sample
is decided by those gates, not by the run itself.
"""
from __future__ import annotations

import json
import shutil
from collections import defaultdict
import sys
import time
from pathlib import Path

import numpy as np
from shapely.geometry import LineString

HERE = Path(__file__).resolve().parent
LOCKED = HERE.parent / "G0-FIVE-JUNCTIONS"
sys.path.insert(0, str(LOCKED))
sys.path.insert(0, str(HERE.parent / "AB-VISUAL-RESTORE"))
sys.path.insert(0, str(HERE.parent / "G0-LIVE-REGION"))

# Importing five bootstraps the locked source and brings the locked engine
# modules in with it. The bootstrap must run in a fresh interpreter, so it is
# not repeated here.
from five import (CASES, ALIGNED, NET, source, layout, adjust, constrain,  # noqa: E402
                  bend, rings, options, inspect, export, read, preview, save,
                  score, flowing, optimize, audit)
from split_overflow import split_overflow_stones  # noqa: E402

LAYER_OUTLINE = "0A-景观主线"
LAYER_FILL = "OF-填充"
LAYER_LABEL = "0F-铺装编号"
LAYER_COLORS = {LAYER_OUTLINE: 4, LAYER_FILL: 251, LAYER_LABEL: 7}



def large_case(style, side_mm, stones=None, shape=None):
    """Field size and stone count for a scaled field at the style density.

    The field keeps the aspect ratio of the accepted case so the visual
    scale of the stones matches the accepted sample. ``side_mm`` gives the
    longer side.
    """
    w, h, n = CASES[style]
    area = w * h / 1e6
    if shape == "square":
        ratio = (1.0, 1.0)
    else:
        ratio = (w / max(w, h), h / max(w, h))
    longer = side_mm / 1000.0
    shorter = longer * (ratio[1] / ratio[0] if ratio[0] >= ratio[1]
                        else ratio[0] / ratio[1])
    # Construction dimensions are whole millimetres. A fractional height
    # leaves the boundary a few nanometres away from the declared domain and
    # the coverage check then reports a small but real gap.
    width = float(round(longer * 1000.0))
    height = float(round(shorter * 1000.0))
    if stones is None:
        stones = int(round((width * height / 1e6) / area * n))
    return width, height, stones


def generate(style, seed, folder, width, height, n, budget=82.0):
    start = time.monotonic()
    profile = json.loads((LOCKED / "profiles.json").read_bytes())[style]
    if profile["sha256"] != source(style)[1]:
        raise ValueError("Unbound profile")
    rng = np.random.default_rng(seed)
    unit = np.sqrt(width * height / n)

    pts, adj, target = layout(width, height, n, profile, rng)
    pts = adjust(pts, adj, width, height, unit, profile)
    pts, _ = constrain(pts, adj, width, height, target, unit)
    raw = [LineString(pts[[a, b]]) for a, b in adj]
    before = audit(raw, unit)
    pts = optimize(pts, adj, width, height, n, unit, target, ALIGNED, NET)

    links = defaultdict(list)
    active = []
    edges = []
    lines = []
    for j, ((a, b), owners) in enumerate(adj.items()):
        xy = pts[[a, b]]
        for i in owners:
            links[i].append(j)
        if len(owners) == 2:
            active.append(j)
            xy = bend(*xy, profile, rng, unit)
        edges.append(dict(nodes=[a, b], owners=owners, points=xy.tolist()))
        lines.append(LineString(xy))

    length = lambda j: lines[j].length
    rank = sorted(active, key=lambda j: -min(360, length(j)) * rng.uniform(.56, 1.4))
    two = set(rank[:round(profile["both_sides"] * len(rank))])
    variants = {}
    for j in rank:
        variants[j] = options(edges[j], profile, rng, j in two)
        a, b = pts[edges[j]["nodes"]]
        variants[j].append(flowing(a, b, profile, rng))

    def penalty(i):
        return score([lines[j] for j in links[i]], NET)

    for order in (rank, rank[::-1]):
        for j in order:
            if time.monotonic() - start > budget:
                raise TimeoutError("shape budget")
            a, b = edges[j]["owners"]
            scores = []
            for k, xy in enumerate(variants[j]):
                lines[j] = LineString(xy)
                flow = {"A": 2., "B": 1.2, "C": .35, "D": -.4, "E": -.2}[style]
                pref = [0, .03, 2.4 if j in two else .8, 1.8, 7 + length(j) / 40, flow][k]
                scores.append(penalty(a) + penalty(b) + pref)
            chosen = int(np.argmin(scores))
            lines[j] = LineString(variants[j][chosen])
            edges[j].update(points=list(lines[j].coords), profile=chosen)

    # The allocation loop picks one seam shape at a time, so a later seam can
    # undo an earlier choice and leave a stone with more than eight edges.
    # This pass re-selects the seams of the offending stones.
    repaired = repair_edge_overflow(edges, profile, seed)
    # A stone that owns more than eight edges owns real edges: no seam
    # shape removes them. Such a stone is also a large stone, and a large
    # stone has room for two, so it is cut in two instead. The cut is only
    # kept when both halves pass the full gate set.
    edges, splits = split_overflow_stones(edges, unit=unit)
    stone_count = len({o for e in edges for o in e["owners"]})
    data = dict(width=width, height=height, stones=stone_count, seed=seed, style=style,
                style_sha=profile["sha256"], edges=edges,
                edge_overflow_repair=repaired, stone_split=splits)
    save(folder / "geometry.json", data)
    export(folder, data)
    paths = read(folder, data)
    construction = export_construction_dxf(folder, data, paths)
    after = audit(paths, unit)
    preview(folder, data, paths)
    report = dict(style=style, seed=seed, unit=unit, width_mm=width,
                  height_mm=height, stones=stone_count, before=before, after=after,
                  diagnostic_only=True, visual_accepted=False,
                  production_released=False)
    try:
        report.update(inspect(data, paths))
        report["local_pass"] = bool(after["ok"] and not report["failures"]
                                    and not report["net_blocked"])
    except (ValueError, AssertionError) as exc:
        report.update(local_pass=False, error=repr(exc))
    report["construction_dxf"] = str(construction)
    report["seconds"] = time.monotonic() - start
    save(folder / "report.json", report)
    return report


def export_construction_dxf(folder, data, paths, label_height=80.0):
    """Write the paving DXF in the contractual layer and colour form.

    The boundary is a closed polyline on 0A-景观主线 in colour 4, every
    internal shared seam is a single open polyline on OF-填充 in colour 251,
    and the stone numbers are text on 0F-铺装编号 in colour 7. Internal seams
    are written once, shared by the two stones they separate, so there is no
    duplicated or doubled seam in the file.
    """
    import ezdxf
    from shapely.geometry import Polygon
    from shapely.ops import polygonize_full
    from shapely import union_all

    doc = ezdxf.new("R2018")
    doc.units = 4
    for name, color in LAYER_COLORS.items():
        if name in doc.layers:
            doc.layers.get(name).dxf.color = color
        else:
            doc.layers.new(name, dxfattribs={"color": color})
    msp = doc.modelspace()

    # The outline is written as closed rings: the contractual form of
    # 0A-景观主线 is a closed polyline, so the boundary edges are chained
    # into their loops instead of being written edge by edge.
    for ring in _boundary_rings(data):
        msp.add_lwpolyline(ring, close=True,
                           dxfattribs={"layer": LAYER_OUTLINE})
    for e in data["edges"]:
        if len(e["owners"]) == 2:
            msp.add_lwpolyline(e["points"], close=False,
                               dxfattribs={"layer": LAYER_FILL})

    # Stone faces and their construction numbers.
    groups = {}
    for e in data["edges"]:
        for o in e["owners"]:
            groups.setdefault(o, []).append(LineString(e["points"]))
    polys, _, _, _ = polygonize_full(union_all(paths))
    faces = [p for p in polys.geoms
             if p.area > 0 and 0 <= p.centroid.x <= data["width"]
             and 0 <= p.centroid.y <= data["height"]]
    ordered = sorted(range(len(data["edges"])),
                     key=lambda i: (data["edges"][i]["owners"][0],))
    labels = {}
    for index, (owner, lines) in enumerate(sorted(groups.items())):
        face = None
        for poly in faces:
            if poly.covers(LineString(lines[0]).centroid):
                face = poly
                break
        if face is None:
            continue
        labels[owner] = face
    # Number the stones by grade, in a stable spatial order.
    from collections import Counter
    counts = Counter()
    ordered_faces = sorted(labels.items(),
                           key=lambda kv: (kv[1].centroid.y, kv[1].centroid.x))
    for owner, face in ordered_faces:
        grade = _grade_of(face)
        # The construction number is the grade letter and a two digit
        # counter, matching the numbering the recovered candidate writes.
        letter = grade.split(".")[-1] if "." in grade else grade
        counts[letter] += 1
        label = f"{letter}{counts[letter]:02d}"
        msp.add_text(label, height=label_height,
                     dxfattribs={"layer": LAYER_LABEL}
                     ).set_placement((face.centroid.x, face.centroid.y))
    path = folder / "construction.dxf"
    doc.saveas(path)
    return path


def _boundary_rings(data):
    """Chain the source-bound edges into closed boundary rings."""
    from collections import defaultdict

    def key(p):
        return (round(p[0], 6), round(p[1], 6))

    adjacency = defaultdict(list)
    points = {}
    for e in data["edges"]:
        if len(e["owners"]) != 1:
            continue
        a, b = e["points"][0], e["points"][-1]
        ka, kb = key(a), key(b)
        points[ka] = a
        points[kb] = b
        adjacency[ka].append(kb)
        adjacency[kb].append(ka)
    rings = []
    seen = set()
    for start in list(adjacency):
        if start in seen:
            continue
        ring = [start]
        seen.add(start)
        current = start
        while True:
            nxt = None
            for candidate in adjacency[current]:
                if candidate not in seen:
                    nxt = candidate
                    break
            if nxt is None:
                break
            seen.add(nxt)
            ring.append(nxt)
            current = nxt
        if len(ring) < 3:
            continue
        rings.append([points[k] for k in ring] + [points[ring[0]]])
    return rings


def _grade_of(face):
    """Construction grade letter of a stone face."""
    from field_sample import GRADER
    try:
        result = GRADER.classify("x", face)
        return str(result.grade) if result.grade else "U"
    except Exception:
        return "U"


def repair_edge_overflow(edges, profile, seed, budget=60.0, sweeps=3):
    """Re-select the seam shapes of the stones that still exceed 8 edges.

    The allocation loop picks the best shape for one seam at a time. A later
    seam can undo that choice, so a stone can be left with more than eight
    effective edges even though every single decision looked locally best.
    This pass re-scores the seams of the offending stones with the engine's
    own score and keeps the combination that brings the stone back inside
    the edge band.
    """
    from shapely.geometry import LineString
    from ring_edges import count
    from field_sample import GRADER

    def owners_of(j):
        return edges[j]["owners"]

    def lines_for(stone_id, override=None):
        return [LineString(override[1] if override and k == override[0]
                            else edges[k]["points"])
                for k in range(len(edges)) if stone_id in owners_of(k)]

    def offending():
        """Stones above the edge ceiling, measured on the whole layout.

        A single stone cannot be polygonised on its own: its edges only close
        when the neighbours are present. The faces are therefore built from
        the whole layout and then grouped by owner.
        """
        from shapely.ops import polygonize_full
        from shapely import union_all
        all_lines = [LineString(e["points"]) for e in edges]
        polys, _, _, _ = polygonize_full(union_all(all_lines))
        bad = set()
        for sid in {o for e in edges for o in e["owners"]}:
            own = [LineString(e["points"]) for e in edges if sid in e["owners"]]
            try:
                face = _face_of(own)
            except Exception:
                face = None
            if face is None:
                continue
            edges_n = count(face)
            graded = GRADER.classify("x", face).measure.effective_edge_count
            if max(edges_n, graded) > 8:
                bad.add(sid)
        return bad

    def _face_of(lines):
        """Rebuild one stone face from its own edges.

        The edges are polygonised directly: unioning them first would weld
        the open seam network into one body and the single stone would no
        longer polygonise on its own.
        """
        from shapely.ops import polygonize_full
        polys, _, _, _ = polygonize_full(lines)
        if len(polys.geoms) != 1:
            return None
        return polys.geoms[0]

    start = time.monotonic()
    repaired = []
    for sweep in range(sweeps):
        bad = offending()
        if not bad:
            break
        progress = False
        for j, e in enumerate(edges):
            if len(e["owners"]) != 2:
                continue
            if not (set(e["owners"]) & bad):
                continue
            if time.monotonic() - start > budget:
                return repaired
            # Both stones that share the seam are scored: the offending one
            # may be either side, and a shape that only helps the other side
            # must not be taken.
            owners = e["owners"]
            best_pts = e["points"]
            best_value = sum(_score_of(lines_for(o, (j, best_pts))) for o in owners)
            best_over = _overflow(lines_for(o, (j, best_pts)) for o in owners)
            for candidate in _variants_for(e, profile, seed, j):
                value = sum(_score_of(lines_for(o, (j, candidate))) for o in owners)
                over = _overflow(lines_for(o, (j, candidate)) for o in owners)
                # A candidate that brings the offending stone back inside the
                # edge band always wins; among equals the engine's own score
                # decides.
                if (over < best_over or (over == best_over
                                         and value < best_value - 1e-9)):
                    best_value, best_pts, best_over = value, candidate, over
            if best_pts is not e["points"]:
                edges[j] = dict(e, points=best_pts)
                repaired.append({"sweep": sweep, "seam": j,
                                 "score": round(float(best_value), 4)})
                progress = True
        if not progress:
            break
    return repaired


def _overflow(line_groups):
    """Total number of edges above the ceiling across the given stone edges.

    Each group is the edge list of one stone. The stone is rebuilt from its
    own edges and measured; a group that cannot be rebuilt counts as fully
    over the ceiling so a broken candidate is never preferred.
    """
    from shapely.ops import polygonize_full
    from ring_edges import count
    from field_sample import GRADER
    total = 0
    for lines in line_groups:
        try:
            polys, _, _, _ = polygonize_full(lines)
        except Exception:
            total += 99
            continue
        if len(polys.geoms) != 1:
            total += 99
            continue
        face = polys.geoms[0]
        edges_n = count(face)
        graded = GRADER.classify("x", face).measure.effective_edge_count
        total += max(0, edges_n - 8) + max(0, graded - 8)
    return total


def _score_of(lines, override=None):
    from pair import score
    return score(lines, NET)


def _variants_for(edge, profile, seed, index):
    """Seam shape variants from the engine's own library."""
    from field_joint import options
    rng = np.random.default_rng(seed + index)
    return [np.asarray(v).tolist() for v in options(
        {"points": edge["points"]}, profile, rng,
        rng.random() < profile["both_sides"])]


SEED_RECOVERY = (1, -1, 2, -2, 6, -6, 7, -7, 3, -3, 4, -4, 5, -5)


def recover(style, seed, folder, w, h, n, budget, stones=None, shape=None):
    """Retry nearby seeds only after the requested seed fails a hard gate.

    Every attempt calls the same locked engine functions on the same field.
    No threshold, style profile, source boundary or grading rule changes.
    The report records the requested seed, the seed that passed and every
    attempt, so a recovered run stays auditable.
    """
    attempts = []
    last = None
    for candidate in [seed, *[seed + d for d in SEED_RECOVERY]]:
        dest = folder.parent / (folder.name + '.attempt-' + str(candidate))
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        try:
            report = generate(style, candidate, dest, w, h, n, budget)
            passed = bool(report.get("local_pass"))
        except Exception as exc:
            report = None
            passed = False
            last = repr(exc)
        attempts.append({"seed": candidate, "pass": passed})
        if passed:
            for item in dest.iterdir():
                shutil.copy2(item, folder / item.name)
            for name in ("geometry.json", "report.json"):
                path = folder / name
                data = json.loads(path.read_text(encoding="utf-8"))
                data["requested_seed"] = seed
                data["effective_seed"] = candidate
                data["seed_attempts"] = attempts
                path.write_text(json.dumps(data, indent=2, ensure_ascii=False)
                                + "\n", encoding="utf-8")
                if name == "report.json":
                    report = data
            shutil.rmtree(dest, ignore_errors=True)
            return report
        if report is not None:
            last = str(report.get("failures") or report.get("error") or "gate failure")
        keep = dest / "report.json"
        if keep.exists():
            data = json.loads(keep.read_text(encoding="utf-8"))
            data["requested_seed"] = seed
            data["effective_seed"] = candidate
            data["seed_attempts"] = list(attempts)
            keep.write_text(json.dumps(data, indent=2, ensure_ascii=False)
                            + "\n", encoding="utf-8")
            for item in dest.iterdir():
                shutil.copy2(item, folder / item.name)
        shutil.rmtree(dest, ignore_errors=True)
    (folder / "failure.txt").write_text(
        "seed recovery failed: " + repr(attempts) + ("\n" + last if last else ""),
        encoding="utf-8")
    return {"local_pass": False, "seed": seed, "seed_attempts": attempts,
            "error": last, "failures": {}}


def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("style", choices=list(CASES))
    p.add_argument("seed", type=int)
    p.add_argument("side_mm", type=int)
    p.add_argument("folder", type=Path)
    p.add_argument("--stones", type=int, default=None)
    p.add_argument("--budget", type=float, default=82.0)
    p.add_argument("--shape", choices=("square", "aspect"), default="aspect")
    a = p.parse_args()
    w, h, n = large_case(a.style, a.side_mm, a.stones, a.shape)
    a.folder.mkdir(parents=True, exist_ok=False)
    report = recover(a.style, a.seed, a.folder, w, h, n, a.budget,
                     a.stones, a.shape)
    print(json.dumps({k: v for k, v in report.items()
                      if k not in ("before", "after", "edges")},
                     ensure_ascii=False, default=str)[:1200])
    raise SystemExit(0 if report.get("local_pass") else 2)


if __name__ == "__main__":
    main()
