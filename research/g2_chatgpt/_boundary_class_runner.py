"""Run one boundary-class case on the frozen G0 native curve engine.

This is the child process of ``boundary_class_matrix.run_boundary_class_case``.
It must stay in a fresh interpreter: importing the locked style bootstrap
twice in one process is not supported by the frozen G0 sources.

The frozen engine has two domain-aware routes:

* ``regions.generate`` -- works on a polygon domain and requires every
  boundary ring vertex to be a wall contact, so it only accepts rings
  whose vertices the layout happens to touch.
* ``curve_trial.generate`` -- binds boundary contacts to the source
  curve parameter domain, which is the route the frozen G0 four-fixture
  diagnostic matrix (G2-12) used and the route that supports curved and
  finely sampled boundaries.

This runner drives the second route. The frozen entry point hardcodes the
small-sample execution deadlines (38 s partition / 80 s allocate); those
are execution timeouts, not geometry parameters, so the runner calls the
same frozen functions with an explicit budget instead of editing the
frozen file. Geometry, style profile, tolerance policy and hard gates
are unchanged.

Usage:
    python _boundary_class_runner.py <source.dxf> <style> <seed> <count> <out> --budget <seconds>
"""
from __future__ import annotations

from pathlib import Path
import argparse
import json
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
G0 = ROOT / "development" / "records" / "G0-LIVE-REGION"
FIVE = ROOT / "development" / "records" / "G0-FIVE-JUNCTIONS"

sys.path.insert(0, str(FIVE))
sys.path.insert(0, str(G0))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("style")
    parser.add_argument("seed", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("out", type=Path)
    parser.add_argument("--budget", type=float, default=900.0)
    args = parser.parse_args()

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()

    try:
        import numpy as np
        import curve_trial
        from curve_trial import (
            allocate, bind, joint_selection, partition, project, save,
            separate, write_read,
        )
        from regions import ALIGNED, check, readback
        from shapely.geometry import LineString

        # The frozen net is the accepted diagnostic net of the frozen G0
        # route; it is not changed per boundary class.
        net = (1170.0, 570.0)

        import ezdxf
        from native import collect, outline, source_entities

        document = ezdxf.readfile(args.source)
        if document.units != 4:
            raise ValueError("Expected millimetres")
        curves = collect(document.modelspace())
        original, segments = outline(curves)
        origin = np.array(original.bounds[:2])
        from shapely.affinity import translate
        domain = translate(original, *-origin)
        w, h = domain.bounds[2:]

        from hashlib import sha256
        import json as _json
        profile_path = curve_trial.LOCKED / "profiles.json"
        raw = profile_path.read_bytes()
        baseline = _json.loads((curve_trial.LOCKED / "lock.json").read_bytes())
        expected = baseline["files"]["development/records/G0-FIVE-JUNCTIONS/profiles.json"]
        if sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != expected:
            raise ValueError("Style profile drift")
        profile = _json.loads(raw)[args.style]

        deadline = start + args.budget
        pts, adj, areas, unit, route = partition(
            domain, args.count, args.seed, profile, deadline)
        pts = curve_trial.optimize(
            pts, adj, w, h, args.count, unit, areas / unit ** 2,
            ALIGNED, net, domain)
        refs = bind(pts, adj, segments, origin)
        project(pts, curves, refs, origin)
        separate(pts, adj, curves, refs, origin, unit)
        from contact_layout import distribute_contacts
        distribute_contacts(pts, adj, curves, refs, origin, unit)
        walls, _ = project(pts, curves, refs, origin)
        lines = allocate(pts, adj, args.style, args.seed, profile, unit, net, deadline, walls)

        edges = [dict(nodes=edge, owners=adj[edge], source_interval=refs.get(edge),
                      points=list(line.coords))
                 for edge, line in zip(adj, lines)]
        for edge in edges:
            ref = edge.get("source_interval")
            if ref:
                edge["source_interval"] = [ref[0], ref[1], ref[2]]
                edge["source_direction"] = 1 if ref[2] >= ref[1] else -1
        selection = joint_selection(
            edges, adj, curves, origin, profile, args.seed, unit, net,
            args.count, deadline)
        edges = selection["edges"]
        lines = [LineString(edge["points"]) for edge in edges]

        if selection["slides"]:
            slides = selection["slides"]
            for slide in slides:
                node = slide["node"]
                span = curves[slide["span"]]
                pts[node] = np.asarray(span.at(slide["to"])) - origin
            for edge in edges:
                ref = edge.get("source_interval")
                if not ref:
                    continue
                touching = [side for side, node in enumerate(edge["nodes"])
                            if node in {slide["node"] for slide in slides}]
                if not touching:
                    continue
                value = list(ref)
                for side in touching:
                    value[1 + side] = float(next(
                        slide["to"] for slide in slides
                        if slide["node"] == edge["nodes"][side]))
                edge["source_interval"] = value
                span = curves[value[0]]
                from native import FINE
                sampled = [np.asarray(span.at(t)) - origin
                           for t in span.samples(value[1], value[2], FINE)]
                sampled[0] = np.asarray(edge["points"][0])
                sampled[-1] = np.asarray(edge["points"][-1])
                edge["points"] = [point.tolist() for point in sampled]

        refs = {tuple(edge["nodes"]): edge["source_interval"]
                for edge in edges if edge.get("source_interval")}
        walls, _ = project(pts, curves, refs, origin)
        lines = [LineString(edge["points"]) for edge in edges]

        data = dict(
            width=w, height=h, origin_mm=origin.tolist(), seed=args.seed,
            style=args.style, style_sha=profile["sha256"],
            input_sha256=sha256(args.source.read_bytes()).hexdigest(),
            net_mm=net, stones=args.count, route=route,
            spans=[dict(handle=curve.handle, part=curve.part, kind=curve.kind,
                        interval=[curve.lo, curve.hi]) for curve in curves],
            source_entities=source_entities(document.modelspace()),
            joint_selection=selection["summary"],
            edges=edges,
        )
        save(out / "geometry.json", data)
        curve_trial.preview(out, data, lines)
        world, region_read, metrics = write_read(
            document, curves, origin, pts, adj, refs, lines, out)
        report = check(region_read, world, adj, args.count, net)
        report.update(metrics)
        report.update(readback(world, region_read, (0, 0), args.count))
        report.update(seconds=time.monotonic() - start, diagnostic_only=True,
                      production_released=False)
        (out / "report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        return 0 if report.get("local_pass") else 3
    except Exception as exc:
        failure = {
            "error_code": getattr(exc, "code", type(exc).__name__),
            "error": str(exc),
            "traceback": traceback.format_exc(),
            "elapsed_seconds": time.monotonic() - start,
        }
        (out / "failure.json").write_text(
            json.dumps(failure, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        print(json.dumps(failure, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
