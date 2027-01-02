"""Versioned two-dimensional design input and audited plan DXF."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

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


def drawing_source(path):
    """Stage only one DWG. Never export over or modify the source file."""
    path = Path(path)
    if path.suffix.lower() != ".dwg":
        return path, path.read_bytes()
    from ezdxf.addons import odafc
    if not odafc.is_installed():
        raise ValueError("未检测到 ODA File Converter。请用 CAD 另存为 DXF 后导入。")
    with tempfile.TemporaryDirectory(prefix="nss-cad-") as temp:
        source = Path(temp)/"source.dwg"
        source.write_bytes(path.read_bytes())
        dest = Path(temp)/"converted.dxf"
        odafc.convert(source,dest,version="R2018",audit=False)
        raw = dest.read_bytes()
        if not raw:
            raise ValueError("DWG 转换未生成有效 DXF。")
        return path.with_suffix(".dxf"), raw


BLOCK_LAYER = "图块内 / "


def drawing_layers(raw):
    from io import BytesIO
    from collections import Counter
    from ezdxf.recover import read
    doc, audit = read(BytesIO(raw))
    if audit.has_errors or audit.has_fixes:
        raise ValueError("图纸需要修复")
    layers = {}
    for e in doc.modelspace():
        layers.setdefault(e.dxf.layer, Counter())[e.dxftype()] += 1
        if e.dxftype() == "INSERT":
            try:
                children = list(_block_parts(e))
            except ValueError:
                continue  # still selectable as a whole, or explicitly excluded
            for child in children:
                layers.setdefault(BLOCK_LAYER + child.dxf.layer, Counter())[child.dxftype()] += 1
    return layers


def _block_parts(insert, ancestors=()):
    """Expand only exact planar similarities, never approximate a curve."""
    name = insert.dxf.name
    block = insert.block()
    if block is None or block.block.is_xref or block.block.is_xref_overlay:
        raise ValueError(f"图块 {name} 缺少本地定义，请先绑定外部参照")
    if name.casefold() in ancestors or len(ancestors) >= 32:
        raise ValueError("图块嵌套过深或存在循环引用")
    if insert.has_extension_dict and "ACAD_FILTER" in insert.get_extension_dict():
        raise ValueError(f"图块 {name} 有裁剪信息，请先提取可见边界")
    if (insert.dxf.xscale <= 0 or insert.dxf.xscale != insert.dxf.yscale
            or tuple(insert.dxf.extrusion) != (0, 0, 1)):
        raise ValueError(f"图块 {name} 需要正向等比二维变换，请先分解该图块")
    def reject(entity, reason):
        raise ValueError(f"图块 {name} 无法无损展开 {entity.dxftype()}，{reason}")
    for instance in insert.multi_insert() if insert.mcount > 1 else [insert]:
        for child in instance.virtual_entities(skipped_entity_callback=reject):
            if child.dxf.layer == "0":
                child.dxf.layer = insert.dxf.layer
            if child.dxftype() == "INSERT":
                yield from _block_parts(child, ancestors + (name.casefold(),))
            else:
                yield child


def calculation_view(raw, confirmed_mm=False, *, layers=None, excluded=()):
    """Keep the original project asset untouched, including dormant closing bulges."""
    from io import BytesIO, StringIO
    from ezdxf.recover import read
    doc, audit = read(BytesIO(raw))
    if audit.has_errors or audit.has_fixes:
        raise ValueError("文件需要修复，请在 CAD 中执行 AUDIT 后另存。")
    # Project convention: one drawing unit is one millimetre, irrespective
    # of stale INSUNITS flags. The original asset remains byte-for-byte.
    changed = doc.units != 4
    if changed:
        doc.units = 4
    space = doc.modelspace()
    partial = {}
    if layers is not None:
        wanted = set(layers)
        available = {e.dxf.layer for e in space}
        nested = {k for k in wanted if k.startswith(BLOCK_LAYER)}
        for e in list(space):
            if e.dxf.layer in wanted:
                continue
            if nested and e.dxftype() == "INSERT":
                try:
                    parts = list(_block_parts(e))
                except ValueError:
                    # Never partially import an unreadable block.
                    if e.dxf.handle not in excluded:
                        raise
                    continue  # remove by handle in the exclusion pass below
                keys = [BLOCK_LAYER + part.dxf.layer for part in parts]
                available.update(keys)
                selected = [part for part,k in zip(parts, keys) if k in wanted]
                if selected:
                    partial[e.dxf.handle] = selected
                    continue
            space.delete_entity(e)
            changed = True
        if not wanted or not (wanted - nested) <= available:
            raise ValueError("请勾选图中存在的边界图层")
        if nested - available and not nested <= set(drawing_layers(raw)):
            raise ValueError("所选图块内部图层已不存在，请重新选择")
    if excluded:
        handles = set(excluded)
        if not handles <= {e.dxf.handle for e in space}:
            raise ValueError("排除编号不在已选图层中，请核对图层及实体编号")
        for entity in list(space):
            if entity.dxf.handle in handles:
                space.delete_entity(entity)
                changed = True
        if not len(space):
            raise ValueError("已排除全部实体，请保留完整边界")
    for insert in list(space.query("INSERT")):
        parts = partial.get(insert.dxf.handle) or list(_block_parts(insert))
        if not parts:
            raise ValueError("图块为空或无法读取")
        for part in parts:
            space.add_entity(part)
        space.delete_entity(insert)
        changed = True
    # Legacy planar POLYLINE uses child vertices. Keep the original entity,
    # elevation, extrusion and the outgoing arc on the retained vertex.
    for entity in space.query("POLYLINE"):
        if not entity.is_2d_polyline or entity.dxf.flags & 6:
            continue
        vertices = list(entity.vertices)
        if len(vertices) < 3 or any(v.dxf.flags for v in vertices):
            continue
        keep = [v for v, nxt in zip(vertices, vertices[1:])
                if v.dxf.location != nxt.dxf.location or v.dxf.bulge != 0] + vertices[-1:]
        if len(keep) < 3:
            continue
        if len(keep) >= 4 and keep[0].dxf.location == keep[-1].dxf.location:
            if not entity.is_closed:
                entity.close()
                changed = True
            keep.pop()
        if len(keep) != len(vertices):
            entity.vertices[:] = keep
            for vertex in vertices:
                if vertex not in keep:
                    doc.entitydb.delete_entity(vertex)
            changed = True
    for entity in doc.modelspace().query("LWPOLYLINE"):
        # A closed polyline already includes the last-to-first segment.
        # Remove only its zero-length tail. The preceding bulge owns the arc.
        vertices = list(entity.get_points())
        # Only a zero-length straight segment is redundant. Keep the
        # following vertex with its outgoing bulge and start/end widths.
        compact = [v for v, nxt in zip(vertices, vertices[1:])
                   if v[:2] != nxt[:2] or v[4] != 0] + vertices[-1:]
        if len(compact) >= 3 and len(compact) != len(vertices):
            vertices = compact
            entity.set_points(vertices)
            changed = True
        if len(vertices) >= 4 and vertices[0][:2] == vertices[-1][:2] and not entity.closed:
            entity.closed = True
            changed = True
        if entity.closed:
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
    # Text and dimension annotations are not contour segments. Keep
    # every possible boundary entity, including open and unsupported ones.
    handles = [e.dxf.handle for e in doc.modelspace()
               if e.dxftype() not in {"TEXT", "MTEXT", "DIMENSION", "LEADER", "MULTILEADER"}]
    if not handles:
        raise ValueError("图纸中没有可识别的边界实体")
    try:
        regions = partition_source_loops(raw, entity_handles=handles, include_paths=True)["regions"]
    except ValueError as exc:
        reason = {
            "OPEN_OR_BRANCHED_CONTOUR": "存在断口或分叉，请检查端点和多余线段",
            "LOOP_INVALID": "轮廓自交或面积为零",
            "RINGS_INTERSECT_OR_UNRESOLVED": "轮廓相交、相切或距离过小",
            "ZERO_SPAN": "存在零长度线段",
        }.get(getattr(exc, "code", None))
        def identify(handles):
            return "、".join(f"{doc.entitydb[h].dxf.layer} 层 #{h}" for h in handles[:3])
        if hasattr(exc, "defects"):
            lines = []
            for (x, y), degree, owners in exc.defects[:3]:
                kind = "断口" if degree == 1 else f"{degree} 向分叉"
                lines.append(f"{kind} {identify(owners)}  X={x:.5f}  Y={y:.5f}")
            reason = f"{reason}（共 {len(exc.defects)} 处，单位 mm）。" + "  /  ".join(lines)
        if hasattr(exc, "invalid_ring"):
            owners, detail = exc.invalid_ring
            location = detail[detail.index("["):] if "[" in detail else ""
            reason = f"{reason}。{identify(owners)}  {location}"
        if getattr(exc, "code", None) == "RINGS_INTERSECT_OR_UNRESOLVED":
            reason += "。" + str(exc).split(" at ")[-1]
        if str(exc).startswith("Unsupported contour entity "):
            kind = str(exc).split()[-1]
            reason = f"暂不支持 {kind}，请按图层排除该实体或在 CAD 中转换为二维轮廓"
        if reason:
            raise ValueError(reason) from exc
        raise
    for region in regions:
        if "paths" in region:
            continue
        region["paths"] = [[(v.x, v.y) for v in make_path(doc.entitydb[h]).flattening(0.01)]
                           for h in region["entity_handles"]]
    return regions


def measure_linework(path, digest):
    from importlib.util import spec_from_file_location, module_from_spec
    from PIL import Image
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("自定义原图摘要不一致，请重新导入。")
    script = ROOT/"development/records/G0-FIVE-JUNCTIONS/fit.py"
    spec = spec_from_file_location("_private_line_fit", script)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    # Isolated module per drawing. Do not modify the registered loader.
    module.source = lambda key: (path, digest)
    with Image.open(path) as image:
        if image.width*image.height > 12000000:
            raise ValueError("图片超过 1200 万像素，请缩小后导入。")
        image.verify()
    try:
        result = module.fit("custom")
        json.dumps(result, allow_nan=False)
        return result
    except (ValueError, OSError, IndexError, ArithmeticError) as exc:
        raise ValueError("无法识别意向图，请使用白底深色闭合线稿，至少含 5 块完整石板及 5 条清晰共享缝。") from exc


def design_controls(config):
    engine_path()
    from paving_controls import controls
    return controls(config)


JOINT_KEYS = ("joint_mode", "joint_mm", "joint_max_mm")


def parameter_change(config, layout):
    """Compare the canonical engine inputs, excluding seed and derived output."""
    if not layout:
        return "未生成"
    old = layout["request"]
    current, previous = design_controls(config), design_controls(old)
    joints = tuple(current.pop(k) for k in JOINT_KEYS)
    before = tuple(previous.pop(k) for k in JOINT_KEYS)
    if current != previous or any(config[k] != old[k] for k in ("size", "style")):
        return "重排"
    return "调缝" if joints != before else "未改"


def joint_changes_only(settings, layouts, ids):
    existing = {row["request"]["region"]: row for row in layouts}
    try:
        actions = {parameter_change(settings.get(str(i), settings["all"]), existing.get(i))
                   for i in ids}
    except (KeyError, TypeError, ValueError):
        return False
    return "调缝" in actions and actions <= {"调缝", "未改"}


def checkpoint_digest(layout):
    import hashlib
    # Canonicalize integer dictionary keys as they appear after project reload.
    data = json.dumps(json.loads(json.dumps(layout)), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def validate_batch(batch, cad, count):
    """Never publish a staged row against a different drawing or selection."""
    ids = batch["ids"]
    if (batch["cad"] != cad or not ids or len(ids) != len(set(ids))
            or any(type(i) is not int or not 1 <= i <= count for i in ids)
            or set(batch["configs"]) != set(map(str, ids))):
        raise ValueError("中断批次与当前图纸或选区不一致")
    for key, layout in batch["completed"].items():
        if (key not in batch["configs"] or layout["request"]["region"] != int(key)
                or checkpoint_digest(layout) != batch["digests"].get(key)
                or parameter_change(batch["configs"][key], layout) != "未改"):
            raise ValueError("中断批次的区域数据不完整")


def changed_regions(settings, layouts, ids):
    """Leave invalid settings to per-region preflight, not the batch dispatcher."""
    existing = {row["request"]["region"]: row for row in layouts}
    changed = []
    for index in ids:
        config = settings.get(str(index), settings["all"])
        try:
            if parameter_change(config, existing.get(index)) == "未改":
                continue
        except (KeyError, TypeError, ValueError):
            # Cannot certify this region unchanged. Keep it in the work list
            # so locks and per-region diagnostics still apply.
            pass
        changed.append(index)
    return tuple(changed)


def _retune_runs(record, request):
    """Keep the two halves of a cut on the same width after a range change."""
    from paving_controls import joint_widths
    runs = record.get("joint_runs")
    if not runs or request.get("joint_mode") != "variable":
        return
    slots = record["joint_slots"]
    used = set(slots) | {k for group in record.get("joint_parts", {}).values() for _, k in group}
    positions = {slot: i for i, slot in enumerate(slots)}
    pool = joint_widths(request, max(used)+1)
    replacements = {}
    for run in runs:
        width = pool[run[0]]
        for slot in run[1:]:
            if pool[slot] != width:
                replacements[slot] = width
    if not replacements:
        return
    # Same deterministic slot space and cap as the split tool.
    needed = set(replacements.values())
    available = {w: [] for w in needed}
    size = max(len(pool), 20000)
    while True:
        for k, width in enumerate(joint_widths(request, size)):
            if k not in used and width in needed:
                available[width].append(k)
        if all(len(available[w]) >= list(replacements.values()).count(w) for w in needed):
            break
        if size >= 1000000:
            raise ValueError("无法保留拆分处的连续缝宽，原版保留。")
        size = min(size*2, 1000000)
        available = {w: [] for w in needed}
    for run in runs:
        for i, slot in enumerate(run):
            if slot in replacements:
                slots[positions[slot]] = run[i] = available[replacements[slot]].pop(0)


def reapply_joints(layout, config):
    from copy import deepcopy
    from shapely.geometry import Polygon
    if parameter_change(config, layout) != "调缝":
        raise ValueError("仅允许调整原排板的缝宽")
    from paving_controls import apply_joints, audit_joints
    audit_joints(layout)
    result = deepcopy(layout)
    result["request"].update(design_controls(config))
    for record in (result, result.get("last_cut"), *result.get("earlier_cuts", [])):
        if record:
            _retune_runs(record, result["request"])
    for key in ("joint_widths_mm", "net_area_mm2", "joint_area_mm2"):
        result.pop(key, None)
    for face in result["faces"]:
        face.pop("net_ring", None)
        face["center"] = list(Polygon(face["ring"]).representative_point().coords[0])
    result.update(apply_joints(result["faces"], result["seams"], result["request"], result.get("joint_slots"),
                               result.get("joint_runs"), result.get("joint_parts")))
    for face in result["faces"]:
        if "net_ring" in face:
            face["net_ring"] = [list(pt) for pt in face["net_ring"]]
    audit_joints(result)
    return result



def guard_locks(layouts, selected):
    blocked = [str(d["request"]["region"]) for d in layouts
               if d.get("locked_stones") and d["request"]["region"] in selected]
    if blocked:
        raise ValueError("区域 " + "、".join(blocked) + " 有锁定板，请先解锁或只生成其他区域。")


def edit_stone(layout, number, mode, amount, click, *, cancelled=None):
    """Keep frozen geometry imports and per-style configuration in a child."""
    python = Path(sys.executable)
    if python.name.lower()=="pythonw.exe":
        python = python.with_name("python.exe")
    with tempfile.TemporaryDirectory(prefix="nss-edit-") as tmp:
        folder = Path(tmp)
        (folder/"edit.json").write_text(json.dumps(dict(source=layout,number=number,
            mode=mode,amount=amount,click=click)),encoding="utf8")
        try:
            with subprocess.Popen([str(python),"-B",str(engine_path()/"board_edit.py"),tmp],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
                try:
                    deadline=time.monotonic()+(2300 if mode=="blank" else
                        300 if mode in ("regenerate","partition") else 60)
                    while True:
                        if cancelled and cancelled():
                            raise InterruptedError("已取消，原版保留。")
                        try:
                            _,error_output=proc.communicate(timeout=.3 if cancelled else deadline-time.monotonic())
                            break
                        except subprocess.TimeoutExpired:
                            if time.monotonic()>=deadline or not cancelled:
                                raise
                except (subprocess.TimeoutExpired,InterruptedError):
                    if os.name=="nt":
                        subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],
                            capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
                    if proc.poll() is None:
                        proc.kill()
                    proc.communicate()
                    raise
        except subprocess.TimeoutExpired:
            raise ValueError("局部修改校核超时，原版保留。") from None
        if proc.returncode:
            error = folder/"error.txt"
            if error.exists():
                raise ValueError(error.read_text(encoding="utf8"))
            raise RuntimeError("局部修改未完成，原版保留。" + error_output.decode("utf8","replace")[-140:])
        return json.loads((folder/"result.json").read_bytes())

def region_preflight(region, config, images=None):
    """Validate a single request without healing, clipping or mutating the CAD."""
    import math
    size=config.get("size",())
    if not isinstance(size,(list,tuple)) or len(size)!=2 or not all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in size):
        raise ValueError("请填写有效的荒料长宽（毫米）。")
    if config.get("style") not in tuple("ABCDE"):
        raise ValueError("请重新选择意向图或标定风格。")
    try:
        options=design_controls(config)
    except TypeError as exc:
        raise ValueError("请检查区域的尺度和缝宽参数。") from exc
    digest=options.get("custom_sha")
    if digest and digest not in (images or {}):
        raise ValueError("缺少自定义意向图，请重新导入。")
    area=region["outer_area_mm2"]-region["hole_area_mm2"]
    domain=_region_domain(region)
    if (not math.isfinite(area) or area<=0 or not domain.is_valid or
            len(domain.interiors)!=len(region["paths"])-1):
        raise ValueError("请检查外轮廓、孔洞的相交、内外关系及净面积。")
    box=list(domain.minimum_rotated_rectangle.exterior.coords)
    width,length=sorted(math.dist(box[i],box[i+1]) for i in (0,1))
    kinds=[]
    if domain.interiors:
        kinds.append(f"{len(domain.interiors)}孔")
    shell=Polygon(domain.exterior)
    if shell.convex_hull.area-shell.area>1e-5:
        kinds.append("凹形")
    if length>=4*width:
        kinds.append("狭长")
    return dict(features=kinds,hole_count=len(domain.interiors),span_mm=width,area_mm2=area)


def generate(raw, settings, output, seed, progress, cancelled=lambda: False, *, region_id=0, previous=(), images=None, region_ids=None, changed_only=False, failures=None, checkpoint=None):
    started = time.monotonic()
    engine = engine_path()
    from multi_outer_source import build_region_native_view
    regions = inspect(raw)
    styles = references()
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from threading import Event, Lock

    stop = Event()
    callbacks = Lock()

    def abort():
        with callbacks:
            return stop.is_set() or cancelled()

    def notify(message):
        with callbacks:
            progress(message)

    checks={}
    def prepare(ids):
        for i in ids:
            if abort():
                raise InterruptedError("已取消生成。")
            config=settings.get(str(i),settings["all"])
            try:
                checks[i]=region_preflight(regions[i-1],config,images)
            except ValueError as exc:
                if failures is None:
                    raise ValueError(f"区域 {i} 预检失败。{exc}") from exc
                failures[i]=f"预检失败。{exc}"
                notify(f"第 {i} 区预检失败，保留原版。{exc}")

    def checked(index,region):
        if index not in checks:
            return prior.get(index)
        try:
            layout = compute(index,region)
            if checkpoint is not None:
                checkpoint(index, layout)
            return layout
        except (ValueError,TimeoutError,OSError) as exc:
            if failures is None or isinstance(exc,InterruptedError):
                raise
            with callbacks:
                failures[index]=str(exc)
            notify(f"第 {index} 区未完成，保留原版并继续其余区域。")
            return prior.get(index)

    prior={row["request"]["region"]:row for row in previous}
    def compute(index, region):
        if abort():
            raise InterruptedError("已取消生成，原有版本保留。")
        config=settings.get(str(index),settings["all"])
        check=checks[index]
        notify(f"正在生成区域 {index} / {len(regions)} · "+ " ".join(check["features"]))
        folder = output / str(index)
        try:
            folder.mkdir(parents=True)
        except OSError as exc:
            raise ValueError(f"区域 {index} 无法创建工作目录，请检查项目目录或另存项目后重试。") from exc
        source = build_region_native_view(raw, region["entity_handles"])
        (folder / "source.dxf").write_bytes(source)
        config = settings.get(str(index), settings["all"])
        request = dict(version="planar-v1", region=index, seed=seed, **design_controls(config),
                       reference=styles[config["style"]][1], style=config["style"],
                       size=config["size"], area=region["outer_area_mm2"] - region["hole_area_mm2"])
        # The size distribution is always the G0 one. A project saved
        # before the legacy path adopted the same distribution still
        # asks for it, so an old project cannot silently fall back to a
        # layout that is no longer the accepted one.
        request["layout"] = "reference"
        if check["features"]:
            request["boundary_features"]=check["features"]
            request["hole_count"]=check["hole_count"]
        (folder/"preflight.json").write_text(json.dumps(check),encoding="utf8")
        if len(region["paths"]) <= 2:
            from arc_sites import boundary_capacity
            minimum = boundary_capacity(region["paths"], 0)
            if minimum:
                request["boundary_min_count"] = minimum
        if "custom_sha" in request:
            digest = request["custom_sha"]
            if digest not in (images or {}):
                raise ValueError("项目缺少方案所用的自定义原图，请先导入该图片。")
            source_image = folder/"custom-image.bin"
            source_image.write_bytes(images[digest])
            profile = measure_linework(source_image, digest)
            (folder/"custom-profile.json").write_text(json.dumps(profile), encoding="utf8")
        if len(regions)>1:
            request["multi_region"] = True
        (folder / "request.json").write_text(json.dumps(request))
        python = Path(sys.executable)
        if python.name.lower() == "pythonw.exe":
            python = python.with_name("python.exe")
        with (folder / "worker.log").open("wb") as log:
            with subprocess.Popen([str(python), "-B", str(engine / "planar_worker.py"), str(folder)],
                                  stdout=log, stderr=subprocess.STDOUT,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as result:
                deadline = time.monotonic() + 2300
                phases = folder / "phases.log"
                previous = None
                cleanup_since = None
                try:
                    while result.poll() is None:
                        if abort():
                            raise InterruptedError("已取消生成，原有版本保留。")
                        if time.monotonic() >= deadline:
                            raise TimeoutError(f"区域 {index} 生成超时，原有版本保留。")
                        elapsed = int(time.monotonic() - started)
                        stage = "启动计算"
                        try:
                            stage = phases.read_text(encoding="utf8").splitlines()[-1].split()[-1]
                        except (OSError, IndexError, UnicodeError):
                            pass
                        if stage == "回收评分进程":
                            if cleanup_since is None:
                                cleanup_since = time.monotonic()
                            elif time.monotonic() - cleanup_since > 20:
                                raise TimeoutError("评分进程回收超时，已停止本次任务，原有版本保留。")
                        else:
                            cleanup_since = None
                        message = f"区域 {index}/{len(regions)}  ·  {stage}  ·  已用 {elapsed} 秒"
                        if message != previous:
                            notify(message)
                            previous = message
                        try:
                            result.wait(timeout=.15)
                        except subprocess.TimeoutExpired:
                            pass
                finally:
                    if result.poll() is None:
                        if os.name == "nt":
                            subprocess.run(["taskkill", "/PID", str(result.pid), "/T", "/F"],
                                           creationflags=subprocess.CREATE_NO_WINDOW,
                                           stdout=log, stderr=subprocess.STDOUT)
                        if result.poll() is None:
                            result.kill()
        if result.returncode:
            if (folder / "score-stall.json").is_file():
                raise TimeoutError(f"区域 {index} 分缝评分未返回，已停止本次生成并保留原版。")
            error = folder / "joint-error.json"
            if error.exists():
                reason = json.loads(error.read_bytes())["reason"]
                raise ValueError(f"区域 {index} 留缝失败，{reason}。已保留原版。")
            report = folder / "actual/report.json"
            attempts = folder / "seed-attempts.json"
            tried = ""
            if attempts.exists():
                rows = json.loads(attempts.read_bytes())
                tried = "已尝试种子 " + "、".join(str(row["seed"]) for row in rows) + "，"
            if report.exists():
                data = json.loads(report.read_bytes())
                issues = data.get("violations", [])
                nodes = data.get("junctions", {})
                raise ValueError(f"区域 {index} 未通过检查，{tried}石材异常 {len(issues)} 块，"
                                 f"近四岔 {len(nodes.get('near', []))} 处，"
                                 f"交叉 {len(nodes.get('intersections', []))} 处。请调整尺寸或边界。")
            raise ValueError(f"区域 {index} 生成失败，{tried}请检查边界和荒料尺寸。上版已保留。")
        return json.loads((folder / "layout.json").read_bytes())

    if changed_only and not region_id and region_ids is None:
        region_ids = range(1, len(regions) + 1)
    if region_id or region_ids is not None:
        if region_id and region_ids is not None:
            raise ValueError("不能同时指定单区和批量选区")
        selected = (region_id,) if region_ids is None else tuple(region_ids)
        if (not selected or any(type(i) is not int or not 1 <= i <= len(regions)
                                for i in selected) or len(set(selected)) != len(selected)):
            raise ValueError("选区为空、重复或不在当前图纸内")
        # Publish only a complete batch. Retained regions are never passed
        # through the generator or the numbering and joint-offset stages.
        by_id = {item["request"]["region"]: item for item in previous}
        if len(by_id) != len(previous) or any(k not in range(1, len(regions)+1) for k in by_id):
            raise ValueError("历史版本区域编号无效")
        if changed_only:
            selected = changed_regions(settings, previous, selected)
        guard_locks(previous, selected)
        prepare(selected)
        modified = False
        for step, index in enumerate(selected, 1):
            if abort():
                raise InterruptedError("已取消，原版保留。")
            if index not in checks:
                continue
            if len(selected)>1:
                notify(f"批量生成 {step}/{len(selected)} · 区域 {index}")
            if changed_only:
                config = settings.get(str(index), settings["all"])
                action = parameter_change(config, by_id.get(index))
                if action == "未改":
                    continue
                if action == "调缝":
                    notify(f"区域 {index} 保留排板，重新计算净板")
                    try:
                        by_id[index] = reapply_joints(by_id[index], config)
                        if checkpoint is not None:
                            checkpoint(index, by_id[index])
                    except ValueError as exc:
                        if failures is not None:
                            failures[index]=f"调缝失败。{exc}"
                            continue
                        raise ValueError(f"区域 {index} 调缝失败。{exc}") from exc
                    modified = True
                    continue
            result=checked(index,regions[index-1])
            if failures is not None and index in failures:
                continue
            by_id[index]=result
            modified = True
        if not modified and not failures:
            raise ValueError("勾选区域参数未改变，已保留原版。")
        if abort():
            raise InterruptedError("已取消，原版保留。")
        return [by_id[k] for k in sorted(by_id)]

    guard_locks(previous, range(1,len(regions)+1))
    prepare(range(1,len(regions)+1))
    # Large jobs already use a process pool per region. Only overlap small,
    # independent requests, each with its own subprocess and output directory.
    if (len(regions)<2 or (os.cpu_count() or 1)<4 or
            any(r["outer_area_mm2"]>12_000_000 for r in regions)):
        return [data for i,r in enumerate(regions,1) if (data:=checked(i,r)) is not None]
    layouts = [None]*len(regions)
    with ThreadPoolExecutor(max_workers=2) as workers:
        jobs = {workers.submit(checked,i+1,r): i for i,r in enumerate(regions)}
        try:
            for job in as_completed(jobs):
                layouts[jobs[job]] = job.result()
        except BaseException:
            stop.set()
            for job in jobs:
                job.cancel()
            raise
    return [item for item in layouts if item is not None]


def _has_curves(entities):
    """True when the boundary is not made of plain straight segments."""
    for entity in entities:
        kind = entity.dxftype()
        if kind == "LWPOLYLINE":
            if entity.has_arc or entity.has_width:
                return True
        elif kind == "POLYLINE":
            if entity.get_mode() != "AcDb2dPolyline":
                return True
            if any(abs(vertex.dxf.get("bulge", 0.0)) > 1e-12 for vertex in entity.vertices):
                return True
        elif kind in ("ARC", "CIRCLE", "ELLIPSE", "SPLINE"):
            return True
    return False


FLATTEN_TOLERANCE = 0.01      # mm, the flattening the application preview uses
CURVE_AREA_TOLERANCE = 0.02    # mm of boundary per mm2, curve discretisation tolerance


def _entity_points(entity):
    """Flattened points of one boundary entity, entity type independent."""
    from ezdxf.path import make_path
    return [(round(float(x), 6), round(float(y), 6))
            for x, y, *_ in make_path(entity).flattening(FLATTEN_TOLERANCE)]


def _near(first, second, tolerance):
    return abs(first[0] - second[0]) <= tolerance and abs(first[1] - second[1]) <= tolerance


def _dedupe(points, tolerance=1e-9):
    """Drop repeated points; a zero length segment breaks the ring."""
    result = []
    for point in points:
        if not result or not _near(result[-1], point, tolerance):
            result.append(point)
    if len(result) > 1 and _near(result[0], result[-1], tolerance):
        result.pop()
    return result


def _assemble_rings(paths, tolerance=0.05):
    """Chain the per-entity boundary paths into closed rings.

    A boundary is drawn as separate entities, and a curve ends a fraction of
    a millimetre away from the straight edge it continues, so the chains are
    joined on a tolerance instead of on exact coordinates.
    """
    chains = [_dedupe(path) for path in paths if len(path) > 1]
    chains = [chain for chain in chains if len(chain) > 1]
    rings = []
    while chains:
        chain = chains.pop(0)
        joined = True
        while joined:
            joined = False
            for other in list(chains):
                if _near(chain[-1], other[0], tolerance):
                    chain.extend(other[1:])
                elif _near(chain[-1], other[-1], tolerance):
                    chain.extend(reversed(other[:-1]))
                elif _near(chain[0], other[-1], tolerance):
                    chain = other[:-1] + chain
                elif _near(chain[0], other[0], tolerance):
                    chain = list(reversed(other))[1:] + chain
                else:
                    continue
                chains.remove(other)
                chain = _dedupe(chain)
                joined = True
                break
        if _near(chain[0], chain[-1], tolerance):
            chain[-1] = chain[0]
        rings.append(chain)
    return rings


def _region_domain(region):
    """Region polygon from the fine boundary paths the engine reported."""
    rings = _assemble_rings(region["paths"])
    if not rings:
        raise ValueError("区域边界为空")
    polygons = []
    for ring in rings:
        # _dedupe removes the terminal copy of the first vertex. A
        # three-vertex boundary (including a hole) is still a closed ring.
        if len(ring) < 3:
            raise ValueError("边界顶点不足")
        polygon = Polygon(ring)
        if not polygon.is_valid or polygon.area <= 0:
            raise ValueError("轮廓自交或面积为零")
        polygons.append(polygon)
    if not polygons:
        raise ValueError("区域边界无法闭合")
    outer = max(polygons, key=lambda item: item.area)
    holes = [item.exterior.coords for item in polygons
             if item is not outer and outer.contains(item.representative_point())]
    return Polygon(outer.exterior.coords, holes)


def _total_length(geometry):
    if geometry.is_empty:
        return 0.0
    if hasattr(geometry, "geoms"):
        return sum(part.length for part in geometry.geoms)
    return geometry.length


def dxf_destination(target):
    path = Path(target)
    if not path.suffix and not path.name.endswith((".", " ")):
        path = path.with_suffix(".dxf")
    if path.suffix.lower() != ".dxf":
        raise ValueError("铺装平面图仅支持 DXF，请使用 .dxf 扩展名。")
    return path


def export_plan(raw, layouts, target):
    """Write the plan drawing and audit the file that will be installed.

    The boundary is the source entities the engine actually used for the
    paving, so curves, holes and mixed entity types survive unchanged.
    Entities that belong to no region (annotations, title blocks, stray
    lines) are dropped instead of blocking the export. Quality problems are
    reported for seam deviations. Structural failures stop export.
    """
    target = dxf_destination(target)
    from io import BytesIO
    from ezdxf.recover import read
    from ezdxf.enums import TextEntityAlignment
    if not layouts:
        raise ValueError("没有可导出的铺装版本")
    warnings = []
    outside = sum(layout.get("grade_distribution", {}).get("passed") is False
                  for layout in layouts)
    if outside:
        warnings.append(f"{outside} 个区域的大、中、小板面积比例未达到验收范围")
    deviations = sum(len(layout.get("deviations") or []) for layout in layouts)
    if deviations:
        warnings.append(f"当前版本有 {deviations} 处未解析共享缝（分缝偏差），请自行核对后再用于后续工序")
    original, _ = read(BytesIO(raw))
    regions = inspect(raw)
    if len(layouts) != len(regions):
        raise ValueError("区域数量不匹配")
    space = original.modelspace()
    wanted = set()
    for region in regions:
        wanted.update(str(handle) for handle in region["entity_handles"])
    boundary = []
    for entity in list(space):
        if str(entity.dxf.handle) in wanted:
            boundary.append(entity)
        else:
            space.delete_entity(entity)
    if not boundary:
        raise ValueError("没有找到铺装边界实体")
    curved = _has_curves(boundary)
    for entity in boundary:
        entity.dxf.layer = OUTLINE
        entity.dxf.color = 256
        entity.dxf.discard("true_color")
        entity.dxf.discard("invisible")
    for layer, color in LAYERS.items():
        if layer in original.layers:
            entry = original.layers.get(layer)
            entry.on()
            entry.thaw()
            entry.dxf.discard("true_color")
            entry.dxf.color = color
        else:
            original.layers.add(layer, color=color)
    faces = [face for layout in layouts for face in layout["faces"]]
    seams = [edge for layout in layouts for edge in layout["seams"]]
    engine_path()
    from paving_controls import joint_segments
    for layout in layouts:
        for group in joint_segments(layout):
            attributes = {"layer": JOINT}
            if len(group)>1:
                vertices=[(x,y,width,width) for path,width in group for x,y in path[:-1]]
                vertices.append((*group[-1][0][-1],0.,0.))
                space.add_lwpolyline(vertices,format="xyse",dxfattribs=attributes)
            else:
                edge,width=group[0]
                if width:
                    attributes["const_width"]=width
                space.add_lwpolyline(edge,dxfattribs=attributes)
    for face in faces:
        space.add_text(face["number"], height=22, dxfattribs={"layer": LABEL}).set_placement(
            face["center"], align=TextEntityAlignment.MIDDLE_CENTER)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        path = Path(temp) / "plan.dxf"
        original.saveas(path)
        check = ezdxf.readfile(path)
        details = []
        warnings.extend(_audit_export(check, boundary, regions, layouts, curved, details))
        os.replace(path, target)
        return {"faces": len(faces), "seams": len(seams), "deviations": deviations,
                "curved_boundary": curved, "warnings": warnings, "regions": details}


def _readback_domain(entities, layout, region):
    """Split native spans at the same contacts as generation, only in memory."""
    import sys
    import numpy as np
    live = str(ROOT/"development/records/G0-LIVE-REGION")
    if live not in sys.path:
        sys.path.insert(0,live)
    from native import collect, FINE, JOIN
    from shapely.affinity import translate
    if "blank_domain" in layout:
        base = dict(layout)
        del base["blank_domain"]
        native = _readback_domain(entities,base,region)
        # Node the CAD ring at the new contacts, including oblique segments.
        rings = []
        for face in layout["faces"]:
            original = Polygon(face["ring"])
            ring = layout.get("pin_nodes",{}).get(face["number"])
            if ring is None:
                rings.append(original)
                continue
            noded = Polygon(ring)
            if (not noded.is_valid or noded.symmetric_difference(original).area>1e-5
                    or noded.boundary.hausdorff_distance(original.boundary)>1e-7):
                raise ValueError("锁定板接点偏离原始轮廓")
            rings.append(noded)
        shell = unary_union(rings)
        if (shell.geom_type!="Polygon" or len(shell.interiors)!=len(native.interiors)
                or shell.symmetric_difference(native).area>1e-5
                or shell.boundary.hausdorff_distance(native.boundary)>1e-7):
            raise ValueError("空白重排边界与原始 CAD 不一致")
        return shell
    spans = layout.get("wall_spans")
    if not spans:
        # Legacy projects have no parameter map. Compare the exact wall
        # vertices retained by their stone rings against the CAD boundary.
        source = _region_domain(region)
        if not _has_curves(entities):
            return source
        shell = unary_union([Polygon(face["ring"]) for face in layout["faces"]])
        if (shell.geom_type != "Polygon" or len(shell.interiors) != len(source.interiors)
                or source.symmetric_difference(shell).area > source.length*CURVE_AREA_TOLERANCE):
            raise ValueError("历史版本边界不一致，请重新生成")
        return shell
    curves = collect(entities)
    origin = np.array(layout["origin"])
    intervals = [[] for _ in curves]
    contacts = {}
    walls = []
    for nodes, (i,a,b) in spans:
        if not 0 <= i < len(curves):
            raise ValueError("边界段索引无效")
        span = curves[i]
        intervals[i].append(sorted((a,b)))
        points = np.array([span.at(t)-origin for t in span.samples(a,b,FINE)])
        for k,node in enumerate(nodes):
            xy = contacts.setdefault(node,points[-k].copy())
            if np.linalg.norm(points[-k]-xy) > JOIN:
                raise ValueError("原始边界接点不闭合")
            points[-k] = xy
        walls.append(LineString(points))
    for span, parts in zip(curves,intervals):
        end = span.lo
        for a,b in sorted(parts):
            if abs(a-end)>1e-9 or b<=a:
                raise ValueError("边界参数区间重叠或断开")
            end = b
        if abs(end-span.hi)>1e-9:
            raise ValueError("原始边界覆盖不完整")
    polygons,*unused = polygonize_full(walls)
    if any(not item.is_empty for item in unused) or not len(polygons.geoms):
        raise ValueError("边界无法围合")
    outer = max(polygons.geoms,key=lambda p:Polygon(p.exterior).area)
    if not outer.is_valid or len(polygons.geoms)!=1+len(outer.interiors):
        raise ValueError("孔洞拓扑无效")
    return translate(outer,*origin)


def _audit_export(check, boundary, regions, layouts, curved, details=None):
    """Every exported region must close on the decoded source geometry."""
    from shapely import STRtree
    if check.units != 4:
        raise ValueError("单位回读不一致")
    for layer, color in LAYERS.items():
        if layer not in check.layers:
            raise ValueError("缺少必要图层")
        entry = check.layers.get(layer)
        if (entry.color != color or entry.is_off() or entry.is_frozen()
                or entry.dxf.hasattr("true_color")):
            raise ValueError("图层回读不一致")
    space = check.modelspace()
    boundary_entities = [e for e in space if e.dxf.layer == OUTLINE]
    joints = [e for e in space if e.dxf.layer == JOINT]
    labels = [e for e in space if e.dxf.layer == LABEL]
    faces = [face for layout in layouts for face in layout["faces"]]
    seams = [edge for layout in layouts for edge in layout["seams"]]
    if len(boundary_entities) != len(boundary):
        raise ValueError("边界实体数量不一致")
    if len(joints) != len(seams):
        raise ValueError("分缝数量不一致")
    if len(labels) != len(faces) or len({e.dxf.text for e in labels}) != len(faces):
        raise ValueError("编号数量不一致")
    engine_path()
    from paving_controls import joint_segments
    groups=(group for layout in layouts for group in joint_segments(layout))
    for entity, edge, group in zip(joints, seams, groups, strict=True):
        width=group[0][1] if len(group)==1 else 0.
        expected=([(v,v) for path,v in group for _ in path[:-1]]+[(0.,0.)]
                  if len(group)>1 else [(0.,0.)]*len(edge))
        if entity.dxf.get("const_width",0.)!=width or list(entity.get_points("se"))!=expected:
            raise ValueError("分缝宽度回读不一致")
        coords = list(entity.get_points("xy"))
        if entity.closed or coords != list(map(tuple, edge)):
            raise ValueError("分缝回读不一致")
    for source, written in zip(boundary, boundary_entities):
        if (written.dxf.color != 256 or written.dxf.hasattr("true_color")
                or written.dxf.get("invisible", 0)):
            raise ValueError("边界显示属性回读不一致")
        if source.dxftype() != written.dxftype():
            raise ValueError("边界实体类型回读不一致")
        if _entity_points(source) != _entity_points(written):
            raise ValueError("边界几何回读不一致")
    engine_path()
    from paving_controls import audit_joints
    notes = []
    index = 0
    offset = 0
    for position, region in enumerate(regions):
        audit_joints(layouts[position])
        faces_here = layouts[position]["faces"]
        count = len(layouts[position]["seams"])
        seams_here = [list(e.get_points("xy")) for e in joints[offset:offset+count]]
        offset += count
        handles = set(region["entity_handles"])
        entities = [e for e in boundary_entities if e.dxf.handle in handles]
        domain = _readback_domain(entities,layouts[position],region)
        lines = [LineString(domain.exterior.coords)]
        lines += [LineString(ring.coords) for ring in domain.interiors]
        lines += [LineString(coords) for coords in seams_here]
        network = unary_union(lines)
        polygons, cuts, dangles, invalid = polygonize_full(network)
        if abs(network.length - sum(line.length for line in lines)) > 1e-6:
            raise ValueError("检测到重线")
        cells = [p for p in polygons.geoms if domain.covers(p.representative_point())]
        stones = [Polygon(face["ring"]) for face in faces_here]
        covered = unary_union(stones)
        if any(not item.is_empty for item in (cuts,invalid,dangles)):
            raise ValueError(f"区域 {position+1} 存在重线、断线或未闭合区域")
        if len(cells) != len(faces_here):
            raise ValueError("填充区域数量与石材块数不一致")
        error = domain.symmetric_difference(covered).area
        cell_error = domain.symmetric_difference(unary_union(cells)).area
        if error > 1e-5 or cell_error > 1e-5:
            raise ValueError("填充区域与原边界不一致")
        if abs(sum(piece.area for piece in stones)-covered.area) > 1e-5:
            raise ValueError("石材块之间存在重叠")
        if details is not None:
            details.append(dict(region=position+1, cells=len(cells), seams=count,
                                holes=len(domain.interiors), closure_error_mm2=cell_error,
                                coverage_error_mm2=error))
        cell_index = STRtree(cells)
        for piece in stones:
            matches = cell_index.query(piece.representative_point(), predicate="within")
            if len(matches)!=1 or piece.symmetric_difference(cells[matches[0]]).area > 1e-5:
                raise ValueError("分缝与石材实际轮廓不一致")
        tree = STRtree(stones)
        for number, face in enumerate(faces_here):
            label = labels[index]
            index += 1
            anchor = Point(label.dxf.align_point.xy)
            if "net_ring" in face and not Polygon(face["net_ring"]).contains(anchor):
                raise ValueError("编号落在净板以外")
            ids = tree.query(anchor, predicate="within")
            if (label.dxf.text != face["number"] or len(ids) != 1
                    or int(ids[0]) != number):
                raise ValueError("石材编号与实际围合轮廓不匹配")
    return notes

def batch_repack(raw,settings,output,seed,selected,previous,images,progress,cancelled):
    """Stage each result independently. Publish once, or discard on cancellation."""
    staged={d["request"]["region"]:d for d in previous}
    if len(staged)!=len(previous) or not selected or len(set(selected))!=len(selected):
        raise ValueError("批量区域编号无效。")
    failed={}
    for step,i in enumerate(selected,1):
        if cancelled():
            raise InterruptedError("已取消整批，原版保留。")
        old=staged.get(i)
        locks=(old or {}).get("locked_stones",[])
        prefix=f"批量重排 {step}/{len(selected)} · 第 {i} 区"
        progress(prefix+(" · 保留锁定板" if locks else " · 生成中"))
        try:
            if locks:
                new=edit_stone(old,locks[0],"blank",1,None,cancelled=cancelled)
                before={f["number"]:f for f in old["faces"] if f["number"] in locks}
                after={f["number"]:f for f in new["faces"] if f["number"] in locks}
                if set(before)!=set(locks) or before!=after or new.get("locked_stones")!=locks:
                    raise ValueError("锁定板数据不一致。")
            else:
                result=generate(raw,settings,output,seed,lambda msg:progress(prefix+" · "+msg),
                                cancelled,region_ids=(i,),previous=previous,images=images)
                new=next(d for d in result if d["request"]["region"]==i)
            if new["request"]["region"]!=i or not new["faces"]:
                raise ValueError("生成结果不完整。")
            staged[i]=new
        except InterruptedError:
            raise
        except Exception as exc:
            failed[i]=str(exc) or type(exc).__name__
    if cancelled():
        raise InterruptedError("已取消整批，原版保留。")
    return [staged[i] for i in sorted(staged)],failed

def repack_picks(previous, picks, progress, cancelled):
    """Only the complement of the selection is pinned for this operation."""
    from copy import deepcopy
    groups = {}
    for region, number in picks:
        groups.setdefault(region, set()).add(number)
    if not groups or not groups.keys() <= {d["request"]["region"] for d in previous}:
        raise ValueError("所选区域已失效，请重新选择。")
    staged = []
    for old in previous:
        region = old["request"]["region"]
        if region not in groups:
            staged.append(old)
            continue
        chosen = groups[region]
        by_id = {f["number"]: f for f in old["faces"]}
        if not chosen <= by_id.keys() or chosen.intersection(old.get("locked_stones", [])):
            raise ValueError(f"第 {region} 区含锁定板或失效板号，请重新选择。")
        fixed = by_id.keys() - chosen
        if not fixed or len(chosen)<2:
            raise ValueError(f"第 {region} 区请选至少两块并保留外部板。整区请使用区域管理。")
        if cancelled():
            raise InterruptedError("已取消，保留原版。")
        progress(f"第 {region} 区局部重排 {len(chosen)} 块，保护其余 {len(fixed)} 块")
        work = deepcopy(old)
        work["locked_stones"] = sorted(fixed)
        result = edit_stone(work, min(fixed), "blank", 1, None, cancelled=cancelled)
        after = {f["number"]: f for f in result["faces"]}
        if (len(after)!=len(result["faces"]) or result["request"]["region"]!=region or
                any(after.get(k)!=by_id[k] for k in fixed)):
            raise ValueError("选区外石板发生变化，已拒绝修改。")
        result["locked_stones"] = list(old.get("locked_stones", []))
        result["manual_edits"][-1]["selected"] = sorted(chosen)
        staged.append(result)
    if cancelled():
        raise InterruptedError("已取消，保留原版。")
    return staged
