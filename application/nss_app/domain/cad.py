"""DXF import, unit confirmation and protected-boundary normalization.

The original CAD file is never modified. Normalized rings are derivatives with
entity provenance; native parameter-domain mapping remains NOT VERIFIED until
the Codex G2/G3 CAD adapter is available (G1 ENGINE-API §2.2).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

Point = Tuple[float, float]

UNIT_TO_MM = {
    "mm": 1.0,
    "cm": 10.0,
    "m": 1000.0,
    "inch": 25.4,
    "ft": 304.8,
    "yd": 914.4,
}
INSUNITS_TO_UNIT = {
    1: "inch", 2: "ft", 4: "mm", 5: "cm", 6: "m", 8: "inch", 9: "inch", 10: "yd",
    14: "cm", 15: "m", 16: "m", 17: "m",
}


class UnitAmbiguous(ValueError):
    def __init__(self, detected: str) -> None:
        super().__init__(f"CAD 单位不明确（INSUNITS={detected}），必须由用户确认后导入")
        self.detected = detected


class DxfReadError(ValueError):
    pass


@dataclass
class BoundaryDraft:
    source_units: str
    scale: float
    rings: List[Dict[str, Any]] = field(default_factory=list)
    issues: List[Dict[str, str]] = field(default_factory=list)
    unsupported_entities: List[str] = field(default_factory=list)
    entity_count: int = 0
    layer_summary: Dict[str, int] = field(default_factory=dict)
    detected_insunits: int = 0

    def to_boundary(self, boundary_id: str, source_asset_id: Optional[str]) -> Dict[str, Any]:
        status = "FAIL" if any(i.get("severity") == "error" for i in self.issues) else "PASS"
        return {
            "boundary_id": boundary_id,
            "source_asset_id": source_asset_id,
            "source_units": self.source_units,
            "transform": [[self.scale, 0, 0], [0, self.scale, 0], [0, 0, 1.0]],
            "rings": self.rings,
            "issues": self.issues,
            "unsupported_entities": self.unsupported_entities,
            "validation": status,
        }


@dataclass
class _Segment:
    points: List[Point]
    handle: str
    layer: str
    kind: str


def _dist(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _signed_area(points: Sequence[Point]) -> float:
    s = 0.0
    for a, b in zip(points, list(points[1:]) + [points[0]]):
        s += a[0] * b[1] - b[0] * a[1]
    return s / 2.0


def point_in_polygon(p: Point, poly: Sequence[Point]) -> bool:
    inside = False
    x, y = p
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xhit = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xhit:
                inside = not inside
    return inside


def _orient(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _segments_cross(a: Point, b: Point, c: Point, d: Point, eps: float) -> bool:
    o1, o2, o3, o4 = _orient(a, b, c), _orient(a, b, d), _orient(c, d, a), _orient(c, d, b)
    if ((o1 > eps and o2 < -eps) or (o1 < -eps and o2 > eps)) and ((o3 > eps and o4 < -eps) or (o3 < -eps and o4 > eps)):
        return True
    return False


def _self_intersections(points: Sequence[Point], eps: float) -> int:
    n = len(points)
    count = 0
    for i in range(n):
        a, b = points[i], points[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            c, d = points[j], points[(j + 1) % n]
            if _segments_cross(a, b, c, d, eps):
                count += 1
    return count


def _chain_segments(segments: List[_Segment], tol: float, issues: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    rings: List[Dict[str, Any]] = []
    used = [False] * len(segments)

    for idx, seg in enumerate(segments):
        if used[idx] or len(seg.points) < 2:
            continue
        pts = list(seg.points)
        handles = [seg.handle] * len(pts)
        layers = [seg.layer]
        used[idx] = True
        closed = _dist(pts[0], pts[-1]) <= tol
        if closed:
            pts = pts[:-1]
            handles = handles[:-1]

        changed = True
        while changed and not closed:
            changed = False
            for j, other in enumerate(segments):
                if used[j] or not other.points:
                    continue
                op = list(other.points)
                # forward join
                if _dist(pts[-1], op[0]) <= tol:
                    pts.extend(op[1:])
                    handles.extend([other.handle] * (len(op) - 1))
                    layers.append(other.layer)
                    used[j] = True
                    changed = True
                elif _dist(pts[-1], op[-1]) <= tol:
                    pts.extend(list(reversed(op[:-1])))
                    handles.extend([other.handle] * (len(op) - 1))
                    layers.append(other.layer)
                    used[j] = True
                    changed = True
                # backward join
                elif _dist(pts[0], op[-1]) <= tol:
                    pts = op[:-1] + pts
                    handles = [other.handle] * (len(op) - 1) + handles
                    layers.append(other.layer)
                    used[j] = True
                    changed = True
                elif _dist(pts[0], op[0]) <= tol:
                    pts = list(reversed(op[1:])) + pts
                    handles = [other.handle] * (len(op) - 1) + handles
                    layers.append(other.layer)
                    used[j] = True
                    changed = True
                if changed:
                    break
            if _dist(pts[0], pts[-1]) <= tol:
                closed = True
                pts = pts[:-1]
                handles = handles[:-1]

        if len(pts) < 3:
            issues.append({"severity": "error", "code": "DEGENERATE_RING", "message": "退化的轮廓（少于3点）"})
            continue
        if not closed:
            issues.append({"severity": "error", "code": "OPEN_RING", "message": f"存在未闭合轮廓，起点 {seg.handle}，终点与起点距离 {_dist(pts[0], pts[-1]):.4g} 源单位"})
        rings.append({"points": pts, "source_handles": handles, "source_kinds": [seg.kind], "layers": sorted(set(layers))})

    # duplicate rings
    for i in range(len(rings)):
        for j in range(i + 1, len(rings)):
            a, b = rings[i]["points"], rings[j]["points"]
            if len(a) == len(b) and all(_dist(p, q) <= tol for p, q in zip(a, b)):
                issues.append({"severity": "error", "code": "DUPLICATE_RING", "message": "检测到重复轮廓"})
    return rings


def _classify_rings(rings: List[Dict[str, Any]], scale: float, issues: List[Dict[str, str]]) -> None:
    scaled: List[List[Point]] = [[(p[0] * scale, p[1] * scale) for p in r["points"]] for r in rings]
    areas = [_signed_area(p) for p in scaled]
    abs_area = [abs(a) for a in areas]
    order = sorted(range(len(rings)), key=lambda i: abs_area[i], reverse=True)
    outer_indices: set[int] = set()
    parent: Dict[int, Optional[int]] = {}
    for i in range(len(rings)):
        parents = [j for j in order if j != i and abs_area[j] > abs_area[i] and point_in_polygon(scaled[i][0], scaled[j])]
        parent[i] = parents[-1] if parents else None
        if not parents:
            outer_indices.add(i)

    if not outer_indices:
        issues.append({"severity": "error", "code": "NO_OUTER_RING", "message": "未识别到外部闭合边界"})

    obstacle_words = ("tree", "column", "pit", "obstacle", "树池", "柱", "障碍")
    for i, ring in enumerate(rings):
        if i in outer_indices:
            role = "outer"
        else:
            p = parent.get(i)
            meta = " ".join(str(ring.get(k, "")) for k in ("layers", "layer", "name", "source_kinds")).lower()
            role = "obstacle" if any(w in meta for w in obstacle_words) else "hole"
            if p is not None and p not in outer_indices:
                issues.append({"severity": "warning", "code": "NESTED_RING", "message": "嵌套层级超过一层，需人工确认内环用途"})
        ring["role"] = role
        ring["area_mm2"] = abs_area[i]
        ring["orientation"] = "ccw" if areas[i] > 0 else "cw"
        if role == "outer" and areas[i] < 0:
            ring["points"] = list(reversed(ring["points"]))
            ring["orientation"] = "ccw"
        elif role != "outer" and areas[i] > 0:
            ring["points"] = list(reversed(ring["points"]))
            ring["orientation"] = "cw"
        if abs_area[i] < 1000.0:
            issues.append({"severity": "warning", "code": "TINY_REGION", "message": f"极小闭合区域 {abs_area[i]:.1f} mm²，请确认是否为有效铺装区域"})


def _check_self_intersections(rings: List[Dict[str, Any]], scale: float, issues: List[Dict[str, str]]) -> None:
    eps = 1e-9
    for idx, ring in enumerate(rings):
        pts = [(p[0] * scale, p[1] * scale) for p in ring["points"]]
        if len(pts) > 2000:
            issues.append({"severity": "warning", "code": "SELF_TEST_SAMPLED", "message": f"轮廓 {idx} 顶点超过2000，自交检测抽样"})
            pts = pts[:: max(1, len(pts) // 2000)]
        if _self_intersections(pts, eps):
            issues.append({"severity": "error", "code": "SELF_INTERSECTION", "message": f"轮廓 {idx} 存在自交"})


def _parse_with_ezdxf(path: Path) -> tuple[List[_Segment], int, Dict[str, int], List[str], int]:
    import ezdxf  # type: ignore

    try:
        doc = ezdxf.readfile(str(path))
    except Exception as exc:  # noqa: BLE001 - external library errors vary
        raise DxfReadError(f"DXF 读取失败：{exc}") from exc
    insunits = int(doc.header.get("$INSUNITS", 0) or 0)
    segments: List[_Segment] = []
    unsupported: List[str] = []
    layers: Dict[str, int] = {}
    count = 0

    for entity in doc.modelspace():
        count += 1
        dxftype = entity.dxftype()
        layer = getattr(entity.dxf, "layer", "0")
        layers[layer] = layers.get(layer, 0) + 1
        handle = getattr(entity.dxf, "handle", f"{dxftype}-{count}")
        pts: List[Point] = []
        try:
            if dxftype == "LWPOLYLINE":
                pts = [(float(p[0]), float(p[1])) for p in entity.get_points("xy")]
                if bool(entity.closed) and pts:
                    pts.append(pts[0])
            elif dxftype == "POLYLINE":
                pts = [(float(v.dxf.location.x), float(v.dxf.location.y)) for v in entity.vertices]
                if bool(entity.is_closed) and pts:
                    pts.append(pts[0])
            elif dxftype == "LINE":
                s, e = entity.dxf.start, entity.dxf.end
                pts = [(float(s.x), float(s.y)), (float(e.x), float(e.y))]
            elif dxftype in ("ARC", "CIRCLE", "ELLIPSE", "SPLINE"):
                flattened = list(entity.flattening(0.5))
                pts = [(float(v.x), float(v.y)) for v in flattened]
                if dxftype == "CIRCLE" and pts:
                    pts.append(pts[0])
            else:
                unsupported.append(dxftype)
        except Exception:  # pragma: no cover - depends on source file
            unsupported.append(dxftype)
        if len(pts) >= 2:
            segments.append(_Segment(pts, str(handle), str(layer), dxftype))
    return segments, count, layers, unsupported, insunits


def _parse_minimal_dxf(path: Path) -> tuple[List[_Segment], int, Dict[str, int], List[str], int]:
    """Dependency-free R12 fallback supporting LINE and POLYLINE/LWPOLYLINE."""
    raw = path.read_text(encoding="utf-8", errors="replace").splitlines()
    pairs: List[Tuple[str, str]] = []
    for i in range(0, len(raw) - 1, 2):
        pairs.append((raw[i].strip(), raw[i + 1].strip()))
    segments: List[_Segment] = []
    unsupported: List[str] = []
    layers: Dict[str, int] = {}
    insunits = 0
    in_entities = False
    idx = 0
    count = 0
    while idx < len(pairs):
        code, value = pairs[idx]
        if code == "2" and value == "ENTITIES":
            in_entities = True
        if code == "9" and value == "$INSUNITS" and idx + 1 < len(pairs):
            try:
                insunits = int(pairs[idx + 1][1])
            except ValueError:
                pass
        if in_entities and code == "0" and value in ("LINE", "LWPOLYLINE", "POLYLINE"):
            kind = value
            idx += 1
            data: Dict[str, List[str]] = {}
            while idx < len(pairs) and pairs[idx][0] != "0":
                data.setdefault(pairs[idx][0], []).append(pairs[idx][1])
                idx += 1
            count += 1
            layer = data.get("8", ["0"])[0]
            layers[layer] = layers.get(layer, 0) + 1
            if kind == "LINE" and "10" in data and "20" in data and "11" in data and "21" in data:
                pts = [(float(data["10"][0]), float(data["20"][0])), (float(data["11"][0]), float(data["21"][0]))]
                segments.append(_Segment(pts, f"LINE-{count}", layer, kind))
            elif kind in ("LWPOLYLINE", "POLYLINE"):
                xs, ys = data.get("10", []), data.get("20", [])
                pts = [(float(x), float(y)) for x, y in zip(xs, ys)]
                closed = "1" in data.get("70", ["0"])[0]
                if closed and pts:
                    pts.append(pts[0])
                if len(pts) >= 2:
                    segments.append(_Segment(pts, f"{kind}-{count}", layer, kind))
            continue
        if in_entities and code == "0" and value not in ("VERTEX", "SEQEND", "ENDSEC", ""):
            if value not in unsupported:
                unsupported.append(value)
        idx += 1
    return segments, count, layers, unsupported, insunits


def parse_dxf(path: str | Path, unit_choice: Optional[str] = None) -> BoundaryDraft:
    """Parse DXF into normalized boundary rings in project millimetres."""
    p = Path(path)
    if not p.is_file():
        raise DxfReadError(f"DXF 文件不存在：{p}")
    try:
        segments, count, layers, unsupported, insunits = _parse_with_ezdxf(p)
        engine = "ezdxf"
    except ImportError:
        segments, count, layers, unsupported, insunits = _parse_minimal_dxf(p)
        engine = "minimal-r12-fallback"

    if unit_choice:
        if unit_choice not in UNIT_TO_MM:
            raise DxfReadError(f"未知单位：{unit_choice}")
        units = unit_choice
    else:
        units = INSUNITS_TO_UNIT.get(insunits, "")
        if not units:
            raise UnitAmbiguous(str(insunits))
    scale = UNIT_TO_MM[units]

    issues: List[Dict[str, str]] = []
    rings = _chain_segments(segments, max(1e-7, 1e-6 * scale), issues)
    _check_self_intersections(rings, scale, issues)
    _classify_rings(rings, scale, issues)
    if unsupported:
        issues.append({"severity": "warning", "code": "UNSUPPORTED_ENTITIES", "message": f"未转换实体：{', '.join(sorted(set(unsupported)))}"})
    layers_summary = dict(layers)
    layers_summary["__parser__"] = engine
    return BoundaryDraft(
        source_units=units,
        scale=scale,
        rings=rings,
        issues=issues,
        unsupported_entities=sorted(set(unsupported)),
        entity_count=count,
        layer_summary=layers_summary,
        detected_insunits=insunits,
    )
