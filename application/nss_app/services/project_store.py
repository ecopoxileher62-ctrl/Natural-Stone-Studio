"""Atomic .nssproj package persistence, autosave, recovery and versions."""
from __future__ import annotations

import copy
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .. import __version__
from ..domain.canon import sha256_bytes
from ..domain.project import Project, utc_now

MANIFEST_SCHEMA = "1.0"


class ProjectStoreError(ValueError):
    pass


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8")


def build_manifest(project: Project) -> Dict[str, Any]:
    return {
        "schema_version": MANIFEST_SCHEMA,
        "project_id": project.project_id,
        "name": project.name,
        "revision": project.revision,
        "units": project.units,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "app_version": project.app_version or __version__,
        "assets": [
            {
                "asset_id": a.asset_id,
                "kind": a.kind,
                "package_path": a.package_path,
                "sha256": a.sha256,
                "byte_size": a.byte_size,
            }
            for a in sorted(project.source_assets.values(), key=lambda x: x.asset_id)
        ],
        "qa_states": {"design": "NOT VERIFIED", "fabrication": "NOT VERIFIED", "delivery": "NOT VERIFIED"},
        "engine_port": {"protocol_version": "1.0", "adapter": "MOCK-APP-01-NONPRODUCTION", "verification": "NOT VERIFIED"},
        "directory_contract": [
            "manifest.json", "project.json", "history/journal.jsonl", "source/cad/", "source/references/",
            "config/styles/", "config/regions/", "model/", "runs/", "qa/", "delivery/", "autosave/",
        ],
    }


def save_project(project: Project, path: str | Path, assets: Dict[str, bytes]) -> Dict[str, Any]:
    """Write a verified ZIP snapshot atomically, retaining the previous file as .bak."""
    target = Path(path)
    if target.suffix.lower() != ".nssproj":
        raise ProjectStoreError("项目文件扩展名必须为 .nssproj")
    project.updated_at = utc_now()
    for asset in project.source_assets.values():
        raw = assets.get(asset.asset_id)
        if raw is None:
            raise ProjectStoreError(f"缺少原始资产 {asset.asset_id}，无法保存")
        if sha256_bytes(raw) != asset.sha256:
            raise ProjectStoreError(f"原始资产字节哈希不符：{asset.name}（禁止静默修改原始文件）")

    manifest = build_manifest(project)
    tmp = target.with_name(target.name + ".writing.zip")
    if tmp.exists():
        tmp.unlink()
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", _json_bytes(manifest))
        archive.writestr("project.json", _json_bytes(project.to_dict()))
        archive.writestr(
            "history/journal.jsonl",
            "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in project.journal).encode("utf-8"),
        )
        for folder in ("source/cad/", "source/references/", "config/styles/", "config/regions/", "model/", "runs/", "qa/", "delivery/", "autosave/"):
            archive.writestr(zipfile.ZipInfo(folder), b"")
        for asset in project.source_assets.values():
            archive.writestr(asset.package_path, assets[asset.asset_id])

    with zipfile.ZipFile(tmp) as check:
        bad = check.testzip()
        if bad is not None:
            tmp.unlink(missing_ok=True)
            raise ProjectStoreError(f"写入校验失败：{bad}")
        if "project.json" not in check.namelist():
            tmp.unlink(missing_ok=True)
            raise ProjectStoreError("写入校验失败：缺少 project.json")

    if target.exists():
        os.replace(target, target.with_name(target.name + ".bak"))
    os.replace(tmp, target)
    return manifest


