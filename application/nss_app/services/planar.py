"""Versioned two-dimensional design input and audited plan DXF."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import ezdxf
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import polygonize_full, unary_union
from .generation import engine_path

ROOT = Path(__file__).resolve().parents[3]
LAYERS = {"0A-景观主线": 4, "OF-填充": 251, "0F-铺装编号": 7}
OUTLINE, JOINT, LABEL = LAYERS


def references():
    manifest = ROOT / "references/originals/MANIFEST.json"
    result = {}
    for entry in json.loads(manifest.read_bytes())["images"]:
        path = manifest.parent / entry["package_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("原图校验失败")
        result[entry["style_id"]] = (path, entry["sha256"])
    return result


class UnitConfirmationRequired(ValueError):
    """An unlabelled model needs an explicit scale before area calculations."""


def calculation_view(raw, confirmed_mm=False):
    """Keep the original project asset untouched, including dormant closing bulges."""
    from io import BytesIO, StringIO
    from ezdxf.recover import read
    doc, audit = read(BytesIO(raw))
    if audit.has_errors or audit.has_fixes:
        raise ValueError("文件需要修复，请在 CAD 中执行 AUDIT 后另存。")
    if doc.units == 0 and not confirmed_mm:
        raise UnitConfirmationRequired("此图没有声明单位。确认 1 个图形单位等于 1 毫米吗？")
    if doc.units not in (0, 4):
        raise ValueError("图纸声明了其他单位，请在 CAD 中按实际比例转换为毫米。")
    changed = doc.units == 0
    if changed:
        doc.units = 4
    for entity in doc.modelspace().query("LWPOLYLINE"):
        # A closed polyline already includes the last-to-first segment.
        # Remove only its zero-length tail. The preceding bulge owns the arc.
        if entity.closed:
            vertices = list(entity.get_points())
            while len(vertices) > 2 and vertices[0][:2] == vertices[-1][:2]:
                vertices.pop()
            if len(vertices) != len(entity):
                entity.set_points(vertices)
                changed = True
    if not changed:
        return raw
    stream = StringIO()
    doc.write(stream)
    return stream.getvalue().encode(doc.output_encoding, errors="dxfreplace")


def inspect(raw):
    engine_path()
    from multi_outer_source import partition_source_loops
    from ezdxf.path import make_path
    from io import BytesIO
    from ezdxf.recover import read
    doc, audit = read(BytesIO(raw))
    if audit.has_errors or audit.has_fixes or doc.units != 4:
        raise ValueError("请使用无损坏、单位为毫米的 DXF")
    regions = partition_source_loops(raw)["regions"]
    for region in regions:
        region["paths"] = [[(v.x, v.y) for v in make_path(doc.entitydb[h]).flattening(0.01)]
                           for h in region["entity_handles"]]
    return regions


def generate(raw, settings, output, seed, progress):
    engine = engine_path()
    from multi_outer_source import build_region_native_view
    regions = inspect(raw)
    styles = references()
    layouts = []
    for index, region in enumerate(regions, 1):
        progress(f"正在生成区域 {index} / {len(regions)}")
        folder = output / str(index)
        folder.mkdir(parents=True)
        source = build_region_native_view(raw, region["entity_handles"])
        (folder / "source.dxf").write_bytes(source)
        config = settings.get(str(index), settings["all"])
        request = dict(version="planar-v1", region=index, seed=seed, joint_mm=0,
                       reference=styles[config["style"]][1], style=config["style"],
                       size=config["size"], area=region["outer_area_mm2"] - region["hole_area_mm2"])
        (folder / "request.json").write_text(json.dumps(request))
        python = Path(sys.executable)
        if python.name.lower() == "pythonw.exe":
            python = python.with_name("python.exe")
        with (folder / "worker.log").open("wb") as log:
            result = subprocess.run([str(python), str(engine / "planar_worker.py"), str(folder)],
                                    stdout=log, stderr=subprocess.STDOUT, timeout=1020,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode:
            report = folder / "actual/report.json"
            if report.exists():
                data = json.loads(report.read_bytes())
                issues = data.get("violations", [])
                nodes = data.get("junctions", {})
                raise ValueError(f"区域 {index} 未通过检查，石材异常 {len(issues)} 块，"
                                 f"近四岔 {len(nodes.get('near', []))} 处，"
                                 f"交叉 {len(nodes.get('intersections', []))} 处。请调整尺寸或边界。")
            raise ValueError(f"区域 {index} 生成失败，请检查边界和荒料尺寸。上版已保留。")
        layouts.append(json.loads((folder / "layout.json").read_bytes()))
    return layouts


def export_plan(raw, layouts, target):
    """Publish only after reading back the exact file that will be installed.

    Quality is reported, not blocked. A plan with unresolved shared seams is
    still a readable drawing, so the operator is warned and decides whether to
    use it. Structural damage (missing region, wrong count, unreadable
    geometry, mismatched numbering) still stops the export because the file
    would be wrong rather than merely imperfect.
    """
    from io import BytesIO
    from ezdxf.recover import read
    from ezdxf.enums import TextEntityAlignment
    if not layouts:
        raise ValueError("没有可导出的铺装版本")
    warnings = []
    deviations = sum(len(layout.get("deviations") or []) for layout in layouts)
    if deviations:
        warnings.append(f"当前版本有 {deviations} 处未解析共享缝（分缝偏差），请自行核对后再用于后续工序")
    original, _ = read(BytesIO(raw))
    regions = inspect(raw)
    if len(layouts) != len(regions):
        raise ValueError("区域数量不匹配")
    doc = ezdxf.new("R2010", units=4)
    for layer, color in LAYERS.items():
        doc.layers.add(layer, color=color)
    space = doc.modelspace()
    rings = []
    for entity in original.modelspace():
        if (entity.dxftype() != "LWPOLYLINE" or not entity.closed or entity.has_arc
                or entity.dxf.elevation or tuple(entity.dxf.extrusion) != (0, 0, 1)):
            raise ValueError("当前编号导出支持闭合直边轻量多段线。曲线和其他实体仅供预览。")
        ring = list(entity.get_points("xy"))
        rings.append(ring)
        space.add_lwpolyline(ring, close=True, dxfattribs={"layer": OUTLINE})
    seams = [edge for layout in layouts for edge in layout["seams"]]
    faces = [face for layout in layouts for face in layout["faces"]]
    for edge in seams:
        space.add_lwpolyline(edge, dxfattribs={"layer": JOINT})
    for face in faces:
        space.add_text(face["number"], height=22, dxfattribs={"layer": LABEL}).set_placement(
            face["center"], align=TextEntityAlignment.MIDDLE_CENTER)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        path = Path(temp) / "plan.dxf"
        doc.saveas(path)
        check = ezdxf.readfile(path)
        try:
            _audit_export(check, rings, seams, faces, layouts)
        except Exception as exc:
            if not deviations:
                raise
            warnings.append(f"导出文件未通过一致性检查：{exc}。存在未解析共享缝，请自行核对后再使用。")
        os.replace(path, target)
        return {"faces": len(faces), "seams": len(seams), "deviations": deviations,
                "warnings": warnings}


def _audit_export(check, rings, seams, faces, layouts):
    """Check the file that will be installed against the source geometry."""
    if check.units != 4 or any(check.layers.get(k).color != v for k, v in LAYERS.items()):
        raise ValueError("单位或图层回读不一致")
    boundary, joints, labels = ([e for e in check.modelspace() if e.dxf.layer == layer]
                                for layer in LAYERS)
    if (len(labels) != len(faces) or len({e.dxf.text for e in labels}) != len(faces)
            or len(boundary) != len(rings) or len(joints) != len(seams)):
        raise ValueError("编号或几何数量不一致")
    lines = []
    for entity, ring in zip(boundary, rings):
        if not entity.closed or list(entity.get_points("xy")) != ring:
            raise ValueError("外轮廓回读不一致")
        lines.append(LineString(ring + ring[:1]))
    for entity, edge in zip(joints, seams):
        coords = list(entity.get_points("xy"))
        if entity.closed or coords != list(map(tuple, edge)):
            raise ValueError("分缝回读不一致")
        lines.append(LineString(coords))
    from shared_seam_runtime import thresholds, seam_quality
    offset = 0
    for layout in layouts:
        style = layout["request"]["style"]
        rules = thresholds(style)
        for entity in joints[offset:offset + len(layout["seams"])]:
            metrics = seam_quality.seam_metrics(list(entity.get_points("xy")), rules, style)
            if not metrics["passed"]:
                raise ValueError("回读发现不合格的内部共享缝")
        offset += len(layout["seams"])
    network = unary_union(lines)
    polygons, cuts, dangles, invalid = polygonize_full(network)
    if (abs(network.length - sum(line.length for line in lines)) > 1e-6
            or not all(g.is_empty for g in (cuts, dangles, invalid))):
        raise ValueError("检测到重线、断线或未闭合区域")
    domain = Polygon()
    for ring in rings:
        domain = domain.symmetric_difference(Polygon(ring))
    cells = [p for p in polygons.geoms if domain.contains(p.representative_point())]
    if len(cells) != len(faces) or domain.symmetric_difference(unary_union(cells)).area > 1e-5:
        raise ValueError("填充区域与原边界不一致")
    from shapely import STRtree
    tree = STRtree(cells)
    seen = set()
    for label, face in zip(labels, faces):
        ids = tree.query(Point(label.dxf.align_point.xy), predicate="within")
        if (label.dxf.text != face["number"] or len(ids) != 1 or ids[0] in seen
                or cells[ids[0]].symmetric_difference(Polygon(face["ring"])).area > 1e-5):
            raise ValueError("石材编号与实际围合轮廓不匹配")
        seen.add(ids[0])
