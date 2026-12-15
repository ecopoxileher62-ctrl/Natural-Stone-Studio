"""Probe which native ELLIPSE contours the locked generator can tile.

The ellipse boundary is sampled into coarse chords whose spacing scales with
sqrt(major axis); dense curved outer boundaries triggered a node collapse in
the optimiser. This sweeps candidate ellipse geometries and reports, for each,
whether partition + optimise + bind succeed and how dense the outer boundary
chords are. Read-only: nothing in the locked generator is modified.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import ezdxf
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "G0-LIVE-REGION"))
sys.path.insert(0, str(ROOT.parent / "AB-VISUAL-RESTORE"))
sys.path.insert(0, str(ROOT.parent / "G0-FIVE-JUNCTIONS"))
sys.path.insert(0, str(ROOT.parent / "G0-BOUNDARY-PROTOTYPE"))

import curve_trial as ct  # noqa: E402
from native import collect, outline, COARSE  # noqa: E402
from shapely.affinity import translate  # noqa: E402

OUT = ROOT / "work" / "curve-inputs"
CASES = ROOT / "work" / "ellipse-probe"


def write_case(name, spec):
    """spec: a (semi major), ratio, and how the arc spans the top edge."""
    a, ratio, mode = spec["a"], spec["ratio"], spec["mode"]
    b = a * ratio
    doc = ezdxf.new("R2013", setup=True)
    doc.units = 4
    msp = doc.modelspace()
    msp.add_line((0, 0), (3000, 0))
    msp.add_line((3000, 0), (3000, 1900))
    msp.add_line((0, 0), (0, 1900))
    if mode == "full":
        # endpoints (0,1900) and (3000,1900): t from pi to 2pi
        msp.add_ellipse((1500, 1900), major_axis=(a, 0.0), ratio=ratio,
                        start_param=math.pi, end_param=2 * math.pi)
    elif mode == "out":
        # Convex outward bulge, same topology as arc.dxf: endpoints
        # (3000,1900) and (0,1900), belly above the top edge.
        msp.add_ellipse((1500, 1900), major_axis=(a, 0.0), ratio=ratio,
                        start_param=0.0, end_param=math.pi)
    elif mode == "corner":
        # Ellipse arc rounds the top-right corner: line arrives at (3000,1900)
        # and the ellipse continues down the right edge to (3000,1200).
        cx, cy = 3000.0, 1900.0
        msp.add_line((0, 0), (3000, 0))
        msp.add_line((0, 0), (0, 1900))
        msp.add_ellipse((cx, cy), major_axis=(a, 0.0), ratio=ratio,
                        start_param=0.0, end_param=math.pi / 2 * spec["sweep"])
        # arc symmetric about the ellipse bottom, spanning the top edge:
        # endpoints (cx +- a sin d, cy - b cos d), belly at (cx, cy - b)
        half = spec["half"]
        delta = math.asin(min(1.0, half / a))
        cx = 1500.0
        cy = 1900.0 + b * (1 - math.cos(delta))
        msp.add_ellipse((cx, cy), major_axis=(a, 0.0), ratio=ratio,
                        start_param=1.5 * math.pi - delta,
                        end_param=1.5 * math.pi + delta)
    path = CASES / f"{name}.dxf"
    doc.saveas(path)
    return path


def probe(name, spec):
    path = write_case(name, spec)
    out = {"name": name, "spec": spec}
    try:
        doc = ezdxf.readfile(path)
        curves = collect(list(doc.modelspace()))
        original, segments = outline(curves)
        origin = np.array(original.bounds[:2])
        domain = translate(original, *-origin)
        w, h = domain.bounds[2:]
        profile = json.loads((ct.LOCKED / "profiles.json").read_bytes())["A"]
        start = time.monotonic()
        pts, adj, areas, unit, route = ct.partition(domain, 38, 43, profile, start + 38)
        out["partition_s"] = round(time.monotonic() - start, 3)
        pts = ct.optimize(pts, adj, w, h, 38, unit, areas / unit ** 2,
                          ct.ALIGNED, (1170.0, 570.0), domain)
        out["optimize_s"] = round(time.monotonic() - start, 3)
        ct.bind(pts, adj, segments, origin)
        out["bind"] = "ok"
        # boundary chord density of the ellipse span only
        for c in curves:
            if c.handle is None:
                continue
        out["segments"] = len(segments)
        out["span_samples"] = [len(c.samples(c.lo, c.hi, COARSE))
                               for c in curves]
        out["status"] = "pass"
    except Exception as exc:
        out["bind"] = "fail"
        out["status"] = "fail"
        out["error"] = repr(exc)[:200]
    return out


def main():
    CASES.mkdir(parents=True, exist_ok=True)
    specs = [
        ("e_full_a1500", {"a": 1500.0, "ratio": 260 / 1500, "mode": "full"}),
        ("e_out_a1500", {"a": 1500.0, "ratio": 260 / 1500, "mode": "out"}),
        ("e_out_a3000", {"a": 3000.0, "ratio": 142 / 3000, "mode": "out"}),
        ("e_out_a6000", {"a": 6000.0, "ratio": 71 / 6000, "mode": "out"}),
        ("e_out_a1500_wide", {"a": 1500.0, "ratio": 400 / 1500, "mode": "out"}),
    ]
    rows = []
    for name, spec in specs:
        row = probe(name, spec)
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    (ROOT / "solve" / "ellipse_probe.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