def open_project(path: str | Path) -> Tuple[Project, Dict[str, bytes], List[str]]:
    target = Path(path)
    if not target.is_file():
        raise ProjectStoreError(f"项目文件不存在：{target}")
    try:
        with zipfile.ZipFile(target) as archive:
            if archive.testzip() is not None:
                raise ProjectStoreError("项目包 ZIP 校验失败")
            manifest = json.loads(archive.read("manifest.json"))
            data = json.loads(archive.read("project.json"))
            assets: Dict[str, bytes] = {}
            warnings: List[str] = []
            for asset in manifest.get("assets", []):
                member = asset.get("package_path", "")
                if member not in archive.namelist():
                    warnings.append(f"资产缺失：{member}")
                    continue
                raw = archive.read(member)
                if sha256_bytes(raw) != asset.get("sha256"):
                    warnings.append(f"资产哈希不符：{member}")
                assets[asset["asset_id"]] = raw
    except zipfile.BadZipFile as exc:
        raise ProjectStoreError(f"无法打开项目包：{exc}") from exc
    except (KeyError, json.JSONDecodeError) as exc:
        raise ProjectStoreError(f"项目包内容损坏：{exc}") from exc
    if manifest.get("schema_version") != MANIFEST_SCHEMA:
        raise ProjectStoreError(f"不支持的项目 schema：{manifest.get('schema_version')}")
    try:
        project = Project.from_dict(data)
    except (KeyError, TypeError, ValueError) as exc:
        raise ProjectStoreError(f"项目数据损坏：{exc}") from exc
    for entry in project.journal:
        if not all(k in entry for k in ("revision", "parent_revision", "before_hash", "after_hash")):
            warnings.append("版本日志条目不完整；历史仅作参考，不用于自动回退")
            break
    return project, assets, warnings


def _autosave_path(path: str | Path) -> Path:
    target = Path(path)
    return target.with_name(target.name + ".autosave.json")


def write_autosave(project: Project, path: str | Path) -> Path:
    payload = {
        "schema_version": MANIFEST_SCHEMA,
        "saved_at": utc_now(),
        "project_file": str(Path(path).name),
        "base_revision": project.revision,
        "project": project.to_dict(),
        "verification": "application-state-only; original assets stay in the committed .nssproj package",
    }
    target = _autosave_path(path)
    _atomic_write(target, _json_bytes(payload))
    return target


def check_autosave(path: str | Path) -> Dict[str, Any] | None:
    target = _autosave_path(path)
    if not target.is_file():
        return None
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
        if payload.get("schema_version") != MANIFEST_SCHEMA:
            return None
        Project.from_dict(payload["project"])
        committed = Path(path).stat().st_mtime if Path(path).exists() else 0.0
        stale = target.stat().st_mtime <= committed
        return {"path": str(target), "saved_at": payload.get("saved_at"), "revision": payload.get("base_revision"), "newer": not stale}
    except (OSError, KeyError, TypeError, json.JSONDecodeError, ValueError):
        return None


def clear_autosave(path: str | Path) -> None:
    _autosave_path(path).unlink(missing_ok=True)


def recover_autosave(path: str | Path) -> Project:
    payload = json.loads(_autosave_path(path).read_text(encoding="utf-8"))
    return Project.from_dict(payload["project"])


def rollback(project: Project, target_revision: int) -> Project:
    candidates = [e for e in project.journal if int(e.get("revision", -1)) == target_revision and "snapshot" in e]
    if not candidates:
        raise ProjectStoreError(f"没有可回退的版本 r{target_revision}")
    snapshot = copy.deepcopy(candidates[-1]["snapshot"])
    nxt = Project.from_dict(snapshot)
    nxt.journal = list(project.journal)
    nxt.revision = project.revision + 1
    nxt.updated_at = utc_now()
    nxt.journal.append(
        {
            "revision": nxt.revision,
            "parent_revision": project.revision,
            "command_id": f"CMD-{nxt.revision:06d}",
            "label": f"版本回退到 r{target_revision}（保留为新的修订）",
            "actor": "WorkBuddy-APP-01",
            "timestamp": utc_now(),
            "before_hash": project.state_hash(),
            "after_hash": nxt.state_hash(),
            "snapshot": nxt.state_dict(),
        }
    )
    return nxt


def nssproj_versions(project: Project) -> List[Dict[str, Any]]:
    rows = [
        {
            "revision": e.get("revision"),
            "label": e.get("label", ""),
            "actor": e.get("actor", ""),
            "timestamp": e.get("timestamp", ""),
            "snapshot": bool(e.get("snapshot")),
        }
        for e in project.journal
    ]
    return list(reversed(rows))


def nssproj_asset_summary(project: Project) -> List[Dict[str, str]]:
    return [
        {"asset_id": a.asset_id, "kind": a.kind, "name": a.name, "sha256": a.sha256, "immutable": str(a.immutable)}
        for a in project.source_assets.values()
    ]
