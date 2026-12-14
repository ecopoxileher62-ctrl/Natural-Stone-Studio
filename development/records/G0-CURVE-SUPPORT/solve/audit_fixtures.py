"""Independent audit of the R5/R6 regression fixtures.

Re-derives every gate from the written DXF and geometry.json instead of
trusting the generator report: native entity byte-identity against the source
fixture, boundary coverage, face count and closure, overlap, holes, seam
contact, chord error, dual edge counts, four/near junctions and net fit.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import ezdxf
import numpy as np
from shapely import union_all
from shapely.affinity import translate
from shapely.geometry import LineString
from shapely.ops import polygonize_full

from probe_shift import ROOT, collect, count, exact_stock_fit, stone  # noqa: E402
from five import audit  # noqa: E402
from native import outline, FINE  # noqa: E402

OUTER = "0A-景观主线"
JOINT = "OF-填充"


def signature(entity):
    from ezdxf.lldxf.tagwriter import TagCollector
    w = TagCollector(dxfversion=entity.doc.dxfversion, optional=True)
    entity.export_dxf(w)
    return [(t.code, t.value) for t in w.tags if t.code not in (5, 8, 330)]


def audit_case(name, case_dir, input_dxf):
    g = json.loads((case_dir / "geometry.json").read_bytes())
    origin = np.asarray(g["origin_mm"], dtype=float)
    area = g["width"] * g["height"]
    n = g["stones"]

    src = ezdxf.readfile(input_dxf)
    actual = ezdxf.readfile(case_dir / "network.dxf")
    boundary = [e for e in actual.modelspace() if e.dxf.layer == OUTER]
    seams = [e for e in actual.modelspace() if e.dxf.layer == JOINT]

    # 1. native entities preserved byte-wise against the source fixture
    native_ok = [signature(e) for e in src.modelspace()] == [signature(e) for e in boundary]

    # 2. boundary coverage: rebuild the domain from the native boundary
    #    entities only (the OF-填充 seam layer is not part of the contour)
    bcurves = collect(boundary)
    rebuilt_world, _ = outline(bcurves)
    rebuilt_local = translate(rebuilt_world, *(-origin))
    domain_world, _ = outline(collect(list(src.modelspace())))
    local_domain = translate(domain_world, *(-origin))
    cover_delta = float(local_domain.symmetric_difference(rebuilt_local).area)

    # 3. faces from the stored geometry (shared endpoints by construction)
    lines = [LineString(e["points"]) for e in g["edges"]]
    net = union_all(lines)
    rings, cut, dangle, invalid = polygonize_full(net)
    faces = [f for f in rings.geoms if local_domain.covers(f.representative_point())]
    coverage = float(local_domain.symmetric_difference(union_all(faces)).area)
    overlap = float(abs(sum(f.area for f in faces) - union_all(faces).area))
    holes = int(sum(len(f.interiors) for f in faces))

    # 3b. junction gate on the same world geometry the generator checks.
    #     The generator audits the stored boundary walls and seams as they are
    #     written, not a re-sampling of the source spans: re-sampling shifts
    #     wall vertices by ~1e-3 mm and changes the near-junction verdict.
    world_lines = [LineString([np.asarray(p) for p in e["points"]])
                   for e in g["edges"]]

    # 4. dual edge counts, grading, net fit
    own = defaultdict(list)
    for e in g["edges"]:
        for o in e["owners"]:
            own[o].append(LineString(e["points"]))
    violations = []
    counts = {}
    for i in range(n):
        s = stone(own[i])
        c1 = count(s["face"])
        c2 = s["measure"].effective_edge_count
        counts[i] = (c1, c2)
        fit = exact_stock_fit(list(s["face"].exterior.coords)[:-1],
                              *g["net_mm"], tolerance=0)
        if s["hard"] or not fit.fits:
            violations.append({"id": i, "edges": [c1, c2],
                               "width": round(s["measure"].effective_width_mm, 2),
                               "aspect": round(s["measure"].aspect_ratio, 3),
                               "stock": bool(fit.fits)})

    # 5. seam contact: incident edge endpoints of every node coincide
    inc = defaultdict(list)
    for i, e in enumerate(g["edges"]):
        pts = e["points"]
        inc[e["nodes"][0]].append(np.asarray(pts[0], dtype=float))
        inc[e["nodes"][1]].append(np.asarray(pts[-1], dtype=float))
    contact = 0.0
    for node, items in inc.items():
        for p in items:
            contact = max(contact, float(np.linalg.norm(p - items[0])))

    # 6. chord error of source-bound edges against the native curve
    src_curves = collect(list(src.modelspace()))
    chord = 0.0
    for e in g["edges"]:
        ref = e.get("source_interval")
        if not ref:
            continue
        span = src_curves[ref[0]]
        ts = span.samples(ref[1], ref[2], FINE)
        dense = [np.asarray(span.at(t)) - origin for t in ts]
        pts = [np.asarray(p) for p in e["points"]]
        step = max(1, (len(dense) - 1) // (len(pts) - 1))
        for k, p in enumerate(pts):
            chord = max(chord, float(np.linalg.norm(
                p - dense[min(k * step, len(dense) - 1)])))

    # 7. junctions. The gate is expressed in units of
    #    sqrt(domain_area / stone_count) where domain_area is the real
    #    outlined region, not the width*height bounding box: a curved or
    #    holed domain differs from its bounding box by a wide margin and the
    #    wrong scale flips the near-junction verdict.
    domain_area = float(local_domain.area)
    unit = math.sqrt(domain_area / n)
    junc = audit(world_lines, unit)

    report = {
        "case": name,
        "native_entity_identical": bool(native_ok),
        "native_entity_count": len(boundary),
        "boundary_cover_delta_mm2": cover_delta,
        "cad_faces": len(faces), "expected_faces": n,
        "coverage_delta_mm2": coverage,
        "overlap_mm2": overlap,
        "holes": holes,
        "dangling": not dangle.is_empty,
        "cut": not cut.is_empty,
        "seam_contact_mm": contact,
        "chord_mm": chord,
        "dual_count_over8": sorted(i for i, v in counts.items() if max(v) > 8),
        "dual_count_mismatch": sorted(i for i, v in counts.items() if v[0] != v[1]),
        "violations": violations,
        "junctions_ok": bool(junc["ok"]),
        "four": len(junc.get("four", [])),
        "near": len(junc.get("near", [])),
        "intersections": len(junc.get("intersections", [])),
        "minimum_spacing": junc.get("minimum_spacing"),
        "seam_entities": len(seams),
    }
    report["pass"] = bool(
        native_ok and cover_delta < 1e-5 and len(faces) == n
        and overlap < 1e-5 and not dangle.is_empty is False
        and cut.is_empty and contact <= 1e-6 and chord <= 0.01
        and not violations and junc["ok"]
        and not junc.get("four") and not junc.get("near")
        and not junc.get("intersections")
    )
    return report


def main():
    base = ROOT / "work"
    cases = [
        ("ellipse", base / "fixtures" / "ellipse", base / "curve-inputs" / "ellipse.dxf"),
        ("concave_hole", base / "fixtures" / "concave_hole", base / "curve-inputs" / "concave_hole.dxf"),
    ]
    out = []
    for name, case_dir, input_dxf in cases:
        report = audit_case(name, case_dir, input_dxf)
        out.append(report)
        print(json.dumps(report, ensure_ascii=False), flush=True)
    (ROOT / "solve" / "fixture_audit.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
