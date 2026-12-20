"""G5 fabrication index, detail sheets and statistics of a version.

A generated version holds one outline per stone. Two stones that share an
outline and a machining signature are cut from the same raw piece in the
same way, so they share one detail drawing. This module builds that index
from a generated version, writes the detail sheet, writes the numbering
index and reports the statistics. It reads the layout and never changes it.

Nothing here relaxes a gate of the generation. The index is a view of what
the engine produced, and it says so: every number it reports comes from
the outlines of the version it was given.
"""
from __future__ import annotations

import csv
import hashlib
from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from shapely.geometry import Polygon

LAYER_OUTLINE = "0A-景观主线"
LAYER_FILL = "OF-填充"
LAYER_LABEL = "0F-铺装编号"
LAYER_COLORS = {LAYER_OUTLINE: 4, LAYER_FILL: 251, LAYER_LABEL: 7}

# The rounding of an outline before it is compared with another one. A
# tenth of a millimetre is below the tolerance of the generation itself,
# so two outlines that agree to that rounding are the same shape for the
# workshop.
OUTLINE_DECIMALS = 1

# How many stone numbers a detail drawing lists next to its shape. The
# full list is in the numbering index; the drawing carries the count.
DETAIL_NUMBER_LIMIT = 24


def canonical_ring(ring: Iterable[Sequence[float]], decimals: int = OUTLINE_DECIMALS):
    """The outline in a form that does not depend on where it starts.

    Two stones with the same shape may list their corners in a different
    order or in the other direction. The outline is turned counter
    clockwise and started at its lowest corner, so the same shape always
    produces the same sequence. A corner that lies on the line between
    its two neighbours is dropped first: the same shape may be sampled
    with such a corner or without it, and it is still the same shape.
    """
    points = [(round(float(x), decimals), round(float(y), decimals))
              for x, y in ring]
    if len(points) > 1 and points[0] == points[-1]:
        points = points[:-1]
    if len(points) < 3:
        return tuple(points)
    points = _drop_collinear(points)
    area = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        area += x1 * y2 - x2 * y1
    if area < 0:
        points = list(reversed(points))
    start = min(range(len(points)), key=lambda i: points[i])
    return tuple(points[start:] + points[:start])


def _drop_collinear(points: List[Tuple[float, float]],
                    tolerance: float = 1e-3) -> List[Tuple[float, float]]:
    """Drop the corners that lie on the line between their neighbours."""
    if len(points) < 3:
        return list(points)
    kept = list(points)
    changed = True
    while changed and len(kept) > 3:
        changed = False
        result = []
        count = len(kept)
        for index in range(count):
            previous = kept[index - 1]
            current = kept[index]
            following = kept[(index + 1) % count]
            ax, ay = current[0] - previous[0], current[1] - previous[1]
            bx, by = following[0] - current[0], following[1] - current[1]
            length = (ax * ax + ay * ay) ** 0.5 * (bx * bx + by * by) ** 0.5
            if length <= 0:
                changed = True
                continue
            cross = abs(ax * by - ay * bx) / length
            if cross <= tolerance:
                changed = True
                continue
            result.append(current)
        kept = result
    return kept


def outline_key(ring: Iterable[Sequence[float]], decimals: int = OUTLINE_DECIMALS) -> str:
    """The digest of one outline."""
    canonical = canonical_ring(ring, decimals)
    payload = ";".join(f"{x:.4f},{y:.4f}" for x, y in canonical)
    return hashlib.sha256(payload.encode("utf8")).hexdigest()[:16]


def _enclosing(ring) -> Tuple[float, float]:
    """The length and the width of the smallest rectangle around a stone."""
    face = Polygon(ring)
    box = face.minimum_rotated_rectangle
    xs = list(box.exterior.coords)
    lengths = []
    for index in range(4):
        a, b = xs[index], xs[index + 1]
        lengths.append(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5)
    longest = max(lengths)
    shortest = min(lengths)
    return float(longest), float(shortest)


def _reference_table(geometry: Dict[str, Any]) -> Dict[str, Tuple[str, str, List]]:
    """Every edge of the layout, by its id, with its ends and its points."""
    table: Dict[str, Tuple[str, str, List]] = {}
    for seam in geometry.get("seams") or []:
        table[seam["id"]] = (seam["start_node_id"], seam["end_node_id"],
                             list(seam.get("coordinates") or []))
    for segment in geometry.get("boundary_segments") or []:
        table[segment["id"]] = (segment["start_node_id"], segment["end_node_id"],
                                 list(segment.get("coordinates") or []))
    return table


