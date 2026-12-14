"""Apply the public shared-seam curvature rule to the accepted locked samples.

Task NSS-NATURAL-SEAM-QUALITY-001 (Natural Stone Studio).

The accepted ABCDE samples are frozen inputs.  This runner loads them exactly
as they were accepted, measures them with the public curvature gate, repairs
only the shared seams that break the rule in the shared seam layer, rebuilds
both owning stones from the same shared object, and writes the field back with
its own DXF, its own readback, its own junction audit and its own graded
gates.

Nothing about the layout, the seeds, the boundary or the style parameters
changes.  Only the shared seams that violated the public rule are reshaped.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FIVE = HERE.parent / "G0-FIVE-JUNCTIONS"
AB = HERE.parent / "AB-VISUAL-RESTORE"
for _path in (str(FIVE), str(AB), str(HERE)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from field_locked import bootstrap  # noqa: E402

bootstrap()
from junctions import audit  # noqa: E402
from field_sample import inspect, export, read, preview, save  # noqa: E402

import seam_curvature  # noqa: E402
import seam_quality  # noqa: E402
import style_metrics  # noqa: E402


def apply_rule(source, destination, style, seed, thresholds, *, label=None):
    """One accepted sample in, one repaired sample out, with the full evidence."""
    start = time.monotonic()
    source = Path(source)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    data = json.loads((source / "geometry.json").read_bytes())
    if data.get("style") and data["style"] != style:
        raise ValueError(f"style mismatch: {data['style']} vs {style}")
    style_thresholds = seam_quality.style_thresholds(thresholds, style)

    before = seam_quality.audit_geometry(data, style_thresholds, style)
    before_junction = audit([_line(e) for e in data["edges"]],
                            float(np.sqrt(data["width"] * data["height"] / data["stones"])))
    shutil.copy2(source / "sample.png", destination / "sample-before.png")

    public_rng = np.random.default_rng([seed, 20261214, ord(style)])
    profile = json.loads((FIVE / "profiles.json").read_bytes())[style]
    repaired, coordination = seam_curvature.coordinate_shared_seams(
        data, style, profile, thresholds, public_rng)
    repaired["style"] = style
    repaired["seed"] = seed

    save(destination / "geometry.json", repaired)
    export(destination, repaired)
    paths = read(destination, repaired)
    after_junction = audit(paths,
                           float(np.sqrt(data["width"] * data["height"] / data["stones"])))
    preview(destination, repaired, paths)
    after = seam_quality.audit_geometry(repaired, style_thresholds, style)

    report = dict(label=label or f"{style}{seed}", style=style, seed=seed,
                  source=str(source), destination=str(destination),
                  before=dict(internal_seams=before["internal_seams"],
                              straight_internal_seams=before["straight_internal_seams"],
                              long_straight_seams=before["long_straight_seams"],
                              below_style_bow=before["below_style_bow"],
                              mechanical_waves=before["mechanical_waves"],
                              jitter_seams=before["jitter_seams"],
                              fake_kinks=before["fake_kinks"],
                              failures=dict(before["failures"]),
                              topology_passed=before["topology"]["passed"],
                              junction_ok=before_junction["ok"],
                              junction_four=len(before_junction["four"]),
                              junction_near=len(before_junction["near"]),
                              junction_cross=len(before_junction["intersections"])),
                  after=dict(internal_seams=after["internal_seams"],
                             straight_internal_seams=after["straight_internal_seams"],
                             long_straight_seams=after["long_straight_seams"],
                             below_style_bow=after["below_style_bow"],
                             mechanical_waves=after["mechanical_waves"],
                             jitter_seams=after["jitter_seams"],
                             fake_kinks=after["fake_kinks"],
                             failures=dict(after["failures"]),
                             topology_passed=after["topology"]["passed"],
                             junction_ok=after_junction["ok"],
                             junction_four=len(after_junction["four"]),
                             junction_near=len(after_junction["near"]),
                             junction_cross=len(after_junction["intersections"])),
                  coordination=dict(fixed=coordination["fixed"],
                                    unresolved=coordination["unresolved"],
                                    log=coordination["log"]))
    graded = {}
    try:
        graded = inspect(repaired, paths)
        report["graded"] = dict(local_pass=(not graded.get("failures")) and not graded.get("net_blocked"),
                                failures=dict(graded.get("failures") or {}),
                                net_blocked=graded.get("net_blocked"),
                                faces=graded.get("faces"),
                                duplicate_mm=graded.get("duplicate_mm"),
                                delta_mm2=graded.get("delta_mm2"),
                                unclosed=graded.get("unclosed"),
                                degrees=graded.get("degrees"),
                                grades={k: round(v, 4) for k, v in (graded.get("grades") or {}).items()},
                                small_pairs=graded.get("small_pairs"),
                                contacts=graded.get("contacts"),
                                median_adjacent_ratio=graded.get("median_adjacent_ratio"))
    except (ValueError, AssertionError) as exc:
        report["graded"] = dict(local_pass=False, error=repr(exc))
    try:
        report["style_metrics"] = dict(before=style_metrics.metrics_for(source),
                                        after=style_metrics.metrics_for(destination),
                                        original=style_metrics.original_reference(style))
    except (ValueError, AssertionError) as exc:
        report["style_metrics"] = dict(error=repr(exc))
    report["seconds"] = time.monotonic() - start
    save(destination / "report.json", report)
    return report


def _line(edge):
    from shapely.geometry import LineString
    return LineString(edge["points"])


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("style", choices=list("ABCDE"))
    parser.add_argument("seed", type=int)
    parser.add_argument("--label")
    args = parser.parse_args()
    thresholds = seam_quality.load_thresholds(HERE / "thresholds.json")
    report = apply_rule(args.source, args.destination, args.style, args.seed,
                        thresholds, label=args.label)
    print(json.dumps({k: report[k] for k in ("label", "before", "after")},
                     ensure_ascii=False, default=str)[:1200])


if __name__ == "__main__":
    main()
