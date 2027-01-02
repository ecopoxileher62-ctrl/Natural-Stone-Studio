"""Isolated request-aware native worker; no modification of frozen G0 files.

The frozen orchestration receives the constrained net/count and invokes local
capacity/score/report hooks. Hooks exist only inside this child interpreter.
"""
from __future__ import annotations
import argparse
import json
import os
import shutil
from pathlib import Path
from collections import OrderedDict
import sys
import time
from unittest.mock import patch

from stone_limit_generation import capped_targets, candidate_penalty, evaluate_edges
from stone_limit_generation import evaluate_owners
from stone_scale_factor import scale_factor as stone_scale_factor

ROOT = Path(__file__).resolve().parents[2]
LIVE = ROOT / "development/records/G0-LIVE-REGION"

# Execution budget of one partition / allocate / joint-selection attempt.
# The frozen curve_trial entry point hardcodes the small-sample deadlines
# (38 s / 80 s / 80 s). They are execution timeouts, not geometry
# parameters: a 120 m2 field needs several hundred stones and cannot be
# allocated in 80 s. The frozen functions are called unchanged with this
# budget instead of editing the frozen file.
EXECUTION_BUDGET_SECONDS = 900.0

# The budget of a recovery attempt. The requested seed gets the full
# budget, because it is the seed the region was asked for. A recovery
# seed is a different partition of the same region: it is there to find a
# partition that can be built, and the joint search of a fresh partition
# returns quickly when the partition is good. The recovery budget keeps
# the whole region inside the time the caller allows.
RECOVERY_BUDGET_SECONDS = 300.0

# The seeds a region is retried with when the requested seed is refused
# by a hard gate. The frozen generator uses the same offsets.
SEED_RECOVERY = (1, -1, 2, -2)


def largest_board_mm(style, limits):
    """The largest stone of the style, at the size the stock allows.

    The stock the user brings is a variable, and it decides the size of
    the largest stone the style can be cut at.  The P/M/S bands are a
    share of that board, so the run needs this number before it grades
    anything.

    ``limits`` carries the stock the region is paved from.  A region with
    no stock limit has no largest board, and the caller keeps the frozen
    bands in that case.
    """
    if not limits:
        return None
    length = limits.get("maximum_length_mm")
    width = limits.get("maximum_width_mm")
    if not length or not width:
        return None
    from largest_stone_scale import largest_stone_in_stock
    fitted = largest_stone_in_stock(style, (float(length), float(width)))
    return float(fitted["factor"])


