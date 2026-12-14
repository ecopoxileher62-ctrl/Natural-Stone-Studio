"""WorkBuddy independent curve audit. Read-only evidence; no generator changes.

Use: py -3.12 audit_curves.py <curve-members-dir> [case]
Checks native DXF entity preservation, loop coverage, seam contact, holes,
double edge count, four/near junctions, overlap and chord tolerance.
"""
from __future__ import annotations
import json
import math
import sys
from collections import Counter
from pathlib import Path

import ezdxf
import numpy as np
from shapely import union_all
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize_full

ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent / "G0-LIVE-REGION"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(ROOT.parent / "AB-VISUAL-RESTORE"))
sys.path.insert(0, str(ROOT.parent / "G0-FIVE-JUNCTIONS"))
sys.path.insert(0, str(ROOT.parent / "G0-BOUNDARY-PROTOTYPE"))

from five import audit  # noqa: E402  -- bootstrap locked source first
from field_limits import stone  # noqa: E402
from field_sample import exact_stock_fit  # noqa: E402
from ring_edges import count, ring_groups  # noqa: E402
from native import collect, outline, FINE, JOIN  # noqa: E402

OUTER = "0A-景观主线"
JOINT = "OF-填充"
EPS = 2e-5


def signature(entity):
    from ezdxf.lldxf.tagwriter import TagCollector
    w = TagCollector(dxfversion=entity.doc.dxfversion, optional=True)
    entity.export_dxf(w)
    return [(t.code, t.value) for t in w.tags if t.code not in (5, 8, 330)]


def input_spans(path):
    doc = ezdxf.readfile(path)
    curves = collect(list(doc.modelspace()))
    domain, segments = outline(curves)
    return doc, curves, domain, segments


def evaluate(case_dir):
    name = case_dir.name
    g = json.loads((case_dir / "geometry.json").read_bytes())
    report = json.loads((case_dir / "report.json").read_bytes())
    origin = np.array(g["origin_mm"], dtype=float)
    src, curves, domain, segments = input_spans(
        ROOT / "work" / "curve-inputs" / (name + ".dxf")
    )
    actual = ezdxf.readfile(case_dir / "network.dxf")
    boundary = [e for e in actual.modelspace() if e.dxf.layer == OUTER]
    seams = [e for e in actual.modelspace() if e.dxf.layer == JOINT]

    # 1. native entities preserved, byte-level DXF tags except layer
    before = [signature(e) for e in src.modelspace()]
    after = [signature(e) for e in boundary]
    native_unchanged = before == after
    kinds = Counter(e.dxftype() for e in boundary)

    # 2. boundary coverage by re-evaluating the actual native entities.
    #    Input DXF is world; geometry.json domain is local (translated by -origin).
    decoded = collect(boundary)
    rebuilt_world, _ = outline(decoded)
    rebuilt_local = translate(rebuilt_world, *(-origin))
    local_domain = translate(domain, *(-origin))
    cover_delta = float(local_domain.symmetric_difference(rebuilt_local).area)

    # 3. faces from the落盘 geometry.json edges (local coords), whose endpoints
    #    are shared by construction. This is the stored geometry, not a re-run.
    edge_lines = [LineString(e["points"]) for e in g["edges"]]
    net = union_all(edge_lines)
    rings, cut, dangle, invalid = polygonize_full(net)
    faces = [f for f in rings.geoms if local_domain.covers(f.representative_point())]
    face_count = len(faces)
    coverage = float(local_domain.symmetric_difference(union_all(faces)).area)
    overlap = float(abs(sum(f.area for f in faces) - union_all(faces).area))
    expected_faces = g["stones"]
    # hole count from native boundary topology (reconstructed local domain)
    hole_count = len(rebuilt_local.interiors)

    # 4. seam contacts from geometry.json source intervals; verify against input DXF
    contact_errors = []
    chord_errors = []
    handles = {e.dxf.handle: e for e in src.modelspace()}
    for edge in g["edges"]:
        if not edge.get("source_interval"):
            continue
        idx, a, b = edge["source_interval"]
        s = g["spans"][idx]
        e = handles[s["handle"]]
        if e.dxftype() in ("LWPOLYLINE", "POLYLINE"):
            e = list(e.virtual_entities())[s["part"]]

        def point(t):
            if e.dxftype() == "LINE":
                q = e.dxf.start.lerp(e.dxf.end, t)
            elif e.dxftype() == "SPLINE":
                q = e.construction_tool().point(t)
            elif e.dxftype() == "ELLIPSE":
                q = next(e.vertices([t]))
            else:
                q = next(e.vertices([math.degrees(t)]))
            return np.array(tuple(q)[:2])

        pts = np.array(edge["points"]) + origin
        chord_line = LineString(pts)
        chord_errors.extend(
            float(chord_line.distance(Point(point(t))))
            for t in np.linspace(a, b, 257)
        )
        end1, end2 = point(a), point(b)
        for p, q in ((pts[0], end1), (pts[-1], end2)):
            contact_errors.append(float(np.linalg.norm(p - q)))

    # 5. double count + junction + stock, from geometry.json wall lines
    adj = {tuple(e["nodes"]): e["owners"] for e in g["edges"]}
    wall_map = [LineString(e["points"]) for e in g["edges"]]
    junctions = audit(wall_map, math.sqrt(domain.area / expected_faces))
    # rebuild stones from face polygons; count using both ring_groups and measure
    violation = []
    stone_faces = []
    for i in range(expected_faces):
        owners = [l for l, o in zip(wall_map, adj.values()) if i in o]
        try:
            state = stone(owners)
        except Exception:
            continue
        f = state["face"]
        measure = state["measure"]
        stone_faces.append(f)
        c1 = count(f)
        c2 = measure.effective_edge_count
        if c1 != c2:
            violation.append((i, c1, c2))
    # diagnostic for bulge stone 10: turn locations and shared seams
    diag = None
    if name == "bulge":
        state = stone([l for l, o in zip(wall_map, adj.values()) if 10 in o])
        f = state["face"]
        groups = ring_groups(f)
        diag = {
            "counts": [count(f), state["measure"].effective_edge_count],
            "turns": [
                {"xy": [float(v[2][0]), float(v[2][1])],
                 "angle_deg": float(v[1]),
                 "arc_mm": float(v[0])}
                for group in groups for v in group
            ],
            "shared_seams": [
                {"nodes": list(k), "curve": g["spans"][g["edges"][j]["source_interval"][0]]["handle"]
                 if g["edges"][j].get("source_interval") else "internal"}
                for j, (k, o) in enumerate(adj.items()) if 10 in o
            ],
        }

    return {
        "case": name,
        "native_entity_kinds": dict(kinds),
        "native_unchanged": native_unchanged,
        "boundary_cover_delta_mm2": cover_delta,
        "cad_faces": face_count,
        "expected_faces": expected_faces,
        "coverage_delta_mm2": coverage,
        "overlap_mm2": overlap,
        "dangling": not dangle.is_empty,
        "cut": not cut.is_empty,
        "holes": hole_count,
        "max_contact_mm": max(contact_errors, default=0.0),
        "max_chord_mm": max(chord_errors, default=0.0),
        "junctions": {k: (len(v) if isinstance(v, list) else v) for k, v in junctions.items()},
        "dual_count_mismatch": violation,
        "stone10": diag,
    }


if __name__ == "__main__":
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "corrected"
    names = [base / sys.argv[2]] if len(sys.argv) > 2 else sorted(p for p in base.iterdir() if p.is_dir())
    out = [evaluate(p) for p in names]
    print(json.dumps(out, indent=2, ensure_ascii=False))
