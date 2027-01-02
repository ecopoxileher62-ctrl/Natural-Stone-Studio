"""Validate a desktop project's internal links before opening or transferring it."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from . import project_store, planar


def restore_draft_widths(project, assets):
    """Restore invalid input fields only. Caller must validate and save separately."""
    ws = project.workspace
    active = ws.get("active_version")
    changed = set()
    def restore(key, draft, version):
        try:
            planar.design_controls(draft)
            return
        except ValueError:
            pass
        # Reject any unrelated invalid control. Never edit stored geometry,
        # completed entries, presets or the underlying layout requests.
        prior = None
        if version in assets:
            if key == "all":
                prior = ws.get("version_scopes", {}).get(version, {}).get("common")
            else:
                prior = next((item["request"] for item in json.loads(assets[version])
                              if str(item["request"]["region"]) == key), None)
        if not prior:
            return
        controls = planar.design_controls(prior)
        reset = {k:controls[k] for k in planar.JOINT_KEYS}
        planar.design_controls(dict(draft, **reset))
        draft.update(reset)
        changed.add("共用" if key == "all" else key)
    for key,draft in ws.get("settings",{}).items():
        restore(key,draft,active)
    for batch in ws.get("interrupted_batches",{}).values():
        for key,draft in batch["configs"].items():
            if key not in batch["completed"]:
                restore(key,draft,batch["base"])
    return sorted(changed)


def check_links(project, assets, region_count, styles):
    ws = project.workspace
    versions = ws.get("versions", [])
    if len(set(versions)) != len(versions):
        raise ValueError("历史版本重复")
    for key in ("active_version", "compare_version"):
        if ws.get(key) is not None and ws[key] not in versions:
            raise ValueError("主版或对比版引用失效")
    images = {sha256(assets[a.asset_id]).hexdigest() for a in project.source_assets.values()
              if a.kind == "reference"}
    valid = set(range(1, region_count + 1))

    def config(c, label):
        if c.get("custom_sha") and c["custom_sha"] not in images:
            raise ValueError(f"{label}缺少自定义原图")
        style = c.get("style")
        if style not in styles or c.get("reference", styles[style][1]) != styles[style][1]:
            raise ValueError(f"{label}与本机登记的意向图不匹配")
        planar.design_controls(c)

    for value in ws.get("settings", {}).values():
        config(value, "当前参数")
    for name, data in ws.get("presets", {}).items():
        for value in data.get("settings", {"all": data}).values():
            config(value, f"方案「{name}」")
    for name, plan in ws.get("drawing_plans", {}).items():
        label = f"整图方案「{name}」"
        if plan.get("cad") != ws.get("cad") or plan.get("version") not in versions:
            raise ValueError(f"{label}图纸或版本引用失效")
        settings = plan.get("settings", {})
        if "all" not in settings or set(settings) - {"all", *map(str, valid)}:
            raise ValueError(f"{label}区域参数与图纸不匹配")
        for value in settings.values():
            config(value, label)
    for number, key in enumerate(versions, 1):
        label = f"版本 {number}"
        if key not in assets or project.source_assets[key].kind != "layout":
            raise ValueError(f"{label}缺少铺装数据")
        layouts = json.loads(assets[key])
        if not isinstance(layouts, list) or not layouts:
            raise ValueError(f"{label}铺装数据无效")
        ids = [item["request"]["region"] for item in layouts]
        if len(set(ids)) != len(ids) or not set(ids) <= valid:
            raise ValueError(f"{label}区域与项目图纸不符")
        for item in layouts:
            config(item["request"], label)
        scope = ws.get("version_scopes", {}).get(key)
        if scope:
            config(scope["common"], label)
    groups = ws.get("region_groups", {})
    if not isinstance(groups, dict):
        raise ValueError("项目勾选组格式无效")
    for name, ids in groups.items():
        if (not isinstance(name, str) or not name.strip() or len(name)>30
                or not isinstance(ids, list) or not ids
                or any(type(i) is not int or i not in valid for i in ids)
                or len(set(ids)) != len(ids)):
            raise ValueError("勾选组与当前图纸不匹配")
    for key, batch in ws.get("interrupted_batches", {}).items():
        if key != (batch["base"] or "empty") or (batch["base"] and key not in versions):
            raise ValueError("中断批次的来源版本不存在")
        planar.validate_batch(batch, ws.get("cad"), region_count)
        for value in batch["configs"].values():
            config(value, "中断批次")
    pending = ws.get("pending_batch")
    if pending and (not set(pending["ids"]) <= valid or
                    (pending.get("base") is not None and pending["base"] not in versions)):
        raise ValueError("待恢复批次不属于当前图纸或版本")
    return dict(regions=region_count, versions=len(versions), images=len(images),
                groups=len(groups), batches=len(ws.get("interrupted_batches", {})),
                presets=len(ws.get("presets", {})))


def write_copy(project, assets, target, current, styles):
    """Stage, reopen and check an independent .nssproj before publishing it."""
    target = Path(target)
    if current and target.resolve() == Path(current).resolve():
        raise ValueError("请选择与当前项目不同的文件名")
    if target.name.lower().endswith(".autosave.nssproj"):
        raise ValueError("请勿使用自动恢复文件名")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp)/"transfer.nssproj"
        project_store.save_project(deepcopy(project), staged, assets)
        copy, contents, warnings = project_store.open_project(staged)
        if warnings or copy.workspace != project.workspace:
            raise ValueError("副本回读校验失败")
        cad = copy.workspace.get("cad")
        count = 0
        if cad:
            raw = planar.calculation_view(contents[cad], True, layers=copy.workspace.get("cad_layers"),
                                          excluded=copy.workspace.get("cad_excluded", ()))
            count = len(planar.inspect(raw))
        report = check_links(copy, contents, count, styles)
        report["sha256"] = sha256(staged.read_bytes()).hexdigest()
        os.replace(staged, target)
    return report
