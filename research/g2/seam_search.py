"""Bounded diagnostic search for one canonical seam in a fixed pair of faces."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from seam_trial import SeamTrial, fixture

ROOT = Path(__file__).resolve().parents[2]
G0 = ROOT / "development/records/G0-FIVE-JUNCTIONS"


def load_profile(style):
    """Bind one locked profile to the bytes of one registered original."""
    profiles = G0 / "profiles.json"
    raw = profiles.read_bytes().replace(b"\r\n", b"\n")
    lock = json.loads((G0 / "lock.json").read_bytes())
    digest = sha256(raw).hexdigest()
    if digest != lock["files"][profiles.relative_to(ROOT).as_posix()]:
        raise ValueError("G0 profile file changed")
    originals = ROOT / "references/originals"
    images = json.loads((originals / "MANIFEST.json").read_bytes())["images"]
    entry, = (image for image in images if image["style_id"] == style)
    profile = json.loads(raw)[style]
    actual = sha256((originals / entry["package_path"]).read_bytes()).hexdigest()
    if actual != entry["sha256"] or actual != profile["sha256"]:
        raise ValueError("Original and profile identity mismatch")
    return profile, digest


def propose(seam, profile, rng):
    """Adapt G0 pair.flowing's correlated offsets to a fixed, directed chord."""
    start, end = seam[0], seam[-1]
    dx, dy = end[0] - start[0], end[1] - start[1]
    # Seven measured lateral offsets are correlated. Average overlapping
    # groups before interpolation to avoid independent noise at each vertex.
    offsets = np.linalg.cholesky(profile["second_moment"]) @ rng.standard_normal(7)
    knots = [0, offsets[:3].mean(), offsets[2:5].mean(), offsets[4:].mean(), 0]
    t = np.linspace(0, 1, 27)
    y = CubicSpline(np.linspace(0, 1, 5), knots, bc_type="natural")(t)
    depth = rng.choice(profile["sag_quantiles"])
    peak = np.max(np.abs(y))
    if peak == 0 or depth == 0:
        return start, end
    y *= depth / peak
    # Signed normal (-dy, dx) already carries the chord length. Preserve
    # original node coordinates exactly, including sub-millimetre precision.
    interior = tuple(
        (float(start[0] + u * dx - v * dy), float(start[1] + u * dy + v * dx))
        for u, v in zip(t[1:-1], y[1:-1])
    )
    return (start, *interior, end)


def search(trial: SeamTrial, *, style, seed, budget, max_area_mm2, area_tolerance):
    """Return a new immutable pair on success, or the original after exhaustion."""
    if type(budget) is not int or budget < 1:
        raise ValueError("Expected a positive candidate budget")
    if not isfinite(max_area_mm2) or max_area_mm2 <= 0:
        raise ValueError("Expected a positive finite face area limit")
    profile, digest = load_profile(style)
    rng = np.random.default_rng(seed)
    report = {
        "diagnostic_only": True, "style": style, "seed": seed,
        "reference_sha256": profile["sha256"], "profiles_sha256": digest,
        "budget": budget, "max_area_mm2": max_area_mm2,
        "area_tolerance_mm2": area_tolerance, "attempts": [],
    }
    for index in range(budget):
        path = propose(trial.seam, profile, rng)
        result = trial.evaluate(path, area_tolerance)
        result["attempt"] = index + 1
        report["attempts"].append(result)
        if "failure" in result:
            continue
        failed = [
            side for side, area in zip(("forward", "reverse"), result["face_areas_mm2"])
            if area > max_area_mm2
        ]
        if failed:
            result.update(failure="face_area_exceeded", failed_faces=failed)
            continue
        report["outcome"] = "candidate_selected"
        return replace(trial, seam=path), report
    report["outcome"] = "budget_exhausted"
    return trial, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--style", required=True, choices=list("ABCDE"))
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--budget", required=True, type=int)
    parser.add_argument("--max-area-mm2", required=True, type=float)
    args = parser.parse_args()
    _, evidence = search(fixture(), style=args.style, seed=args.seed, budget=args.budget,
                         max_area_mm2=args.max_area_mm2, area_tolerance=0)
    print(json.dumps(evidence, allow_nan=False, indent=2))
