"""Compare complete, already gated layouts at a single seed."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import json


def metrics(folder, scale, style):
    from shapely.geometry import LineString
    from regions import stone
    from stock_scale import audit_scale
    data = json.loads((folder/"geometry.json").read_bytes())
    profile = Path(__file__).resolve().parents[2]/"development/records/G0-FIVE-JUNCTIONS/profiles.json"
    ref = json.loads(profile.read_bytes())[style]
    links = defaultdict(list)
    pairs = set()
    for edge in data["edges"]:
        owners = edge["owners"]
        line = LineString(edge["points"])
        for owner in owners:
            links[owner].append(line)
        if len(owners) == 2:
            pairs.add(tuple(sorted(owners)))
    faces = {k: stone(lines)["face"] for k, lines in links.items()}
    a = {k: p.area for k, p in faces.items()}
    ratios = [max(a[i], a[j])/min(a[i], a[j]) for i, j in pairs]
    gap = audit_scale(scale, [dict(number=k, ring=list(p.exterior.coords))
                              for k, p in faces.items()])["remaining_mm"]
    feedback = {}
    if style in "ABDE" and len(a) > 40 and set(a) == set(range(len(a))):
        from planar_speed import both_counts
        feedback["board_room"] = [int(8-max(both_counts(faces[i]))) for i in range(len(a))]
        feedback["board_area"] = [a[i] for i in range(len(a))]
    return dict(**feedback, count=len(a), gap=gap, equal=sum(r <= 1.2 for r in ratios)/max(1,len(ratios)),
                error=abs(median(ratios or [1.])-ref["median_adjacent_ratio"]),
                deviations=len(data["joint_selection"].get("shared_seam_unresolved", [])))


def propose(scale, before, standard, mode, floor):
    count = before["count"]
    if mode == "large":
        count = min(count, round(.88*standard))
    elif mode == "small":
        count = max(count, round(1.15*standard))
    count = max(3, floor, count)
    if count > 40 and mode == "standard" and before["error"] > .02:
        trial = dict(scale, piece_count=count, mix_refit=True, continuous_mix=True, field_mix=True)
        if "board_room" in before and count == before["count"]:
            trial["board_feedback"] = (before["board_room"], before["board_area"])
        return trial
    if count == before["count"] and before["gap"] < .02*min(scale["stock_mm"]) and before["error"] < .15:
        return None
    # On full fields a single grade transition affects little area. Keep
    # continuous grade balancing to avoid pinning hundreds of owners.
    if count > 40 and not scale.get("whole_board_targets"):
        return dict(scale, piece_count=count, mix_refit=True, continuous_mix=True)
    return dict(scale, piece_count=count, mix_refit=True, whole_board_targets=True,
                balance_nodes=True, balance_contacts=True)


def improves(old, new, standard, mode):
    if new["deviations"] > old["deviations"] or new["gap"] > old["gap"]:
        return False
    if mode == "standard" and new["count"] != old["count"]:
        return False
    direction = {"large": -1, "small": 1, "standard": 0}[mode]
    delta = direction*(new["count"]-old["count"])
    if delta < 0 or new["equal"] > old["equal"] or new["error"] > old["error"]:
        return False
    return delta > 0 or new["gap"] < old["gap"] or new["error"] < old["error"]
