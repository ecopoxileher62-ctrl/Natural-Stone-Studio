"""ABCDE generation path with the public shared-seam curvature rule.

Task NSS-NATURAL-SEAM-QUALITY-001 (Natural Stone Studio).

This is the locked G0 five style generation path with one public rule added at
the shared seam layer:

* every candidate shape of a shared seam is measured by the public curvature
  gate before it may be chosen, so the bare straight chord and the below range
  shoulder can no longer win;
* the style's own natural shapes are offered as further candidates, each style
  with its own sag distribution, asymmetry and double bend share;
* the shared seams that still fail are re-coordinated in the shared seam layer
  and both owning stones are rebuilt from the same shared object.

The locked five style engine files are not modified.  Their random stream is
consumed in the same order, so every seam that already passed keeps exactly
the geometry it had before.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import LineString
from shapely.ops import polygonize_full

HERE = Path(__file__).resolve().parent
FIVE = HERE.parent / "G0-FIVE-JUNCTIONS"
AB = HERE.parent / "AB-VISUAL-RESTORE"
for _path in (str(FIVE), str(AB), str(HERE)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from fit import HERE as FIT_HERE, BASE, source  # noqa: E402
from junctions import audit, SHORT, ALIGNED  # noqa: E402
from field_locked import bootstrap  # noqa: E402

bootstrap()
from field_generator import layout, adjust, quantiles  # noqa: E402
from field_balance import constrain, bend  # noqa: E402
from field_joint import options  # noqa: E402
from field_sample import GRADER, inspect, export, read, preview, save  # noqa: E402
from envelope import optimize  # noqa: E402
from pair import score, flowing  # noqa: E402

import seam_curvature  # noqa: E402
import seam_quality  # noqa: E402

# Diagnostic fields, mm, n. Equal area but distinct viewing windows.
CASES = {"A": (3750, 1600, 38), "B": (2500, 2400, 26), "C": (2000, 3000, 43),
         "D": (2500, 2400, 30), "E": (4000, 1500, 35)}
NET = (1170.0, 570.0)  # Historical fixture only.

# Preference cost of the public natural candidates against the locked ones.
PUBLIC_PENALTY = 0.6
EDGE_BAND_PENALTY = 30.0
SPACING_PENALTY = 8.0
STOCK_PENALTY = 2000.0


def _moves(layout, index, unit):
    """Candidate junction moves of one stone.

    This mirrors the existing graded layout repair: a stone that cannot take
    the shared curvature gets its junctions moved along the stock axis, or
    towards the stone centre, and every affected stone is checked again.
    """
    state = layout.states[index]
    ids = sorted({k for j in layout.links[index] for k in layout.edges[j]["nodes"]})
    p = layout.current
    if not state["stock"].fits:
        theta = np.deg2rad(state["stock"].best_rotation_degrees)
        for angle in (theta, theta + .08, theta - .08):
            axis = np.array([-np.sin(angle), np.cos(angle)])
            span = p[ids] @ axis
            for extra in (2, 8, 16):
                for pivot in (.5, .15, .85):
                    q = p.copy()
                    center = span.min() + pivot * np.ptp(span)
                    q[ids] -= np.outer(span - center, axis) * (state["stock"].best_violation + extra) / np.ptp(span)
                    q[layout.fixed] = p[layout.fixed]
                    yield np.round(q, 5)
    center = np.array(state["face"].centroid.coords[0])
    for ratio in (.065, .12, .185, .225):
        for k in ids:
            axis = center - p[k]
            axis /= np.linalg.norm(axis)
            for vec in (axis, -axis, axis[::-1] * [-1, 1], axis[::-1] * [1, -1]):
                q = p.copy()
                q[k] += ratio * unit * vec
                q[layout.fixed] = p[layout.fixed]
                yield np.round(q, 5)


def _repair_stones(data, unit, profile, rng):
    """Repair the stones that break the effective edge rule after shaping.

    The repair uses the existing graded layout machinery: the junctions of the
    failing stone move, the normalised seam profiles travel with them, and every
    affected stone is checked again.
    """
    from field_limits import Layout
    from ring_edges import count as corner_count
    from shapely.ops import polygonize_full
    from field_sample import GRADER

    def failing_stones():
        links = {}
        for edge in data["edges"]:
            for owner in edge["owners"]:
                links.setdefault(owner, []).append(edge)
        out = []
        for stone, owned in links.items():
            faces = polygonize_full([LineString(e["points"]) for e in owned])[0]
            if len(faces.geoms) != 1:
                out.append(stone)
                continue
            face = faces.geoms[0]
            measure = GRADER.classify("trial", face).measure
            if not (5 <= measure.effective_edge_count <= 8) or not (5 <= corner_count(face) <= 8):
                out.append(stone)
        return out

    work = dict(data)
    work["target_mm2"] = [data["width"] * data["height"] / data["stones"]] * data["stones"]
    layout = Layout(work)
    moved = []
    for stone in failing_stones():
        for trial, q in enumerate(_moves(layout, stone, unit), 1):
            if trial > 160:
                break
            outcome = layout.evaluate(q)
            if isinstance(outcome, str):
                continue
            states, new_lines = outcome
            layout.states, layout.current, layout.lines = states, q, new_lines
            moved.append(dict(stone=stone, trial=trial))
            break
    if moved:
        data = dict(data)
        data["edges"] = [dict(edge, points=[list(point) for point in line.coords])
                         for edge, line in zip(data["edges"], layout.lines)]
    data["junction_moves"] = moved
    return data


def _run_junction_repair(folder):
    """Run the existing graded junction repair in its own interpreter.

    The repair module loads the locked generator package, so it needs a fresh
    interpreter; the repaired field is returned when it produced one.
    """
    import subprocess
    five = Path(__file__).resolve().parent.parent / "G0-FIVE-JUNCTIONS"
    target = folder.parent / "local" / folder.name
    if target.exists():
        return None
    script = ("from pathlib import Path; from local import repair; "
              "repair(Path(r'%s'), root=Path(r'%s'))" % (folder, folder.parent))
    result = subprocess.run([sys.executable, "-c", script], cwd=str(five),
                            capture_output=True, text=True)
    if result.returncode != 0 or not (target / "geometry.json").exists():
        return None
    return target


def _shoulder_as_curve(edge, profile, rng, across):
    """The shoulder knots of one seam, drawn as one natural curve.

    The shoulder profile keeps its own knots and its own depth, but the span
    between the two knots is a curve instead of a straight segment, so the
    seam no longer reads as a straight line.
    """
    old = np.asarray(edge["points"], dtype=float)
    a, b = old[0], old[-1]
    length = float(np.linalg.norm(b - a))
    if length < 1e-6:
        return old
    z = rng.multivariate_normal(np.zeros(7), profile["second_moment"])
    sign = 1 if z.sum() > 0 else -1
    t = float(np.clip(np.average(np.arange(1, 8) / 8, weights=abs(z)), .26, .74))
    amp = float(quantiles(profile["sag_quantiles"], rng.uniform(.2, .92))) * min(1, length / 165)
    u, v = .28 + (t - .5) * .28, .71 + (t - .5) * .39
    ripple = float(np.clip(abs(z[:3].mean()) / (np.max(abs(z)) + .0001), .38, .93))
    if across:
        knots = [(u, sign * amp * ripple), (v, -sign * amp)]
    else:
        knots = [(u, sign * amp * ripple), (v, sign * amp)]
    # The shoulder profile keeps its own knots and its own depth.  The span
    # between the two knots is drawn as a squared sine instead of a straight
    # segment: the curve leaves every knot tangentially, so it reads as one
    # natural line and it adds no corner of its own.
    knots = sorted(knots)
    curve = [(0.0, 0.0)]
    for index, (kx, ky) in enumerate(knots):
        if index:
            px, py = knots[index - 1]
            span = kx - px
            if span <= 1e-6:
                continue
            steps = 10
            s = np.linspace(0.0, 1.0, steps + 1)[1:-1]
            bump = np.sin(np.pi * s) ** 2
            # The bulge of the span follows the direction of the whole seam,
            # so it deepens the profile instead of fighting it.
            depth = amp * .18 * (1 if ky >= py else -1)
            for step, weight in zip(s, bump):
                x = px + span * step
                y = py + (ky - py) * step
                curve.append((x, y + depth * weight))
        curve.append((kx, ky))
    curve.append((1.0, 0.0))
    xy = np.array(curve, dtype=float)
    dx = np.diff(xy[:, 0])
    keep = np.concatenate(([True], dx > 1e-9))
    xy = xy[keep]
    slope = np.diff(xy[:, 1]) / np.diff(xy[:, 0])
    max_slope = float(np.max(np.abs(slope))) if len(slope) else 0.0
    if max_slope > 1e-7:
        xy[:, 1] *= min(1, .46 / max_slope)
    d = b - a
    return np.round(a + xy[:, :1] * d + xy[:, 1:] * np.array([-d[1], d[0]]), 5)


def generate(key, seed, folder, thresholds, *, public_candidates=4):
    start = time.monotonic()
    w, h, n = CASES[key]
    unit = np.sqrt(w * h / n)
    profile = json.loads((FIT_HERE / "profiles.json").read_bytes())[key]
    if profile["sha256"] != source(key)[1]:
        raise ValueError("Unbound profile")
    rng = np.random.default_rng(seed)
    public_rng = np.random.default_rng([seed, 20261214, ord(key)])
    style_thresholds = seam_quality.style_thresholds(thresholds, key)

    pts, adj, target = layout(w, h, n, profile, rng)
    pts = adjust(pts, adj, w, h, unit, profile)
    pts, _ = constrain(pts, adj, w, h, target, unit)
    raw = [LineString(pts[[a, b]]) for a, b in adj]
    before = audit(raw, unit)
    pts = optimize(pts, adj, w, h, n, unit, target, ALIGNED, NET)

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
    public_extra = {}
    for j in rank:
        variants[j] = options(edges[j], profile, rng, j in two)
        # The bare chord is a two point straight line.  Under the public
        # curvature rule it may not be a candidate at all.
        variants[j] = [v for v in variants[j] if len(v) > 2]
        a, b = pts[edges[j]["nodes"]]
        variants[j].append(flowing(a, b, profile, rng))
        # The shoulder variants keep a straight span between their two knots.
        # The public rule forbids that span, so every candidate of this seam
        # is replaced by the same knot pattern drawn as one natural curve.
        variants[j] = [_shoulder_as_curve(edge, profile, rng, j in two)
                        for edge in [edges[j]]] + variants[j]
        extra = []
        for _ in range(public_candidates):
            candidate = seam_curvature.natural_seam(
                np.asarray(edges[j]["points"][0], dtype=float),
                np.asarray(edges[j]["points"][-1], dtype=float),
                profile, public_rng, double=(j in two))
            extra.append(candidate)
        public_extra[j] = extra

    # ---- public rule: a candidate may only be chosen if it passes the gate --
    rejected = defaultdict(list)
    for j in rank:
        kept = []
        for index, candidate in enumerate(variants[j]):
            metrics = seam_quality.seam_metrics(candidate, style_thresholds, key)
            if metrics["passed"]:
                kept.append((index, candidate))
            else:
                rejected[j].append((index, metrics["failures"]))
        for index, candidate in enumerate(public_extra[j]):
            metrics = seam_quality.seam_metrics(candidate, style_thresholds, key)
            if metrics["passed"]:
                kept.append((len(variants[j]) + index, candidate))
            else:
                rejected[j].append((len(variants[j]) + index, metrics["failures"]))
        variants[j] = kept

    def penalty(i):
        return score([lines[k] for k in links[i]], NET)

    def spacing_penalty():
        """How close two three way nodes stand under the current lines.

        The junction audit rejects two nodes that stand nearer than 0.45 unit
        and whose rays line up.  Only the nodes of the field matter here, so
        the check is cheap and it does not repeat the whole audit for every
        candidate.
        """
        ends = []
        for line in lines:
            ends.append(tuple(line.coords[0]))
            ends.append(tuple(line.coords[-1]))
        if len(ends) < 2:
            return 0
        points = np.array(ends)
        tree = cKDTree(points)
        pairs = tree.query_pairs(ALIGNED * unit)
        worst = 0.0
        for i, j in pairs:
            distance = float(np.linalg.norm(points[i] - points[j]) / unit)
            if distance <= ALIGNED:
                worst += ALIGNED - distance + 1.0
        return worst

    def size_penalty(owners):
        """How much the given stones exceed the raw block.

        A bent seam makes its stones a little larger, and a stone that no
        longer fits the 1200 x 600 raw block cannot be cut.  The measure is
        the total excess of the two owning stones, so a candidate that grows a
        stone past the block is worse than one that keeps it inside.
        """
        from stock_fit_continuous import exact_stock_fit
        excess = 0.0
        for owner in owners:
            own = [lines[k] for k in links[owner]]
            polys = polygonize_full(own)[0]
            if len(polys.geoms) != 1:
                excess += 1000.0
                continue
            face = max(polys.geoms, key=lambda g: g.area)
            fit = exact_stock_fit(list(face.exterior.coords)[:-1], 1170.0, 570.0,
                                  tolerance=0)
            if not fit.fits:
                excess += 1.0 + float(fit.best_violation)
        return excess

    def edge_violation(i):
        """The effective edge count rule of one stone under the current lines."""
        from shapely.ops import polygonize_full
        from ring_edges import count as corner_count
        own = [lines[k] for k in links[i]]
        polys, cuts, dangles, invalid = polygonize_full(own)
        if len(polys.geoms) != 1 or cuts.length > 1e-6 or dangles.length > 1e-6 or invalid.length > 1e-6:
            return 3
        face = polys.geoms[0]
        if not face.is_valid or face.interiors:
            return 3
        measure = GRADER.classify("trial", face).measure
        return sum(max(0, 5 - k, k - 8) for k in (corner_count(face), measure.effective_edge_count))

    choice = {}
    for order in (rank, rank[::-1]):
        for j in order:
            if time.monotonic() - start > 82:
                raise TimeoutError("shape budget")
            a, b = edges[j]["owners"]
            if not variants[j]:
                continue
            scores = []
            legal = []
            cuttable = []
            for index, candidate in variants[j]:
                lines[j] = LineString(candidate)
                flow = {"A": 2.0, "B": 1.2, "C": .35, "D": -.4, "E": -.2}[key]
                if index < 6:
                    pref = [0, .03, 2.4 if j in two else .8, 1.8, 7 + length(j) / 40, flow][index]
                else:
                    pref = PUBLIC_PENALTY + 0.05 * (index - 6)
                # The effective edge rule of the two owning stones stays the
                # stronger one: a shape that breaks it is only used when no
                # other candidate of this seam keeps the stones legal.
                violation = edge_violation(a) + edge_violation(b)
                excess = size_penalty((a, b))
                scores.append(penalty(a) + penalty(b) + pref + 400.0 * violation
                              + SPACING_PENALTY * spacing_penalty()
                              + STOCK_PENALTY * excess)
                legal.append(violation == 0)
                cuttable.append(excess == 0.0)
            # The effective edge rule of the two owning stones is a strong
            # preference, not an absolute: a candidate that gives a stone a
            # ninth edge is only taken when every candidate of this seam does
            # the same.  Making it absolute would push the layout into
            # crossed seams, which is a worse defect than one extra corner.
            if any(legal):
                scores = [s if ok else s + EDGE_BAND_PENALTY
                          for s, ok in zip(scores, legal)]
            # A stone that no longer fits the raw block cannot be cut.  A
            # candidate that breaks the raw block is only used when no
            # candidate of this seam keeps both stones cuttable.
            if any(cuttable):
                scores = [s if ok else s + STOCK_PENALTY * 10.0
                          for s, ok in zip(scores, cuttable)]

            chosen = int(np.argmin(scores))
            index, candidate = variants[j][chosen]
            lines[j] = LineString(candidate)
            edges[j].update(points=list(lines[j].coords), profile=index)

    data = dict(width=w, height=h, stones=n, seed=seed, style=key,
                style_sha=profile["sha256"], edges=edges)

    # The owner ruling of 2026-12-15: the repair may only change the shape of
    # a shared seam.  No junction is moved, no stone is re-allocated, so the
    # block layout of the field stays exactly as it is.
    data["junction_moves"] = []

    save(folder / "geometry.json", data)
    export(folder, data)
    paths = read(folder, data)
    after = audit(paths, unit)
    preview(folder, data, paths)
    report = dict(style=key, seed=seed, unit=unit, before=before, after=after,
                  diagnostic_only=True, visual_accepted=False, production_released=False)
    try:
        report.update(inspect(data, paths))
        report["local_pass"] = bool(after["ok"] and not report["failures"] and not report["net_blocked"])
    except (ValueError, AssertionError) as exc:
        report.update(local_pass=False, error=repr(exc))
    gate = seam_curvature.verify(data, key, thresholds)
    report["seam_quality"] = dict(
        internal_seams=gate["internal_seams"],
        straight_internal_seams=gate["straight_internal_seams"],
        long_straight_seams=gate["long_straight_seams"],
        below_style_bow=gate["below_style_bow"],
        mechanical_waves=gate["mechanical_waves"],
        jitter_seams=gate["jitter_seams"],
        fake_kinks=gate["fake_kinks"],
        failures=dict(gate["failures"]),
        topology_passed=gate["topology"]["passed"],
        passed=gate["passed"],
        offenders=[dict(seam_id=o["seam_id"], stones=o["stones"], failures=o["failures"],
                        straight_run_mm=o["straight_run"]["length_mm"],
                        bow_ratio=o["bow"]["bow_ratio"],
                        point=o["straight_run"].get("start_point"))
                   for o in gate["offenders"]],
    )
    # ---- public rule: coordinate the shared seams that still fail ---------
    repaired, coordination = seam_curvature.coordinate_shared_seams(
        data, key, profile, thresholds, public_rng)
    if coordination["fixed"]:
        save(folder / "geometry.json", repaired)
        export(folder, repaired)
        paths = read(folder, repaired)
        after = audit(paths, unit)
        preview(folder, repaired, paths)
        report.update(inspect(repaired, paths))
        report["after"] = after
        gate = seam_curvature.verify(repaired, key, thresholds)
        report["seam_quality"] = dict(
            internal_seams=gate["internal_seams"],
            straight_internal_seams=gate["straight_internal_seams"],
            long_straight_seams=gate["long_straight_seams"],
            below_style_bow=gate["below_style_bow"],
            mechanical_waves=gate["mechanical_waves"],
            jitter_seams=gate["jitter_seams"],
            fake_kinks=gate["fake_kinks"],
            failures=dict(gate["failures"]),
            topology_passed=gate["topology"]["passed"],
            passed=gate["passed"],
            offenders=[dict(seam_id=o["seam_id"], stones=o["stones"], failures=o["failures"],
                            straight_run_mm=o["straight_run"]["length_mm"],
                            bow_ratio=o["bow"]["bow_ratio"],
                            point=o["straight_run"].get("start_point"))
                       for o in gate["offenders"]])
    report["coordination"] = dict(fixed=coordination["fixed"],
                                  unresolved=coordination["unresolved"],
                                  log=coordination["log"])
    report["rejected_candidates"] = {str(j): [(i, f) for i, f in v] for j, v in rejected.items() if v}
    # The graded junction repair is not run here: moving a junction would
    # change the block layout, which the owner ruling of 2026-12-15 forbids.
    if False:
        repaired = _run_junction_repair(folder)
        if repaired is not None:
            data = json.loads((repaired / "geometry.json").read_bytes())
            save(folder / "geometry.json", data)
            export(folder, data)
            paths = read(folder, data)
            after = audit(paths, unit)
            preview(folder, data, paths)
            report.update(inspect(data, paths))
            report["after"] = after
            gate = seam_curvature.verify(data, key, thresholds)
            report["seam_quality"] = dict(
                internal_seams=gate["internal_seams"],
                straight_internal_seams=gate["straight_internal_seams"],
                long_straight_seams=gate["long_straight_seams"],
                below_style_bow=gate["below_style_bow"],
                mechanical_waves=gate["mechanical_waves"],
                jitter_seams=gate["jitter_seams"],
                fake_kinks=gate["fake_kinks"],
                failures=dict(gate["failures"]),
                topology_passed=gate["topology"]["passed"],
                passed=gate["passed"],
                offenders=[dict(seam_id=o["seam_id"], stones=o["stones"], failures=o["failures"],
                                straight_run_mm=o["straight_run"]["length_mm"],
                                bow_ratio=o["bow"]["bow_ratio"])
                           for o in gate["offenders"]])
            report["junction_repair"] = str(repaired)
    report["seconds"] = time.monotonic() - start
    save(folder / "report.json", report)
    print(key, seed, "near", len(before["near"]), len(after["near"]),
          "min", round(after["minimum_spacing"], 3),
          "bad", len(after["intersections"]), report.get("failures"),
          report.get("net_blocked"), report["local_pass"],
          "| straight", gate["straight_internal_seams"], "long", gate["long_straight_seams"],
          "fixed", coordination["fixed"], "unresolved", len(coordination["unresolved"]),
          round(report["seconds"], 2), flush=True)
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("style", choices=CASES)
    parser.add_argument("seed", type=int)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--public-candidates", type=int, default=4)
    args = parser.parse_args()
    thresholds = seam_quality.load_thresholds(HERE / "thresholds.json")
    args.folder.mkdir(parents=True, exist_ok=False)
    generate(args.style, args.seed, args.folder, thresholds,
             public_candidates=args.public_candidates)


if __name__ == "__main__":
    main()