def _chain(edges: List[Tuple[str, str, List]]) -> List[List[float]]:
    """The closed outline of a face, from its directed edges.

    The edges of a face form a closed loop: every node of the loop has
    one edge that leaves it and one that enters it. The loop is walked
    from the first edge until it comes back to where it started.
    """
    if not edges:
        return []
    outgoing: Dict[str, Tuple[str, str, List]] = {}
    for start, end, points in edges:
        outgoing.setdefault(start, (start, end, points))
    start = edges[0][0]
    ring: List[List[float]] = []
    current = start
    visited = set()
    while current not in visited:
        visited.add(current)
        edge = outgoing.get(current)
        if edge is None:
            break
        _, end, points = edge
        for point in points:
            ring.append([float(point[0]), float(point[1])])
        current = end
        if current == start:
            break
    return ring


def region_faces(geometry: Dict[str, Any], region: Optional[int] = None,
                 counters: Optional[Dict[str, int]] = None
                 ) -> List[Dict[str, Any]]:
    """The stones of one region, with their outline, grade and number.

    The outline of a face is not stored as a ring: the layout stores the
    seams and the boundary segments, and every face says which of them
    bound it and in which direction. The ring is rebuilt from those, so
    the drawing and the index describe the same geometry.

    The construction number carries the region, so the numbers of a
    version are unique even when two regions hold the same shape.
    """
    table = _reference_table(geometry)
    faces: List[Dict[str, Any]] = []
    for face in geometry.get("faces") or []:
        directed = []
        for use in face.get("boundary_uses") or []:
            entry = table.get(use.get("reference_id"))
            if entry is None:
                continue
            begin, end, points = entry
            if float(use.get("direction", 1)) < 0:
                begin, end = end, begin
                points = list(reversed(points))
            directed.append((begin, end, points))
        ring = _chain(directed)
        if len(ring) < 3:
            continue
        area = abs(Polygon(ring).area)
        length, width = _enclosing(ring)
        faces.append({
            "id": face.get("id", ""),
            "region": region,
            "number_class": face.get("number_class", ""),
            "grade": face.get("area_grade", ""),
            "boundary_cut": bool(face.get("boundary_cut")),
            "edge_count": face.get("genuine_effective_edge_count"),
            "ring": ring,
            "area_mm2": area,
            "length_mm": length,
            "width_mm": width,
            "outline": outline_key(ring),
            "center": [Polygon(ring).centroid.x, Polygon(ring).centroid.y],
        })
    faces.sort(key=lambda item: (item["center"][1], item["center"][0]))
    # The number on the paving is the grade and a serial: P01, M01, S01.
    # The region and the cut flag stay in the index, where the workshop
    # needs them, and the plan carries only the number the eye reads.
    # The counters run through the whole version, so two regions never
    # carry the same number.
    if counters is None:
        counters = {}
    for face in faces:
        grade = (face["grade"] or "")[:1].upper() or "X"
        counters[grade] = counters.get(grade, 0) + 1
        face["number"] = f"{grade}{counters[grade]:02d}"
    return faces


# The height of the number written on the paving.  The number has to be
# readable on the drawing and it has to stay inside the stone it names, so
# it follows the size of the stone: a number on a large stone is larger,
# and a number on a small one is smaller but never larger than the stone.
NUMBER_HEIGHT_MIN_MM = 28.0
NUMBER_HEIGHT_MAX_MM = 70.0


def number_height(face) -> float:
    """The height of the number written on one stone.

    The number is written across the stone, so the width of the stone
    limits it: four characters of this size take about three times the
    height in width.  The size is then held between a floor that keeps the
    number readable on the drawing and a ceiling that keeps it from
    swallowing the stone.
    """
    width = float(face.get("width_mm") or 0.0)
    length = float(face.get("length_mm") or 0.0)
    if width <= 0 or length <= 0:
        return NUMBER_HEIGHT_MIN_MM
    across = min(width, length)
    characters = max(1, len(face.get("number") or "P01"))
    height = across / (3.2 * characters)
    return max(NUMBER_HEIGHT_MIN_MM, min(NUMBER_HEIGHT_MAX_MM, height))