def run(src, style, seed, count, net, out, limit_path, desktop=False,
        reference_layout=False, budget=None, *, scale_plan=None):
    budget = EXECUTION_BUDGET_SECONDS if budget is None else budget
    limits = json.loads(limit_path.read_text()) if limit_path is not None else {}
    sys.path.insert(0, str(LIVE))
    import curve_trial
    import regions
    import joint_select
    import field_joint
    from shared_seam_runtime import coordinate
    def stage(name):
        if desktop:
            from planar_speed import phase
            phase(out.parent, name)

    if desktop:
        from planar_speed import install
        import planar_speed
        prepare = install()
        if reference_layout:
            from functools import partial
            regions.scaffold = partial(planar_speed.scaffold, reference_layout=True)
        if reference_layout:
            from reference_partition import optimize as reference_optimize
            curve_trial.optimize = partial(
                reference_optimize, style=style if "maximum_area_mm2" not in limits else None,
                scale_plan=scale_plan if "maximum_area_mm2" not in limits else None)
        else:
            curve_trial.optimize = planar_speed.optimize
        from grade_bands import large_band_upper_mm
        largest = (scale_plan["reference_long_mm"] if scale_plan is not None
                   else largest_board_mm(style, limits))
        grading_args = (style, largest, large_band_upper_mm(*net) if largest is not None else None)
        planar_speed.set_largest_board(*grading_args)
    pool = None
    idle = None
    original_selection = curve_trial.joint_selection
    # Shared between the joint selection and the final check: a merge of
    # two stones changes how many stones the layout has, and the check
    # must measure the layout that was actually produced.
    state = {"stone_count": None, "narrow_merges": []}
    if reference_layout and scale_plan:
        state["grade_target"] = scale_plan.get("target_area_share")

    # The frozen curve_trial entry point hardcodes the small-sample execution
    # deadlines (38 s partition, 80 s allocate, 80 s joint selection). They
    # are execution timeouts, not geometry parameters: a 120 m2 field needs
    # several hundred stones and cannot be allocated in 80 s. The frozen
    # functions are called unchanged with a larger budget instead of
    # editing the frozen file.
    original_partition = curve_trial.partition
    original_allocate = curve_trial.allocate

    def partition(domain, n, seed, profile, deadline):
        # A fresh profile is loaded per attempt. Its registered digest routes
        # the stock and gate calibration. The drawing supplies the statistics.
        if desktop and scale_plan and "custom_profile" in scale_plan:
            measured = scale_plan["custom_profile"]
            profile.update({k:v for k,v in measured.items() if k != "sha256"})
            profile["custom_sha"] = measured["sha256"]
        stage("区域划分")
        deadline = max(deadline, time.monotonic() + budget)
        if desktop:
            from math import sqrt
            unit = sqrt(domain.area / n)
            planar_speed.set_scale_factor(stone_scale_factor(style, unit))
        if desktop and reference_layout:
            from reference_partition import partition as reference_partition
            layout = reference_partition(domain, n, seed, profile, deadline, original_partition,
                                         corner_exchange=bool(scale_plan and scale_plan.get("corner_exchange")))
            if scale_plan is not None:
                scale_plan["ring_contacts"] = bool(domain.interiors and scale_plan.get("stock_based_count"))
                scale_plan["guided_perimeter"] = layout[-1] == "g0-arc-sites"
                scale_plan["taper"] = layout[-1] == "g0-taper"
            return layout
        return original_partition(domain, n, seed, profile, deadline)

    def allocate(pts, adj, key, seed, profile, unit, net, deadline, walls=None):
        stage("分缝计算")
        if pool is not None:
            from planar_speed import allocate as parallel_allocate
            return parallel_allocate(pts, adj, key, seed, profile, unit, net,
                                     max(deadline, time.monotonic()+budget),
                                     walls, limits, trace, out.parent, pool)
        return original_allocate(pts, adj, key, seed, profile, unit, net,
                                max(deadline, time.monotonic() + budget),
                                walls)

    def select(edges, adj, curves, origin, profile, seed, unit, net, n, deadline):
        stage("交点优化")
        if desktop:
            from planar_joint import clean_edges
            edges = clean_edges(edges)
            # A region that tapers to a narrow tip cannot be paved with two
            # stones there: each of them is narrower than the minimum
            # effective width and no seam shape can widen them, because
            # their width is the width of the region. One elongated stone
            # along the tip does reach the minimum width, so the narrow
            # stones are merged into their neighbour before the search
            # starts. The merge keeps the whole gate set.
            from narrow_stone_repair import merge_narrow_stones
            edges, count_now, merges = merge_narrow_stones(edges, adj, net,
                                                            limits)
            if merges:
                stage(f"窄石合并（{len(merges)}处，{count_now}块）")
                state["stone_count"] = count_now
                state["narrow_merges"] = merges
                n = count_now
        if pool is not None:
            prepare(pool, edges, net)
        report = None
        if desktop:
            from planar_joint import resolve_local
            edges, report = resolve_local(edges, adj, unit, net, n, style, limits)
        # A partition whose seams cross each other cannot be built: the
        # stone that owns both crossing seams has no face. The joint search
        # repairs a layout by sliding a contact along its source curve and
        # by re-selecting a seam shape. A crossing that no slide can reach
        # survives both, so the search would spend its whole budget on a
        # layout that can never pass. The guard tries the frozen seam
        # library first and reports the partition when it is beyond
        # repair, so the region fails at once with a clear reason and can
        # retry with another seed instead of burning the budget.
        from partition_guard import guard_partition
        edges = guard_partition(edges, profile, seed, net, unit)
        if report is not None:
            result = dict(edges=edges, slides=[], summary=dict(
                offenders=len(joint_select.plan_slides(edges, curves)), trials=0,
                accepted=None, slides=[], violations_after=0, near=report["near"], four=report["four"]))
        else:
            from contextlib import nullcontext
            plan = nullcontext()
            if desktop and reference_layout:
                from planar_joint import boundary_plan
                failing = (set(joint_select.gate_violations(edges, range(n), net))
                           if style == "B" else None)
                plan = patch.object(joint_select, "plan_slides",
                                    partial(boundary_plan, failing=failing, original=joint_select.plan_slides))
            with plan:
                # The search is stopped early when the violation count stops
                # falling. The layout it returns is the best one it found
                # and the region can then try another seed, instead of the
                # budget being spent on a layout that will never pass.
                joint_budget = max(deadline, time.monotonic() + budget) - time.monotonic()
                if desktop:
                    from joint_stall_watch import StallBudget
                    state["joint_budget"] = StallBudget(joint_budget, patience=45.0)
                result = original_selection(edges, adj, curves, origin, profile, seed, unit, net, n,
                                            max(deadline, time.monotonic() + budget))
        stage("共享缝校核")
        unresolved = []
        repaired, changes = coordinate(result["edges"], style, profile, seed, net, limits, unresolved, pool=pool, desktop=desktop, progress=stage if desktop else None, scale_factor=stone_scale_factor(style, unit))
        if desktop and reference_layout and style == "B" and unresolved:
            from planar_joint import coordinate_shared_nodes
            from shared_seam_runtime import thresholds
            repaired, joint_changes = coordinate_shared_nodes(
                repaired, unresolved, thresholds(style), net, limits, unit, stage)
            changes.extend(joint_changes)
        if desktop and reference_layout and style == "A" and unresolved:
            from planar_joint import reuse_adjacent_seam_shapes
            from shared_seam_runtime import thresholds
            stage("相邻分缝协调")
            repaired, shape_changes = reuse_adjacent_seam_shapes(
                repaired, unresolved, thresholds(style), net, limits, unit, style=style)
            changes.extend(shape_changes)
        if desktop and reference_layout and style in ("A", "B", "C", "D", "E") and unresolved:
            # A seam between two stones that already use the full eight edges
            # cannot be curved without breaking their edge count. Free a
            # corner cluster on those owners first, then curve the seam.
            import os as _os
            if _os.environ.get("NSS_DISABLE_CORNER_REPAIR", "0") != "1":
                from planar_joint import repair_narrow_seams
                from shared_seam_runtime import thresholds
                stage("窄缝腾角修复")
                repaired, budget_changes = repair_narrow_seams(
                    repaired, unresolved, thresholds(style), net, limits, unit, style=style, pool=pool)
                changes.extend(budget_changes)
        if desktop and reference_layout and style in ("B","E"):
            stage("整板净空校核")
            from board_clearance import redistribute
            adjusted, moves = redistribute(repaired, net, limits, unit, (curves,origin))
            if moves:
                stage(f"共享节点与整板轮廓联调 {len(moves)} 组")
                slides = {s["node"]:s for s in result["slides"]}
                slides.update({m["node"]:m for m in moves if isinstance(m,dict)})
                result["slides"] = result["summary"]["slides"] = list(slides.values())
                unresolved.clear()
                repaired, extra = coordinate(adjusted, style, profile, seed, net, limits,
                    unresolved, pool=pool, desktop=True, progress=stage,
                    scale_factor=stone_scale_factor(style, unit))
                changes.extend(extra)
        if desktop and reference_layout and scale_plan and scale_plan.get("balance_nodes"):
            from area_nodes import fit
            from shared_seam_runtime import thresholds
            stage("共享节点面积复核")
            repaired, fitted = fit(repaired, unresolved, style, thresholds(style), unit,
                                   net, limits, scale_plan["target_area_share"],
                                   contacts=(curves,origin) if (scale_plan.get("ring_contacts")
                                       or scale_plan.get("balance_contacts")) else None)
            if style == "A" and unresolved and scale_plan.get("stock_based_count") and scale_plan.get("guided_perimeter"):
                from planar_joint import reuse_adjacent_seam_shapes
                repaired, extra = reuse_adjacent_seam_shapes(
                    repaired, unresolved, thresholds(style), net, limits, unit,
                    style=style, whole_region=True)
                changes.extend(extra)
            if scale_plan.get("ring_contacts"):
                from ring_balance import rebalance
                repaired, paired = rebalance(repaired, unresolved, curves, origin,
                    style, thresholds(style), unit, net, limits, scale_plan["target_area_share"])
                fitted.extend(paired)
            changes.extend(fitted)
            slides = {s["node"]:s for s in result["slides"]}
            for change in fitted:
                if change["family"] == "area_contact":
                    slides[change["node"]] = {k:change[k] for k in ("node","span","to")}
            result["slides"] = result["summary"]["slides"] = list(slides.values())
        if scale_plan and scale_plan.get("blank_repack"):
            from blank_clearance import separate as slide_contacts
            from shared_seam_runtime import thresholds
            repaired,moves=slide_contacts(repaired,curves,origin,unit,net,thresholds(style),style,unresolved)
            if moves:
                result["slides"]=result["summary"]["slides"]=[*result["slides"],*moves]
        if desktop and reference_layout:
            from board_clearance import ease_reversals
            repaired, eased = ease_reversals(repaired,style,limits,net,unit,unresolved)
            changes.extend(eased)
            stage(f"连续反弯调整 {len(eased)} 条")
        result["edges"] = repaired
        result["summary"]["shared_seam_changes"] = changes
        result["summary"]["shared_seam_unresolved"] = unresolved
        stage("几何检验")
        if (desktop and reference_layout and style in ("A", "B", "D") and scale_plan
                and scale_plan.get("field_mix") and out.name == "mix-refit"):
            from field_interleave import anchored_partition
            from shared_seam_runtime import thresholds
            base = json.loads((out.parent/"actual"/"geometry.json").read_bytes())
            signature = lambda seq: [(tuple(e["nodes"]), tuple(e["owners"])) for e in seq]
            if (base["style"] == style and base["seed"] == seed
                    and signature(base["edges"]) == signature(repaired)
                    and len(unresolved) >= len(base["joint_selection"]["shared_seam_unresolved"])):
                candidate = anchored_partition(base, profile, thresholds(style,stone_scale_factor(style,unit)))
                if candidate is not None:
                    return candidate
        return result

    original_separate = curve_trial.separate

    def separate(points, adj, curves, refs, origin, unit):
        original_separate(points, adj, curves, refs, origin, unit)
        if desktop and reference_layout:
            from planar_joint import separate_interior, separate_rim_contacts
            shifted = separate_rim_contacts(points, adj, curves, refs, origin, unit)
            if shifted:
                stage(f"曲线边界接触点协调 {shifted} 处")
            separate_interior(points, adj, unit)

    with patch.object(curve_trial, "separate", separate), patch.object(curve_trial, "partition", partition), \
            patch.object(curve_trial, "allocate", allocate), \
            patch.object(curve_trial, "joint_selection", select):
        if not limits:
            # No process defaults or extra size scoring for an unconfigured job.
            report = curve_trial.generate(src, style, seed, count, net, out)
            produced = state.get("stone_count")
            if produced and produced != count:
                # The merge of two stones leaves one stone fewer. The
                # geometry file has to say how many stones it actually
                # holds, so the file and the layout agree.
                path = out / "geometry.json"
                data = json.loads(path.read_text(encoding="utf-8"))
                data["requested_stones"] = count
                data["stones"] = produced
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                encoding="utf-8")
            return report
        trace = {"limits": limits, "effective_net_mm": list(net), "piece_count": count,
                 "layout_calls": 0, "allocation_candidate_scores": 0,
                 "joint_candidate_scores": 0, "joint_layout_gate_calls": 0}
        try:
            if desktop and count >= 140 and os.name == "nt":
                from concurrent.futures import ProcessPoolExecutor
                from planar_speed import _init_score
                workers = min(8, max(1, (os.cpu_count() or 2)//2))
                trace["processes"] = workers
                from score_cleanup import idle_scores, close_scores
                idle = idle_scores.get()
                key = workers, grading_args, tuple(net), json.dumps(limits, sort_keys=True)
                if idle and key not in idle:
                    close_scores(idle.popitem()[1])
                pool = idle.pop(key, None) if idle else None
                trace["reused_pool"] = pool is not None
                if pool is None:
                    pool = ProcessPoolExecutor(workers, initializer=_init_score, initargs=grading_args)
                    for _ in range(workers):
                        pool.submit(os.getpid)
            result = _generate_with_limits(
                curve_trial, src, style, seed, count, net, out, limits, trace, stage,
                desktop, state, reference_layout=reference_layout)
            if idle is not None and pool is not None and result:
                idle[key] = pool
                pool = None
            return result
        finally:
            if pool is not None:
                from score_cleanup import close_scores
                stage("回收评分进程")
                stopped = close_scores(pool)
                if stopped:
                    print("Stalled score workers terminated after scoring:", stopped, flush=True)
                stage("评分进程已回收")


def _generate_with_limits(curve_trial, src, style, seed, count, net, out, limits,
                       trace, stage, desktop, state, *, reference_layout=False):
    """The size-limited generation path, unchanged except for its patches."""
    import regions
    import joint_select
    import field_joint
    from field_sample import GRADER

    original_optimize = curve_trial.optimize
    original_score = regions.score
    original_joint_cost = field_joint.cost
    original_layout_report = joint_select.layout_report
    original_readback = curve_trial.readback
    original_check = curve_trial.check
    original_solve_joint = curve_trial.solve_joint

    def stalled_solve_joint(edges, adj, curves, origin, profile, seed, unit,
                            net, n, budget=None):
        """The frozen joint search with a budget that can also expire early.

        The search asks its budget whether it is finished. A budget that
        answers "yes" when the violation count has stopped falling ends the
        search in the same way its own limit does, and the region can then
        try another seed. What the search accepts is not changed: the
        frozen gate set still decides every candidate.
        """
        watch = state.get("joint_budget")
        if os.environ.get("NSS_STALL_TRACE") == "1":
            import sys as _sys
            print("STALL_TRACE solve_joint watch=%r budget=%r" % (watch, budget),
                  file=_sys.stderr, flush=True)
        if watch is None:
            return original_solve_joint(edges, adj, curves, origin, profile,
                                         seed, unit, net, n, budget)
        # The caller passes the number of seconds the search may use. The
        # watch starts its own clock here, because the frozen search
        # measures from the moment it starts.
        watch.seconds = float(budget) if budget is not None else watch.seconds
        watch.start = time.monotonic()
        watch.best = None
        watch.best_at = watch.start
        if os.environ.get("NSS_INCREMENTAL_AUDIT") == "0":
            return original_solve_joint(edges, adj, curves, origin, profile,
                                        seed, unit, net, n, watch)
        import junctions
        from joint_audit_cache import make_audit, same_report
        line, cached = make_audit()
        original = junctions.audit

        samples = []
        fallback = False
        trace["joint_progress"] = []
        trace["search_order"] = []
        move = joint_select.apply_move

        def record_move(edges, curves, origin, node, param, span):
            trace["search_order"].append([int(node), float(param), int(span)])
            return move(edges, curves, origin, node, param, span)

        state["junctions_ok"] = False

        def audit(lines, unit):
            nonlocal fallback
            state["junctions_ok"] = False
            report = original(lines, unit) if fallback else cached(lines, unit)
            state["junctions_ok"] = report["ok"]
            if len(samples) < 3:
                start = time.perf_counter()
                reference = original(lines, unit)
                samples.append(time.perf_counter() - start)
                if not same_report(report, reference):
                    trace["audit_difference"] = dict(cached=report, reference=reference)
                    fallback = True
                    report = reference
                    state["junctions_ok"] = report["ok"]
                if len(samples) == 3 and not fallback:
                    # Preserve at least 1.5 times the number of whole-field
                    # audits the frozen path alone could perform in 45 s.
                    # Use the fastest sample and cap the cost of slow hosts.
                    import math
                    watch.window = math.ceil(1.5 * watch.patience / min(.2, max(1e-9, min(samples))))
                    trace["audit_seconds"] = samples
                    trace["search_window"] = watch.window
            if os.environ.get("NSS_VERIFY_JUNCTIONS") == "1":
                if not same_report(report, original(lines, unit)):
                    raise AssertionError("junction audit mismatch")
                trace["verified_audits"] = trace.get("verified_audits", 0) + 1
            return report

        from joint_audit_cache import owner_gate
        shape_check = owner_gate(joint_select.gate_for_owners, edges, line, trace)

        def requested(current, owners, stock):
            return {item["id"]: item for item in limit_gate(current, owners, stock)}

        limits_check = owner_gate(requested, edges, line, trace)
        with (patch.object(joint_select, "LineString", line),
              patch.object(junctions, "audit", audit),
              patch.object(joint_select, "apply_move", record_move),
              patch.object(joint_select, "gate_for_owners", shape_check),
              patch.object(joint_select, "LIMIT_GATE",
                           lambda *args: list(limits_check(*args).values()))):
            return original_solve_joint(edges, adj, curves, origin, profile, seed,
                                        unit, net, n, watch)

    def optimize(pts, adj, w, h, n, unit, target, clearance, net, domain):
        trace["layout_calls"] += 1
        if "maximum_area_mm2" in limits:
            target = capped_targets(target, domain.area / unit**2,
                                    limits["maximum_area_mm2"] / unit**2)
        trace["maximum_layout_target_mm2"] = float(max(target) * unit**2)
        stage("布局优化")
        return original_optimize(pts, adj, w, h, n, unit, target, clearance, net, domain)

    # Candidate scoring is invoked from both allocation and joint seam
    # selection. The exact same immutable candidate geometry can be scored
    # more than once in one generation. Memoize only exact coordinate matches,
    # scoped to this one run and its fixed limits/net/profile dependencies.
    # This does not prune candidates or change any score; cache misses call the
    # original scorer unchanged.
    penalty_cache_enabled = os.environ.get("NSS_ENABLE_CANDIDATE_PENALTY_CACHE", "0") == "1"
    penalty_cache = OrderedDict()
    penalty_cache_limit = 4096
    penalty_cache_stats = {"hits": 0, "misses": 0}

    def penalty(lines):
        if not penalty_cache_enabled:
            return candidate_penalty(lines, limits, net, grader=GRADER,
                                     stock_fit=regions.exact_stock_fit)
        signature = tuple(line.wkb for line in lines)
        if signature in penalty_cache:
            penalty_cache_stats["hits"] += 1
            value = penalty_cache.pop(signature)
            penalty_cache[signature] = value
            return value

        penalty_cache_stats["misses"] += 1
        value = candidate_penalty(lines, limits, net, grader=GRADER,
                                  stock_fit=regions.exact_stock_fit)
        penalty_cache[signature] = value
        if len(penalty_cache) > penalty_cache_limit:
            penalty_cache.popitem(last=False)
        return value

    def score(lines, net):
        trace["allocation_candidate_scores"] += 1
        return original_score(lines, net) + penalty(lines)

    reuse = desktop and os.environ.get("NSS_REUSE_RINGS") != "0"
    joint_cache = OrderedDict()
    polygonize = field_joint.polygonize_full
    active = rings = None

    def shared_polygonize(lines):
        return rings if lines is active else polygonize(lines)

    line_bytes = {}

    def serialized(line):
        # GEOS LineStrings are immutable. Keep the object as well as its
        # identity to rule out id recycling during a long contact search.
        key = id(line)
        hit = line_bytes.get(key)
        if hit is not None and hit[0] is line:
            return hit[1]
        if len(line_bytes) >= 8192:
            line_bytes.clear()
        raw = line.wkb
        line_bytes[key] = (line, raw)
        return raw

    def joint_cost(lines):
        nonlocal active, rings
        trace["joint_candidate_scores"] += 1
        if not desktop:
            return original_joint_cost(lines) + penalty(lines)
        # Entire ordered rings, fixed constraints, one request only.
        key = tuple(serialized(line) for line in lines)
        if not reuse:
            if key in joint_cache:
                return joint_cache[key]
            value = original_joint_cost(lines) + penalty(lines)
            if len(joint_cache) < 4096:
                joint_cache[key] = value
            return value
        if key in joint_cache:
            joint_cache.move_to_end(key)
            return joint_cache[key]
        from stone_limit_generation import polygon_penalty
        active, rings = lines, polygonize(lines)
        try:
            value = original_joint_cost(lines) + polygon_penalty(
                rings, limits, net, grader=GRADER, stock_fit=regions.exact_stock_fit)
        finally:
            active = rings = None
        joint_cache[key] = value
        if len(joint_cache) > 16384:
            joint_cache.popitem(last=False)
        return value

    def layout_report(edges, adj, unit, net, n):
        trace["joint_layout_gate_calls"] += 1
        # The requested stone limits are part of the gate itself now, so the
        # complete report already carries them for every stone.
        report = original_layout_report(edges, adj, unit, net, n)
        if desktop and report["violations"]:
            path = out/"joint-first.json"
            if not path.exists():
                path.write_text(json.dumps(dict(edges=edges, report=report)))
            stage(f"交点优化（第{trace['joint_layout_gate_calls']}次，{len(report['violations'])}块待校核）")
        # A search that stops improving is stopped early, so the region can
        # try another seed instead of spending its whole budget.
        watch = state.get("joint_budget")
        if watch is not None and report.get("junctions_ok"):
            watch.note(report.get("violations"))
        return report

    def report_hook(failing):
        watch = state.get("joint_budget")
        if watch is not None:
            previous = watch.best
            watch.complete(failing, state.pop("junctions_ok", False))
            trace["completed_slides"] = watch.completed
            if watch.best != previous:
                trace.setdefault("joint_progress", []).append([watch.completed, failing])
        trace["joint_layout_gate_calls"] += 1
        stage(f"交点优化（第{trace['joint_layout_gate_calls']}次，{failing}块待校核）")

    def limit_gate(edges, owners, net):
        """The requested stone limits of the given owners only.

        The joint search measures only the stones whose edges the moved
        contact touches. This hook applies the same requested limits to
        exactly those stones, so a candidate is never accepted because its
        size limit was not checked.
        """
        return [{"id": v["face_index"],
                 "requested_limit_violations": v["violations"]}
                for v in evaluate_owners(edges, owners, limits, net, filter_first=reuse)]

    def readback(decoded, domain, origin, n):
        # The merge of two stones leaves one stone fewer, so the CAD
        # read-back has to count the faces of the layout that was
        # produced rather than the number that was asked for.
        produced = state.get("stone_count")
        if produced:
            n = produced
        return original_readback(decoded, domain, origin, n)

    def check(domain, lines, adj, n, net):
        # A merge of two stones leaves one stone fewer. The check must
        # measure the layout that was produced, not the count that was
        # asked for.
        produced = state.get("stone_count")
        if produced:
            n = produced
        report = original_check(domain, lines, adj, n, net)
        edges = [{"owners": owners, "points": list(line.coords)}
                 for line, owners in zip(lines, adj.values())]
        measurements = evaluate_edges(edges, n, limits, net)
        report["requested_stone_limits"] = measurements
        if desktop and reference_layout:
            from grade_bands import evaluate_area_share
            report["grade_distribution"] = evaluate_area_share(
                report["grade_area"], style, target=state.get("grade_target"))
        if measurements["violations"]:
            report["local_pass"] = False
        trace["actual_generated_faces"] = measurements
        return report

    try:
        # The shared-seam coordination and the execution budget are already
        # patched by the caller for the whole of this call.
        with patch.object(curve_trial, "optimize", optimize), \
             patch.object(regions, "score", score), \
             patch.object(field_joint, "polygonize_full", shared_polygonize if reuse else polygonize), \
             patch.object(field_joint, "cost", joint_cost), \
             patch.object(joint_select, "layout_report", layout_report), \
             patch.object(joint_select, "LIMIT_GATE", limit_gate), \
             patch.object(joint_select, "REPORT_HOOK", report_hook), \
             patch.object(curve_trial, "check", check), \
             patch.object(curve_trial, "readback", readback), \
             patch.object(curve_trial, "solve_joint", stalled_solve_joint):
            report = curve_trial.generate(src, style, seed, count, net, out)
            produced = state.get("stone_count")
            if produced and produced != count:
                # The merge of two stones leaves one stone fewer. The
                # geometry file has to say how many stones it actually
                # holds, so the file and the layout agree.
                path = out / "geometry.json"
                data = json.loads(path.read_text(encoding="utf-8"))
                data["requested_stones"] = count
                data["stones"] = produced
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                encoding="utf-8")
            return report
    finally:
        trace["candidate_penalty_cache"] = {
            "enabled": penalty_cache_enabled,
            **penalty_cache_stats,
            "max_entries": penalty_cache_limit,
            "entries_at_finish": len(penalty_cache),
        }
        trace["narrow_stone_merges"] = state.get("narrow_merges") or []
        trace["produced_stone_count"] = state.get("stone_count")
        (out / "size-generation-trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("src", type=Path)
    parser.add_argument("style", choices=list("ABCDE"))
    parser.add_argument("seed", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("out", type=Path)
    parser.add_argument("--net", nargs=2, type=float, required=True)
    parser.add_argument("--limits", type=Path)
    args = parser.parse_args()
    return _generate_with_recovery(args)


def _generate_with_recovery(args):
    """Run the generator, and retry a nearby seed when a hard gate refuses it.

    Every attempt is the same engine on the same input: no threshold, no
    style profile, no source entity and no size limit changes. The frozen
    generator uses the same rule, and the G1 result contract already
    carries the requested seed, the seed that passed and every attempt.

    A region whose partition is broken cannot be built with any seam
    shape, so the region is reported at once instead of running the joint
    search on a layout that can never pass.
    """
    attempts = []
    out = args.out
    for candidate in [args.seed, *[args.seed + d for d in SEED_RECOVERY]]:
        recovery = candidate != args.seed
        out.mkdir(parents=True, exist_ok=True)
        for item in sorted(out.iterdir()):
            if item.is_file():
                item.unlink()
            else:
                shutil.rmtree(item, ignore_errors=True)
        try:
            ok = run(args.src, args.style, candidate, args.count,
                     tuple(args.net), out, args.limits,
                     budget=RECOVERY_BUDGET_SECONDS if recovery
                     else EXECUTION_BUDGET_SECONDS)
        except Exception as exc:
            attempts.append({"seed": candidate, "returncode": 2, "pass": False,
                             "error": type(exc).__name__})
            continue
        attempts.append({"seed": candidate, "returncode": 0 if ok else 1,
                         "pass": bool(ok)})
        if ok:
            if recovery:
                for name in ("geometry.json", "report.json"):
                    path = out / name
                    if not path.exists():
                        continue
                    data = json.loads(path.read_text(encoding="utf-8"))
                    data["requested_seed"] = args.seed
                    data["effective_seed"] = candidate
                    data["seed_attempts"] = attempts
                    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
            (out / "seed-attempts.json").write_text(
                json.dumps(attempts, ensure_ascii=False, indent=2), encoding="utf-8")
            return 0
    (out / "seed-attempts.json").write_text(
        json.dumps(attempts, ensure_ascii=False, indent=2), encoding="utf-8")
    return 2


if __name__ == "__main__":
    sys.exit(main())
