"""One process per region. Planar v1 has no fabrication stock or thickness."""
from collections import defaultdict
from pathlib import Path
import json
import os
import shutil
import sys

from g0_execution_plan import _load_style_cases
from stone_limit_generation import apply_limits
from stone_limit_worker import EXECUTION_BUDGET_SECONDS, RECOVERY_BUDGET_SECONDS
from stone_limit_worker import run
from score_cleanup import ScoreCleanupError

# The frozen generator retries a nearby seed when a hard gate rejects the
# requested one. Every attempt is the same engine on the same region: no
# threshold, style profile, source entity or size limit changes. The
# requested seed, the seed that passed and every attempt are recorded.
SEED_RECOVERY = (1, -1, 2, -2)


def rebalance_scale(plan, standard, mode, area, minimum=0):
    """Transfer excess area in whole free-board units without crossing standard."""
    delta = plan["layout_feedback"]
    count = plan["piece_count"]
    small = mode == "small"
    excess = delta["S" if small else "P"]
    if excess <= 0 or mode not in ("small", "large"):
        return
    free = area - plan["peak_area_mm2"]
    if free <= 0 or count <= 1:
        return
    units = round(excess * area * (count - 1) / free)
    room = count - max(standard + 1, minimum, 3) if small else standard - 1 - count
    change = min(units, max(0, room))
    if change:
        plan.update(initial_count=count, piece_count=count + (-change if small else change))


def shape_plan(scale, report, geometry, request):
    """Repartition a trapped triangular site or redistribute shared nodes."""
    bad = report.get("violations", [])
    if not scale or "custom_profile" in scale or not bad:
        return None
    from collections import Counter
    degree = Counter(owner for edge in geometry["edges"] for owner in edge["owners"])
    trapped = any(degree[item["id"]] < 4 for item in bad)
    walls = Counter(edge["owners"][0] for edge in geometry["edges"]
                    if len(edge["owners"]) == 1 and len(edge.get("points", ())) == 2)
    corner = any(degree[v["id"]] == 3 and walls[v["id"]] == 2 for v in bad)
    stock = any(not item["stock"] for item in bad)
    count = scale["piece_count"]
    # A three-contact owner is invalid regardless of the curve edge
    # count. More pressure on its coordinates cannot change its topology.
    # Keep the peak fixed and adjust the free field by at most one site.
    size = request.get("stone_scale","standard")
    minimum = max(3, request.get("boundary_min_count",0))
    # Splitting the available space across an extra site introduces
    # a new contact for triangular cells. The same capacity conflict
    # arises with simultaneous oversized and under-edged owners.
    low_edges = any(min(item.get("edges", [5])) < 5 for item in bad)
    # A very thin four-contact tip requires a new junction rather than
    # removing a supporting neighbor. Compare with the registered minimum.
    from planar_speed import default_minimum_width
    narrow_tip = any(degree[v["id"]] == 4 and v["width"] < default_minimum_width()
                     for v in bad)
    if corner:
        # Keep the requested count: exchange a wall interval for a shared edge.
        return dict(scale, shape_refit=True, whole_board_targets=True,
                    stock_pressure=stock, balance_nodes=True, corner_exchange=True)
    if trapped or (stock and low_edges) or narrow_tip:
        count += 1
    elif size == "small" and not stock:
        import math
        standard = math.ceil(request["area"]/scale["unit_mm"]**2)
        if count > max(minimum,standard+1):
            count -= 1
    return dict(scale, shape_refit=True, whole_board_targets=True,
                stock_pressure=stock, balance_nodes=True, piece_count=count,
                initial_count=scale["piece_count"], trapped_site=trapped)