def boundary_rings(geometry: Dict[str, Any]) -> List[List[List[float]]]:
    """The boundary of the region, as closed rings.

    The boundary is stored as the segments the engine sampled from the
    source curves. The segments are chained by their ends, so the outer
    contour and every hole come out as closed rings.
    """
    segments = []
    for segment in geometry.get("boundary_segments") or []:
        points = list(segment.get("coordinates") or [])
        if len(points) < 2:
            continue
        segments.append((segment.get("start_node_id"), segment.get("end_node_id"), points))
    remaining = list(segments)
    rings: List[List[List[float]]] = []
    while remaining:
        start, end, points = remaining.pop(0)
        ring = [list(point) for point in points]
        current = end
        guard = 0
        while current != start and guard < len(segments) + 1:
            guard += 1
            found = False
            for index, (begin, finish, candidate) in enumerate(remaining):
                if begin == current:
                    ring.extend(candidate[1:])
                    current = finish
                elif finish == current:
                    ring.extend(reversed(candidate)[1:])
                    current = begin
                else:
                    continue
                remaining.pop(index)
                found = True
                break
            if not found:
                break
        if len(ring) >= 3:
            rings.append(ring)
    return rings


def write_construction_dxf(regions: List[Dict[str, Any]], target: Path) -> Dict[str, Any]:
    """The construction drawing of the version: boundary, seams and numbers.

    The boundary is written as closed polylines on the site line layer,
    every shared seam is written once as an open polyline on the fill
    layer, and the stone numbers are written as text on the paving number
    layer. The numbers are the numbers of the index and of the detail
    drawings, so the three files describe the same stones.
    """
    import ezdxf
    from ezdxf.enums import TextEntityAlignment

    doc = ezdxf.new("R2018")
    doc.units = 4
    for name, color in LAYER_COLORS.items():
        if name in doc.layers:
            doc.layers.get(name).dxf.color = color
        else:
            doc.layers.new(name, dxfattribs={"color": color})
    space = doc.modelspace()
    seams = 0
    faces = 0
    counters: Dict[str, int] = {}
    for region in regions:
        geometry = region["geometry"]
        for ring in boundary_rings(geometry):
            space.add_lwpolyline(ring, close=True,
                                 dxfattribs={"layer": LAYER_OUTLINE})
        for seam in geometry.get("seams") or []:
            points = list(seam.get("coordinates") or [])
            if len(points) < 2:
                continue
            space.add_lwpolyline(points, close=False,
                                 dxfattribs={"layer": LAYER_FILL})
            seams += 1
        for face in region_faces(geometry, region.get("region"), counters):
            space.add_text(face["number"], height=number_height(face),
                           dxfattribs={"layer": LAYER_LABEL}).set_placement(
                face["center"], align=TextEntityAlignment.MIDDLE_CENTER)
            faces += 1
    doc.saveas(target)
    return {"faces": faces, "seams": seams, "path": str(target)}


