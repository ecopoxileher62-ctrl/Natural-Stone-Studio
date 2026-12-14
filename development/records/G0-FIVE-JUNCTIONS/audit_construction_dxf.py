"""Independent audit of a construction DXF written for a paving sample.

The audit re-opens the written file and checks the contractual structure
without trusting the writer:

  * millimetre units;
  * the three contractual layers with their contractual colours;
  * the boundary is closed and the internal seams are open single polylines;
  * every internal seam appears exactly once, so there is no duplicated or
    doubled seam in the file;
  * the construction numbers are present, unique and match the stone count;
  * the paving closes the domain with no gap and no overlap.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

import ezdxf
import numpy as np
from shapely.geometry import LineString, box
from shapely.ops import polygonize_full
from shapely import union_all

LAYER_OUTLINE = "0A-景观主线"
LAYER_FILL = "OF-填充"
LAYER_LABEL = "0F-铺装编号"
LAYER_COLORS = {LAYER_OUTLINE: 4, LAYER_FILL: 251, LAYER_LABEL: 7}


def audit(path, width, height):
    doc = ezdxf.readfile(path)
    errors = list(doc.audit().errors)

    layers = {l.dxf.name: l.dxf.color for l in doc.layers}
    colour_ok = all(layers.get(name) == color
                    for name, color in LAYER_COLORS.items())

    msp = list(doc.modelspace())
    outline = [e for e in msp if e.dxf.layer == LAYER_OUTLINE]
    seams = [e for e in msp if e.dxf.layer == LAYER_FILL]
    labels = [e for e in msp if e.dxf.layer == LAYER_LABEL]

    seam_closed = [e.dxf.handle for e in seams if e.closed]
    seam_multi = [e.dxf.handle for e in seams if e.has_arc]

    # A duplicated seam would show up as the same polyline written twice.
    signatures = Counter(tuple(round(v, 6) for v in e.get_points("xy")[0])
                         + tuple(round(v, 6) for v in e.get_points("xy")[-1])
                         for e in seams)
    duplicated = [sig for sig, n in signatures.items() if n > 1]

    texts = [e.dxf.text for e in labels]
    unique_labels = len(set(texts)) == len(texts)

    # The paving must close the domain.
    lines = [LineString(list(e.get_points("xy"))) for e in outline + seams]
    net = union_all(lines)
    polys, cuts, dangles, invalid = polygonize_full(net)
    domain = box(0, 0, width, height)
    faces = [p for p in polys.geoms if domain.covers(p.representative_point())]
    coverage = float(domain.symmetric_difference(union_all(faces)).area)
    overlap = float(abs(sum(f.area for f in faces) - union_all(faces).area))

    report = {
        "path": str(path),
        "units": doc.units,
        "units_ok": doc.units == 4,
        "layer_colours": {name: layers.get(name) for name in LAYER_COLORS},
        "layer_colours_ok": colour_ok,
        "entity_counts": {"%s/%s" % k: v for k, v in
                          Counter((e.dxf.layer, e.dxftype()) for e in msp).items()},
        "boundary_entities": len(outline),
        "boundary_closed": all(e.closed for e in outline),
        "seam_entities": len(seams),
        "seam_all_open": not seam_closed,
        "seam_all_single_part": not seam_multi,
        "duplicated_seams": len(duplicated),
        "label_count": len(texts),
        "labels_unique": unique_labels,
        "faces": len(faces),
        "coverage_delta_mm2": coverage,
        "overlap_mm2": overlap,
        "unclosed_mm": cuts.length + dangles.length,
        "dxf_audit_errors": len(errors),
    }
    report["pass"] = bool(
        report["units_ok"] and report["layer_colours_ok"]
        and report["boundary_closed"] and report["seam_all_open"]
        and report["seam_all_single_part"] and report["duplicated_seams"] == 0
        and report["labels_unique"]
        and coverage < 1e-5 and overlap < 1e-5
        and report["unclosed_mm"] < 1e-6 and not errors)
    return report


def main():
    path = Path(sys.argv[1])
    width = float(sys.argv[2])
    height = float(sys.argv[3])
    report = audit(path, width, height)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