def generate(folder):
    from planar_speed import phase
    phase(folder, "读取边界")
    request = json.loads((folder / "request.json").read_bytes())
    style = request["style"]
    from paving_controls import controls, apply_design, apply_joints
    options = controls(request)
    if request["version"] != "planar-v1" or (
            request.get("layout") != "reference" and options != controls({})):
        raise ValueError("Unsupported planar request")
    length, width = sorted(request["size"], reverse=True)
    x, y, count = _load_style_cases()[style]
    area = request["area"]
    plan = dict(net_stock_mm=[length, width], boundary_area_mm2=area,
                piece_count=round(area * count / (x * y)))
    scale = None
    if request.get("layout") == "reference":
        from stock_scale import plan_scale, audit_scale
        # The stock decides the size of the largest stone of the style, and
        # the size of the largest stone decides how many stones the field
        # holds. The style's own size ratios are a property of the picture
        # and do not change with that size, so the layout keeps the
        # interlocking of the accepted sample at every stock size.
        scale = plan_scale(style, request["reference"], area, (length, width))
        standard_count = scale["piece_count"]
        apply_design(scale, options, area)
        if "blank_variant" in request:
            scale["blank_repack"]=True
            if request["blank_variant"] and style=="C" and scale["piece_count"]>=10:
                scale["piece_count"]+=1
        if request.get("boundary_min_count", 0) > scale["piece_count"]:
            scale["stock_based_count"] = scale["piece_count"]
            scale["piece_count"] = request["boundary_min_count"]
        if "fidelity" in options:
            scale["fidelity"] = options["fidelity"]
        if "custom_sha" in options:
            profile = json.loads((folder/"custom-profile.json").read_bytes())
            if profile["sha256"] != options["custom_sha"]:
                raise ValueError("Custom profile mismatch")
            scale["custom_profile"] = profile
        if request.get("multi_region") and scale["piece_count"] <= 20:
            scale["whole_board_targets"] = True
        # Dense reference fields need room for the native curved rim and
        # the adjacent seams before their triple junctions become fixed.
        if (style in ("B","E") and request.get("stone_scale")=="small"
                and not request.get("multi_region") and not scale.get("custom_profile")):
            scale.update(balance_nodes=True, balance_contacts=True)
            if style == "E":
                scale.update(compact_owners=True, whole_board_targets=True)
        plan["piece_count"] = scale["piece_count"]
        (folder/"scale-plan.json").write_text(json.dumps(scale, indent=2))
    apply_limits(plan, dict(maximum_length_mm=length, maximum_width_mm=width))
    limits = folder / "limits.json"
    limits.write_text(json.dumps(plan["stone_limits"]))
    out = folder / "actual"
    attempts = []
    passed = False
    # A fixed-seed regression must record rejection, never substitute a neighbour.
    recovery_steps = () if os.getenv("NSS_FIXED_SEED_TEST") == "1" else SEED_RECOVERY
    for candidate in [request["seed"], *[request["seed"] + d for d in recovery_steps]]:
        if out.exists():
            shutil.rmtree(out)
        out.mkdir()
        recovery = candidate != request["seed"]
        if scale and request.get("multi_region") and "custom_profile" not in scale:
            scale["balance_nodes"] = bool(scale.get("balance_nodes") or recovery or scale.get("stock_based_count"))
        phase(folder, f"重试种子{candidate}" if recovery else "生成")
        try:
            ok = run(folder / "source.dxf", style, candidate, plan["piece_count"],
                     tuple(plan["generation_net_mm"]), out, limits, desktop=True,
                     reference_layout=request.get("layout") == "reference",
                     scale_plan=scale,
                     budget=RECOVERY_BUDGET_SECONDS if recovery
                     else EXECUTION_BUDGET_SECONDS)
        except ScoreCleanupError:
            raise
        except Exception as exc:
            # A region whose partition cannot be built fails here. The next
            # seed is a new partition of the same region, which is what the
            # frozen generator does when a hard gate rejects a seed.
            import traceback
            traceback.print_exc()
            attempts.append({"seed": candidate, "pass": False,
                             "error": type(exc).__name__,
                             "detail": str(exc)[:400],
                             "trace": traceback.format_exc()[-1200:]})
            continue
        attempt = {"seed": candidate, "pass": bool(ok)}
        report_path = out / "report.json"
        if not ok and report_path.is_file():
            diagnostics = folder / "failed-seeds"
            diagnostics.mkdir(exist_ok=True)
            saved = diagnostics / f"{candidate}-report.json"
            shutil.copyfile(report_path, saved)
            attempt["report"] = saved.relative_to(folder).as_posix()
            # Only the requested seed gets a constrained shared-node solve.
            # Keep the failed evidence, requested input and seed.
            geometry = out/"geometry.json"
            corrected = None
            if not recovery and scale and geometry.is_file():
                corrected = shape_plan(scale, json.loads(saved.read_bytes()),
                                       json.loads(geometry.read_bytes()), request)
            if corrected:
                alternate = folder/"shape-refit"
                alternate.mkdir()
                phase(folder, "按板形与荒料约束重排共享节点")
                try:
                    valid = run(folder/"source.dxf", style, candidate, corrected["piece_count"],
                                tuple(plan["generation_net_mm"]), alternate, limits, desktop=True,
                                reference_layout=True, scale_plan=corrected,
                                budget=RECOVERY_BUDGET_SECONDS)
                except ScoreCleanupError:
                    raise
                except (ValueError, TimeoutError) as exc:
                    (alternate/"failure.txt").write_text(str(exc),encoding="utf8")
                    valid = False
                attempt["shape_refit"] = bool(valid)
                if valid and json.loads((alternate/"report.json").read_bytes())["local_pass"]:
                    out.rename(folder/"before-shape")
                    alternate.rename(out)
                    scale = corrected
                    plan["piece_count"] = corrected["piece_count"]
                    (folder/"scale-plan.json").write_text(json.dumps(scale,indent=2))
                    attempt["pass"] = ok = True
        attempts.append(attempt)
        if ok:
            passed = True
            break
    if not passed:
        (folder / "seed-attempts.json").write_text(
            json.dumps(attempts, ensure_ascii=False, indent=2), encoding="utf-8")
        raise ValueError("Geometry failed")
    # A single misclassified board can move a small field outside its area
    # bands. Re-solve shared nodes for whole boards at the SAME accepted seed.
    # Never publish a failed refit or replace an already compliant layout.
    custom_refit = (scale and "custom_profile" in scale and scale["piece_count"] <= 40
                    and not scale.get("whole_board_targets"))
    region_refit = (scale and (request.get("multi_region") or request.get("boundary_features")) and "custom_profile" not in scale
                    and request.get("layout") == "reference")
    if ((custom_refit or region_refit)
            and json.loads((out/"report.json").read_bytes()).get("grade_distribution",{}).get("passed") is False):
        phase(folder, "按整板复核面积分布")
        alternate = folder/"area-refit"
        alternate.mkdir()
        # C uses the narrow grade transition. Additional compactness pressure
        # caused owner rejection on its measured curved profile.
        refit = dict(scale, whole_board_targets=True, compact_owners=style != "C")
        # Hole rims remove area and constrain the adjacent owners even at
        # standard scale. Feed the measured deficit back to the partition.
        perforated = bool(request.get("hole_count"))
        if region_refit and (perforated or scale.get("taper") or style not in ("D","E")
                             or options["stone_scale"] != "standard"):
            baseline = json.loads((out/"report.json").read_bytes())["grade_distribution"]
            refit["layout_feedback"] = baseline["area_share_delta"]
            if not scale.get("taper"):
                refit["balance_nodes"] = True
                refit["balance_contacts"] = bool(perforated or scale.get("balance_contacts") or scale.get("shape_refit"))
        if region_refit and scale.get("taper"):
            # The fixed end board cannot absorb any grade correction.
            # Compensate the free boards only, leaving validation unchanged.
            refit["compact_owners"] = False
        if (region_refit and perforated and style == "A" and options["stone_scale"] == "standard"
                and not scale.get("taper") and scale.get("placement") == "reference"):
            # The discrete hole solver already feeds back measured residuals.
            # Start it at the requested shares, with stock fit on every owner.
            refit.pop("layout_feedback", None)
            refit["fit_free_boards"] = True
        if (region_refit and style == "A" and options["stone_scale"] != "standard"
                and not scale.get("taper") and scale.get("placement") == "reference"):
            rebalance_scale(refit, standard_count, options["stone_scale"], area,
                            request.get("boundary_min_count", 0))
            refit["fit_free_boards"] = True
            # In a narrow field most owners touch the boundary. If the
            # scale leaves no spare count, use movable same-span contacts.
            if refit["piece_count"] == scale["piece_count"]:
                refit["balance_contacts"] = True
        try:
            valid = run(folder/"source.dxf",style,candidate,refit["piece_count"],
                        tuple(plan["generation_net_mm"]),alternate,limits,desktop=True,
                        reference_layout=True,scale_plan=refit,budget=EXECUTION_BUDGET_SECONDS)
            if valid:
                check = json.loads((alternate/"report.json").read_bytes())
                valid = check["local_pass"] and check["grade_distribution"]["passed"]
        except ScoreCleanupError:
            raise
        except (ValueError, TimeoutError) as exc:
            (alternate/"failure.txt").write_text(str(exc),encoding="utf8")
            valid = False
        if valid:
            out.rename(folder/"before-refit")
            alternate.rename(out)
            scale = refit
            plan["piece_count"] = scale["piece_count"]
            (folder/"scale-plan.json").write_text(json.dumps(scale,indent=2))
    if (scale and scale.get("placement") == "reference" and "custom_profile" not in scale
            and not scale.get("stock_based_count") and not scale.get("taper")
            and json.loads((out/"report.json").read_bytes()).get("grade_distribution", {}).get("passed")):
        from layout_mix import propose, metrics, improves
        mode = request.get("stone_scale", "standard")
        before = metrics(out, scale, style)
        trial = propose(scale, before, standard_count, mode, request.get("boundary_min_count", 0))
        if trial:
            alternate = folder/"mix-refit"
            alternate.mkdir()
            audit = dict(before=before, trial=trial, accepted=False)
            try:
                valid = run(folder/"source.dxf", style, candidate, trial["piece_count"],
                            tuple(plan["generation_net_mm"]), alternate, limits, desktop=True,
                            reference_layout=True, scale_plan=trial, budget=EXECUTION_BUDGET_SECONDS)
                if valid:
                    check = json.loads((alternate/"report.json").read_bytes())
                    if check["local_pass"] and check["grade_distribution"]["passed"]:
                        after = metrics(alternate, trial, style)
                        audit.update(after=after, accepted=improves(before, after, standard_count, mode))
            except ScoreCleanupError:
                raise
            except (ValueError, TimeoutError) as exc:
                audit["failure"] = str(exc)
            (folder/"mix.json").write_text(json.dumps(audit, indent=2))
            if audit["accepted"]:
                out.rename(folder/"before-mix")
                alternate.rename(out)
                scale = trial
                (folder/"scale-plan.json").write_text(json.dumps(scale, indent=2))
    if candidate != request["seed"]:
        # A recovered region says so. A region that passed on the requested
        # seed keeps its files byte for byte, so the recorded digests of the
        # handed-over regions stay valid.
        (folder / "seed-attempts.json").write_text(
            json.dumps(attempts, ensure_ascii=False, indent=2), encoding="utf-8")
        for name in ("geometry.json", "report.json"):
            path = out / name
            if not path.exists():
                continue
            data = json.loads(path.read_bytes())
            data["requested_seed"] = request["seed"]
            data["effective_seed"] = candidate
            data["seed_attempts"] = attempts
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                            encoding="utf-8")
    from shapely.geometry import LineString
    from regions import stone

    phase(folder, "石材编号")
    data = json.loads((out / "geometry.json").read_bytes())
    report = json.loads((out / "report.json").read_bytes())
    if data["style_sha"] != request["reference"] or not report["local_pass"]:
        raise ValueError("Style or geometry mismatch")
    ox, oy = data["origin_mm"]
    links = defaultdict(list)
    borders = set()
    seams = []
    for edge in data["edges"]:
        line = LineString([(x + ox, y + oy) for x, y in edge["points"]])
        for owner in edge["owners"]:
            links[owner].append(line)
        if len(edge["owners"]) == 1:
            borders.update(edge["owners"])
        else:
            seams.append(list(line.coords))
    faces = []
    # The stone count is the number of owners the layout really has. A
    # merge of two stones leaves one stone fewer, and the file has to
    # agree with the layout it describes.
    for owner in sorted({o for edge in data["edges"] for o in edge["owners"]}):
        result = stone(links[owner])
        polygon = result["face"]
        grade = result["grade"].value
        if result["hard"] or grade not in ("P", "M", "S"):
            raise ValueError("Invalid face")
        prefix = grade + ("w" if owner in borders else "")
        faces.append(dict(id=owner, number=f"R{request['region']}-{prefix}{owner+1:02d}",
                          grade=grade, ring=list(polygon.exterior.coords),
                          center=list(polygon.representative_point().coords[0])))
    deviations = data["joint_selection"].get("shared_seam_unresolved", [])
    recovered = candidate != request["seed"]
    distribution = report.get("grade_distribution")
    if distribution is not None:
        from collections import Counter
        counts = Counter(face["grade"] for face in faces)
        distribution["count_share"] = {key: counts[key] / len(faces) for key in "PMS"}
    try:
        joint_data = apply_joints(faces, seams, request)
    except ValueError as exc:
        (folder / "joint-error.json").write_text(json.dumps({
            "reason": str(exc), "mode": request.get("joint_mode")}), encoding="utf-8")
        raise
    (folder / "layout.json").write_text(json.dumps(dict(
        faces=faces, seams=seams, deviations=deviations, request=request, **joint_data,
        **({"grade_distribution": distribution} if distribution is not None else {}),
        **({"scale": audit_scale(scale, faces)} if scale else {}),
        origin=data["origin_mm"],
        **({"effective_seed": candidate, "seed_attempts": attempts}
           if recovered else {}),
        wall_spans=[
            (edge["nodes"], edge["source_interval"]) for edge in data["edges"]
            if len(edge["owners"]) == 1],
        production_released=False)), encoding="utf8")


if __name__ == "__main__":
    from score_cleanup import region_scores
    with region_scores():
        generate(Path(sys.argv[1]))