def records_from_regions(regions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The stones of a version, from the region geometries of the result.

    This is the path of the application: the engine writes one result
    envelope per region and the geometry of every stone is rebuilt from
    it. The numbers, the grades and the outlines are the ones the engine
    produced.
    """
    records: List[Dict[str, Any]] = []
    counters: Dict[str, int] = {}
    for region in regions:
        records.extend(region_faces(region["geometry"], region.get("region"),
                                   counters))
    return records


def stone_records(layouts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One record per stone of the version.

    The record carries the construction number, the region, the grade, the
    outline and the measurements the workshop needs: the length and the
    width of the smallest rectangle around the stone and its area.
    """
    records: List[Dict[str, Any]] = []
    for index, layout in enumerate(layouts, 1):
        request = layout.get("request") or {}
        region = request.get("region", index)
        for face in layout.get("faces") or []:
            ring = face.get("ring") or []
            if len(ring) < 3:
                continue
            area = abs(Polygon(ring).area)
            length, width = _enclosing(ring)
            records.append({
                "number": face.get("number", ""),
                "region": region,
                "grade": face.get("grade", ""),
                "ring": [list(point) for point in ring],
                "area_mm2": area,
                "length_mm": length,
                "width_mm": width,
                "outline": outline_key(ring),
                "center": face.get("center", []),
            })
    return records


def shape_index(records: List[Dict[str, Any]],
                signature: Optional[Callable[[Dict[str, Any]], str]] = None
                ) -> "OrderedDict[Tuple[str, str], Dict[str, Any]]":
    """The unique shapes of the version and the stones that share them.

    A shape is an outline together with a machining signature. The
    signature says what the stone needs from the raw piece: the stock it
    is cut from, the finished thickness, the saw kerf and the allowance.
    Two stones with the same outline but a different signature are cut
    differently, so they keep their own detail drawing.
    """
    index: "OrderedDict[Tuple[str, str], Dict[str, Any]]" = OrderedDict()
    for record in records:
        mark = signature(record) if signature else ""
        record["signature"] = mark
        key = (record["outline"], mark)
        entry = index.get(key)
        if entry is None:
            entry = {
                "shape": record["outline"],
                "signature": mark,
                "ring": record["ring"],
                "area_mm2": record["area_mm2"],
                "length_mm": record["length_mm"],
                "width_mm": record["width_mm"],
                "grades": OrderedDict(),
                "numbers": [],
                "count": 0,
            }
            index[key] = entry
        entry["count"] += 1
        entry["numbers"].append(record["number"])
        entry["grades"][record["grade"]] = entry["grades"].get(record["grade"], 0) + 1
    for number, entry in enumerate(index.values(), 1):
        entry["code"] = f"D{number:03d}"
    return index


def statistics(records: List[Dict[str, Any]],
               index: "OrderedDict[Tuple[str, str], Dict[str, Any]]",
               stock: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The counts and the areas of the version, per region and per grade.

    The stock part is the raw piece every stone is cut from: the smallest
    rectangle around the stone, plus the saw kerf and the allowance that
    the workshop adds on every side. The stock figures are an estimate of
    what the raw material has to cover, not a nesting result.
    """
    kerf = float((stock or {}).get("kerf_mm") or 0.0)
    allowance = float((stock or {}).get("allowance_mm") or 0.0)
    per_region: "OrderedDict[Any, Dict[str, Any]]" = OrderedDict()
    per_grade: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
    total_area = 0.0
    total_stock = 0.0
    for record in records:
        region = per_region.setdefault(record["region"], {
            "count": 0, "area_mm2": 0.0, "stock_mm2": 0.0, "grades": OrderedDict()})
        grade = per_grade.setdefault(record["grade"], {"count": 0, "area_mm2": 0.0})
        raw_length = record["length_mm"] + 2 * (kerf + allowance)
        raw_width = record["width_mm"] + 2 * (kerf + allowance)
        stock_area = raw_length * raw_width
        region["count"] += 1
        region["area_mm2"] += record["area_mm2"]
        region["stock_mm2"] += stock_area
        region["grades"][record["grade"]] = region["grades"].get(record["grade"], 0) + 1
        grade["count"] += 1
        grade["area_mm2"] += record["area_mm2"]
        total_area += record["area_mm2"]
        total_stock += stock_area
    return {
        "stones": len(records),
        "shapes": len(index),
        "total_area_mm2": total_area,
        "total_stock_mm2": total_stock,
        "regions": per_region,
        "grades": per_grade,
        "kerf_mm": kerf,
        "allowance_mm": allowance,
    }


def machining_signature(stock: Optional[Dict[str, Any]] = None,
                        thickness_mm: Optional[float] = None) -> str:
    """The machining signature of one region.

    Two stones are cut the same way when they come from the same stock
    and have the same finished thickness. The kerf and the allowance are
    part of the stock record, so they are part of the signature.
    """
    stock = stock or {}
    parts = [
        str(stock.get("code") or stock.get("spec_id") or ""),
        str(stock.get("usable_l_mm") or ""),
        str(stock.get("usable_w_mm") or ""),
        str(stock.get("usable_h_mm") or ""),
        "" if thickness_mm is None else f"{float(thickness_mm):.3f}",
        f"{float(stock.get('kerf_mm') or 0.0):.3f}",
        f"{float(stock.get('allowance_mm') or 0.0):.3f}",
        str(stock.get("cutting_direction") or "unspecified"),
    ]
    return "|".join(parts)


def write_number_index(records: List[Dict[str, Any]],
                       index: "OrderedDict[Tuple[str, str], Dict[str, Any]]",
                       target: Path) -> Path:
    """The numbering index: every stone and the detail drawing it uses."""
    codes = {}
    for (outline, mark), entry in index.items():
        codes[(outline, mark)] = entry["code"]
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["编号", "区域", "等级", "大样号", "长度(mm)", "宽度(mm)",
                         "面积(mm2)", "轮廓摘要"])
        for record in records:
            writer.writerow([record["number"], record["region"], record["grade"],
                             codes.get((record["outline"], record.get("signature", "")), ""),
                             f"{record['length_mm']:.1f}", f"{record['width_mm']:.1f}",
                             f"{record['area_mm2']:.1f}", record["outline"]])
    return target


def write_statistics_csv(stats: Dict[str, Any], target: Path) -> Path:
    """The statistics of the version: per region, per grade and per shape."""
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["项目", "值"])
        writer.writerow(["石材总数", stats["stones"]])
        writer.writerow(["大样数量", stats["shapes"]])
        writer.writerow(["铺装面积(mm2)", f"{stats['total_area_mm2']:.1f}"])
        writer.writerow(["荒料需求估算(mm2)", f"{stats['total_stock_mm2']:.1f}"])
        writer.writerow(["锯缝(mm)", f"{stats['kerf_mm']:.3f}"])
        writer.writerow(["留边(mm)", f"{stats['allowance_mm']:.3f}"])
        writer.writerow([])
        writer.writerow(["区域", "块数", "面积(mm2)", "荒料估算(mm2)", "等级分布"])
        for region, row in stats["regions"].items():
            grades = "、".join(f"{k}:{v}" for k, v in row["grades"].items())
            writer.writerow([region, row["count"], f"{row['area_mm2']:.1f}",
                             f"{row['stock_mm2']:.1f}", grades])
        writer.writerow([])
        writer.writerow(["等级", "块数", "面积(mm2)"])
        for grade, row in stats["grades"].items():
            writer.writerow([grade, row["count"], f"{row['area_mm2']:.1f}"])
    return target


def write_detail_sheet(index: "OrderedDict[Tuple[str, str], Dict[str, Any]]",
                        target: Path, columns: int = 4) -> Path:
    """The detail sheet: every unique shape at its own size, with its count.

    The outlines are written on the site line layer and every annotation
    on the paving number layer, so the sheet uses the same layer
    convention as the plan drawing. The shapes are placed side by side in
    a grid, each one at its own size, and each one is labelled with its
    detail number, its size, its area, its grade and the stones that use
    it.
    """
    import ezdxf
    from ezdxf.enums import TextEntityAlignment

    entries = list(index.values())
    doc = ezdxf.new("R2018")
    doc.units = 4
    for name, color in LAYER_COLORS.items():
        if name in doc.layers:
            doc.layers.get(name).dxf.color = color
        else:
            doc.layers.new(name, dxfattribs={"color": color})
    space = doc.modelspace()
    margin = 400.0
    text_width = 2200.0
    cell_width = max([entry["length_mm"] for entry in entries] or [0.0]) + 2 * margin
    cell_height = (max([entry["width_mm"] for entry in entries] or [0.0])
                   + 2 * margin + 1400.0)
    for position, entry in enumerate(entries):
        column = position % columns
        row = position // columns
        base_x = column * (cell_width + text_width)
        base_y = -row * cell_height
        ring = entry["ring"]
        xs = [point[0] for point in ring]
        ys = [point[1] for point in ring]
        shift_x = base_x + margin - min(xs)
        shift_y = base_y + margin - min(ys)
        moved = [(x + shift_x, y + shift_y) for x, y in ring]
        space.add_lwpolyline(moved, close=True,
                             dxfattribs={"layer": LAYER_OUTLINE})
        grades = "、".join(f"{k}×{v}" for k, v in entry["grades"].items())
        numbers = entry["numbers"][:DETAIL_NUMBER_LIMIT]
        lines = [
            f"{entry['code']}  {entry['length_mm']:.0f}×{entry['width_mm']:.0f} mm",
            f"面积 {entry['area_mm2'] / 1_000_000:.4f} m²   {grades}",
            f"共 {entry['count']} 块",
        ]
        lines.extend(numbers)
        if len(entry["numbers"]) > DETAIL_NUMBER_LIMIT:
            lines.append(f"…… 其余 {len(entry['numbers']) - DETAIL_NUMBER_LIMIT} 块见编号索引")
        for index_line, text in enumerate(lines):
            space.add_text(text, height=90.0,
                           dxfattribs={"layer": LAYER_LABEL}).set_placement(
                (base_x + cell_width + 150.0, base_y + cell_height - 400.0
                 - index_line * 160.0), align=TextEntityAlignment.MIDDLE_LEFT)
    doc.saveas(target)
    return target
