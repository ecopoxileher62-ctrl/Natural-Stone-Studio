"""Immutable style reference library (ABCDE originals + user imports)."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .canon import sha256_bytes
from .project import Project, SourceAsset, StyleEntry, new_id

REPO_ROOT = Path(__file__).resolve().parents[3]
MANIFEST_PATH = REPO_ROOT / "references" / "originals" / "MANIFEST.json"


def _safe_filename(name: str) -> str:
    stem = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]", "_", Path(name).name)[:80] or "image.bin"
    return stem


def load_builtin_manifest() -> List[Dict[str, Any]]:
    """Read the locked ABCDE register; verify every original byte hash."""
    if not MANIFEST_PATH.is_file():
        return []
    payload = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    records: List[Dict[str, Any]] = []
    for item in payload.get("images", []):
        rel = REPO_ROOT / item["repository_path"]
        record = dict(item)
        record["file_path"] = str(rel)
        record["available"] = rel.is_file()
        if record["available"]:
            raw = rel.read_bytes()
            record["hash_ok"] = sha256_bytes(raw) == item.get("sha256", "")
            record["bytes"] = len(raw)
        else:
            record["hash_ok"] = False
        records.append(record)
    return records


def import_style_bytes(
    project: Project,
    raw: bytes,
    filename: str,
    display_name: Optional[str] = None,
    origin: str = "user-import",
    tags: Optional[List[str]] = None,
) -> Tuple[SourceAsset, StyleEntry]:
    digest = sha256_bytes(raw)
    for entry in project.style_entries:
        if entry.source_sha256 == digest:
            raise ValueError("该图片字节已在意向图库中；不重复导入同一原图。")
    asset_id = new_id("SRC")
    asset = SourceAsset(
        asset_id=asset_id,
        kind="reference",
        name=_safe_filename(filename),
        sha256=digest,
        byte_size=len(raw),
        package_path=f"source/references/{asset_id}_{_safe_filename(filename)}",
        media_type="image/webp" if filename.lower().endswith(".webp") else "application/octet-stream",
        provenance=origin,
    )
    entry = StyleEntry(
        entry_id=new_id("STYLE"),
        display_name=display_name or Path(filename).stem,
        source_asset_id=asset_id,
        source_sha256=digest,
        profile_id=new_id("PROFILE"),
        tags=list(tags or []),
        origin=origin,
    )
    project.source_assets[asset_id] = asset
    project.style_entries.append(entry)
    return asset, entry


def add_builtin_style(project: Project, style_id: str) -> Tuple[SourceAsset, StyleEntry]:
    records = [r for r in load_builtin_manifest() if r.get("style_id") == style_id]
    if not records:
        raise ValueError(f"原图 {style_id} 不在当前登记清单中")
    record = records[0]
    if not record.get("available") or not record.get("hash_ok"):
        raise ValueError(f"原图 {style_id} 文件缺失或哈希不符，禁止导入")
    raw = Path(record["file_path"]).read_bytes()
    return import_style_bytes(
        project,
        raw,
        Path(record["repository_path"]).name,
        display_name=f"{style_id} 原始意向图（{record.get('revision', 'r?')}）",
        origin="builtin-abcde",
        tags=[style_id, str(record.get("revision", ""))],
    )


def archive_style(project: Project, entry_id: str) -> None:
    for entry in project.style_entries:
        if entry.entry_id == entry_id:
            entry.status = "archived"  # versioned entries are never destructively removed
            return
    raise ValueError("未找到意向图条目")


def style_asset_bytes(project: Project, entry: StyleEntry, assets: Dict[str, bytes]) -> Optional[bytes]:
    raw = assets.get(entry.source_asset_id)
    if raw is None:
        return None
    if hashlib.sha256(raw).hexdigest() != entry.source_sha256:
        return None
    return raw
