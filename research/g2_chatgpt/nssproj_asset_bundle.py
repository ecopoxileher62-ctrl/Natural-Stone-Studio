"""Strict APP-01 .nssproj reader and G2 manifest-pinned asset bundle builder.

This module reads the current APP-01 ZIP profile without importing APP-01 code.
It verifies package inventory and every immutable source byte before creating a
temporary, content-addressed asset root for NSSAssetResolver. The generated
manifest SHA is computed by this trusted host-side adapter, never read from a
generation request. Hash integrity does not establish supplier authenticity.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import uuid
import zipfile
from typing import Any

from g0_execution_plan import (
    G0ExecutionPlanError,
    STYLE_PROFILE_NAMESPACE,
    resolve_style_profile,
)
from vendor_asset_resolver import NSSAssetResolver

HEX64 = re.compile(r"^[a-fA-F0-9]{64}$")
PROJECT_SCHEMA = "1.0"
MANIFEST_SCHEMA = "1.0"
MAX_PACKAGE_UNCOMPRESSED_BYTES = 256 * 1024 * 1024
MAX_ASSET_BYTES = 50 * 1024 * 1024
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_JOURNAL_BYTES = 5 * 1024 * 1024
MAX_ASSET_COUNT = 2048

EXPECTED_PROJECT_KEYS = {
    "project_id", "name", "schema_version", "revision", "units",
    "created_at", "updated_at", "app_version", "regions", "boundaries",
    "style_entries", "stock_specs", "source_assets", "journal",
}
# The application keeps its own workspace state in the project: the CAD
# asset key, the per-region settings and the version history. The project
# package contract says that unknown optional metadata is preserved and
# that only unknown required fields block an open, so this field is known
# optional metadata. It carries no engine input: the region, style and
# stock records are what the engine binds to.
OPTIONAL_PROJECT_KEYS = {"workspace"}
EXPECTED_MANIFEST_KEYS = {
    "schema_version", "project_id", "name", "revision", "units",
    "created_at", "updated_at", "app_version", "assets", "qa_states",
    "engine_port", "directory_contract",
}
EXPECTED_ASSET_KEYS = {
    "asset_id", "kind", "name", "sha256", "byte_size", "package_path",
    "media_type", "provenance", "immutable",
}
EXPECTED_MANIFEST_ASSET_KEYS = {
    "asset_id", "kind", "package_path", "sha256", "byte_size",
}
EXPECTED_DIRECTORY_CONTRACT = {
    "manifest.json", "project.json", "history/journal.jsonl",
    "source/cad/", "source/references/", "config/styles/",
    "config/regions/", "model/", "runs/", "qa/", "delivery/", "autosave/",
}
EXPECTED_DIRECTORY_MEMBERS = {
    "source/cad", "source/references", "config/styles",
    "config/regions", "model", "runs", "qa", "delivery", "autosave",
}
ALLOWED_SOURCE_PREFIX = {
    "cad": "source/cad/",
    "reference": "source/references/",
}


class NSSProjectAssetBundleError(ValueError):
    """A .nssproj package cannot be trusted as an immutable G2 asset source."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ProjectAssetRef:
    asset_id: str
    uri: str
    sha256: str
    asset_kind: str
    media_type: str
    size_bytes: int
    package_path: str


def _reject_duplicate_json_keys(pairs: list[tuple[str, object]]) -> dict:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise NSSProjectAssetBundleError(
                "DUPLICATE_JSON_KEY", f"duplicate JSON object key: {key}"
            )
        result[key] = value
    return result


def _strict_json(raw: bytes, label: str) -> Any:
    try:
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=lambda value: (_ for _ in ()).throw(
                NSSProjectAssetBundleError("INVALID_JSON_NUMBER", f"{label} contains {value}")
            ),
        )
    except NSSProjectAssetBundleError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise NSSProjectAssetBundleError("INVALID_PROJECT_JSON", f"{label} is not strict UTF-8 JSON") from exc


def _safe_member_name(name: str, *, directory: bool = False) -> str:
    if (
        not isinstance(name, str)
        or not name
        or "\\" in name
        or "\x00" in name
        or name.startswith("/")
        or re.match(r"^[A-Za-z]:", name)
    ):
        raise NSSProjectAssetBundleError("UNSAFE_ZIP_PATH", "ZIP member path is not a canonical relative POSIX path")
    normalized = name[:-1] if directory and name.endswith("/") else name
    path = PurePosixPath(normalized)
    if (
        not normalized
        or path.is_absolute()
        or any(part in ("", ".", "..") for part in path.parts)
        or path.as_posix() != normalized
    ):
        raise NSSProjectAssetBundleError("UNSAFE_ZIP_PATH", f"ZIP member path contains traversal or non-canonical segments: {name}")
    return normalized


def _image_media_type(raw: bytes) -> str | None:
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if raw.startswith(b"BM"):
        return "image/bmp"
    if raw.startswith((b"II*\x00", b"MM\x00*")):
        return "image/tiff"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return None


def _safe_suffix(name: str) -> str:
    suffix = Path(name).suffix.lower()
    if re.fullmatch(r"\.[a-z0-9]{1,10}", suffix):
        return suffix
    return ".bin"


def _finite_matrix(value: Any) -> bool:
    if not isinstance(value, list) or len(value) != 3:
        return False
    for row in value:
        if not isinstance(row, list) or len(row) != 3:
            return False
        for cell in row:
            if isinstance(cell, bool) or not isinstance(cell, (int, float)) or not math.isfinite(float(cell)):
                return False
    return True


class NSSProjectAssetBundle:
    """Context-managed, verified, temporary asset store derived from .nssproj.

    Example:
        with NSSProjectAssetBundle(path) as bundle:
            adapter = G2WorkerProcessAdapter(
                asset_root=bundle.asset_root,
                asset_manifest_sha256=bundle.manifest_sha256,
            )
            # Build a G1 request using bundle.boundary_source_asset(...) and
            # bundle.style_profile_for_entry(...), then call adapter.generate.
    """

    def __init__(
        self,
        project_path: str | Path,
        *,
        max_package_bytes: int = MAX_PACKAGE_UNCOMPRESSED_BYTES,
        max_asset_bytes: int = MAX_ASSET_BYTES,
    ):
        raw_project_path = Path(project_path)
        if raw_project_path.is_symlink():
            raise NSSProjectAssetBundleError("PROJECT_PATH_SYMLINK", "the selected .nssproj path must not be a symlink")
        self.project_path = raw_project_path.resolve()
        if self.project_path.suffix.lower() != ".nssproj":
            raise NSSProjectAssetBundleError("PROJECT_EXTENSION_INVALID", "only .nssproj packages are accepted")
        if not isinstance(max_package_bytes, int) or isinstance(max_package_bytes, bool) or max_package_bytes <= 0:
            raise ValueError("max_package_bytes must be a positive integer")
        if not isinstance(max_asset_bytes, int) or isinstance(max_asset_bytes, bool) or max_asset_bytes <= 0:
            raise ValueError("max_asset_bytes must be a positive integer")
        if max_asset_bytes > 50 * 1024 * 1024:
            raise ValueError("max_asset_bytes cannot exceed the G2 resolver's 50 MiB limit")
        self.max_package_bytes = max_package_bytes
        self.max_asset_bytes = max_asset_bytes
        self._temporary: tempfile.TemporaryDirectory | None = None
        self._asset_root: Path | None = None
        self._manifest_sha256: str | None = None
        self.project: dict | None = None
        self.manifest: dict | None = None
        self.asset_refs: dict[str, ProjectAssetRef] = {}
        self._stock_specs: list[dict] = []

    def __enter__(self) -> "NSSProjectAssetBundle":
        try:
            self._load_and_build()
        except Exception:
            self.close()
            raise
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    def close(self) -> None:
        if self._temporary is not None:
            self._temporary.cleanup()
        self._temporary = None
        self._asset_root = None
        self._manifest_sha256 = None

    @property
    def asset_root(self) -> str:
        if self._asset_root is None:
            raise NSSProjectAssetBundleError("BUNDLE_NOT_OPEN", "use the bundle inside its with-context")
        return str(self._asset_root)

    @property
    def manifest_sha256(self) -> str:
        if self._manifest_sha256 is None:
            raise NSSProjectAssetBundleError("BUNDLE_NOT_OPEN", "use the bundle inside its with-context")
        return self._manifest_sha256

    @property
    def g1_project_id(self) -> str:
        project = self._require_project()
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:nss-project:{project['project_id']}"))

    @property
    def supplier_evidence(self) -> list[dict]:
        """StockSpec fields are metadata only; no supplier document is inferred."""
        rows = []
        for spec in self._stock_specs:
            rows.append({
                "spec_id": spec.get("spec_id"),
                "vendor": spec.get("vendor"),
                "specification_code": spec.get("code"),
                "source_document_asset_id": None,
                "supplier_document_verified": False,
                "verification": "NOT VERIFIED",
                "blocker": "SUPPLIER_DOCUMENT_NOT_VERIFIED",
            })
        return deepcopy(rows)

    def _require_project(self) -> dict:
        if self.project is None:
            raise NSSProjectAssetBundleError("BUNDLE_NOT_OPEN", "use the bundle inside its with-context")
        return self.project

    def _load_and_build(self) -> None:
        if not self.project_path.is_file():
            raise NSSProjectAssetBundleError("PROJECT_FILE_MISSING", "the .nssproj file does not exist")
        try:
            with zipfile.ZipFile(self.project_path, "r") as archive:
                infos = archive.infolist()
                info_by_name = self._validate_zip_inventory(infos)
                bad_member = archive.testzip()
                if bad_member is not None:
                    raise NSSProjectAssetBundleError("ZIP_CRC_FAILED", f"ZIP CRC check failed for {bad_member}")

                manifest_raw = self._read_member(archive, info_by_name, "manifest.json", MAX_JSON_BYTES)
                project_raw = self._read_member(archive, info_by_name, "project.json", MAX_JSON_BYTES)
                journal_raw = self._read_member(archive, info_by_name, "history/journal.jsonl", MAX_JOURNAL_BYTES)
                manifest = _strict_json(manifest_raw, "manifest.json")
                project = _strict_json(project_raw, "project.json")
                self._validate_project_and_manifest(manifest, project, journal_raw, info_by_name)
                raw_assets = self._read_and_verify_assets(archive, info_by_name, project)
        except NSSProjectAssetBundleError:
            raise
        except (OSError, zipfile.BadZipFile, RuntimeError, KeyError) as exc:
            raise NSSProjectAssetBundleError("PROJECT_PACKAGE_UNREADABLE", f"could not safely read .nssproj package: {exc}") from exc

        self.manifest = manifest
        self.project = project
        self._stock_specs = deepcopy(project.get("stock_specs", []))
        self._build_resolver_root(raw_assets, project)

    def _validate_zip_inventory(self, infos: list[zipfile.ZipInfo]) -> dict[str, zipfile.ZipInfo]:
        if not infos:
            raise NSSProjectAssetBundleError("EMPTY_PROJECT_PACKAGE", ".nssproj ZIP has no members")
        names = [info.filename for info in infos]
        if len(names) != len(set(names)):
            raise NSSProjectAssetBundleError("DUPLICATE_ZIP_MEMBER", ".nssproj contains duplicate ZIP member names")
        total = 0
        info_by_name: dict[str, zipfile.ZipInfo] = {}
        normalized_names: set[str] = set()
        for info in infos:
            is_dir = info.is_dir()
            normalized = _safe_member_name(info.filename, directory=is_dir)
            if normalized in normalized_names:
                raise NSSProjectAssetBundleError("DUPLICATE_NORMALIZED_ZIP_PATH", f"multiple ZIP names normalize to the same path: {normalized}")
            normalized_names.add(normalized)
            mode = info.external_attr >> 16
            file_type = stat.S_IFMT(mode)
            if file_type == stat.S_IFLNK:
                raise NSSProjectAssetBundleError("ZIP_SYMLINK_REJECTED", f"symbolic link is forbidden: {info.filename}")
            if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise NSSProjectAssetBundleError("ZIP_SPECIAL_FILE_REJECTED", f"special ZIP member is forbidden: {info.filename}")
            if is_dir and file_type == stat.S_IFREG or (not is_dir and file_type == stat.S_IFDIR):
                raise NSSProjectAssetBundleError("ZIP_MEMBER_TYPE_MISMATCH", f"ZIP member type conflicts with its path: {info.filename}")
            if is_dir:
                if normalized not in EXPECTED_DIRECTORY_MEMBERS or info.file_size != 0:
                    raise NSSProjectAssetBundleError("UNEXPECTED_ZIP_DIRECTORY", f"unexpected project directory: {info.filename}")
            else:
                total += info.file_size
                if total > self.max_package_bytes:
                    raise NSSProjectAssetBundleError("PROJECT_PACKAGE_TOO_LARGE", "uncompressed project package exceeds the configured limit")
                if normalized in ("manifest.json", "project.json") and info.file_size > MAX_JSON_BYTES:
                    raise NSSProjectAssetBundleError("PROJECT_JSON_TOO_LARGE", f"{normalized} exceeds the configured limit")
                if normalized == "history/journal.jsonl" and info.file_size > MAX_JOURNAL_BYTES:
                    raise NSSProjectAssetBundleError("PROJECT_JOURNAL_TOO_LARGE", "project journal exceeds the configured limit")
                if normalized not in ("manifest.json", "project.json", "history/journal.jsonl") and not normalized.startswith(("source/cad/", "source/references/")):
                    raise NSSProjectAssetBundleError("UNEXPECTED_ZIP_MEMBER", f"unexpected project package file: {normalized}")
                if info.file_size > self.max_asset_bytes and normalized.startswith("source/"):
                    raise NSSProjectAssetBundleError("PROJECT_ASSET_TOO_LARGE", f"asset exceeds the G2 resolver limit: {normalized}")
                if info.file_size and (info.compress_size == 0 or info.file_size / info.compress_size > 1000):
                    raise NSSProjectAssetBundleError("ZIP_COMPRESSION_RATIO_EXCEEDED", f"suspicious ZIP compression ratio: {normalized}")
            info_by_name[normalized] = info
        for required in ("manifest.json", "project.json", "history/journal.jsonl"):
            if required not in info_by_name:
                raise NSSProjectAssetBundleError("PROJECT_MEMBER_MISSING", f"required package member is missing: {required}")
        return info_by_name

    @staticmethod
    def _read_member(
        archive: zipfile.ZipFile,
        info_by_name: dict[str, zipfile.ZipInfo],
        name: str,
        max_bytes: int,
    ) -> bytes:
        info = info_by_name.get(name)
        if info is None or info.is_dir():
            raise NSSProjectAssetBundleError("PROJECT_MEMBER_MISSING", f"required package member is missing: {name}")
        if info.file_size > max_bytes:
            raise NSSProjectAssetBundleError("PROJECT_MEMBER_TOO_LARGE", f"package member exceeds limit: {name}")
        raw = archive.read(info)
        if len(raw) != info.file_size:
            raise NSSProjectAssetBundleError("PROJECT_MEMBER_SIZE_MISMATCH", f"package member size changed: {name}")
        return raw

    def _validate_project_and_manifest(
        self,
        manifest: Any,
        project: Any,
        journal_raw: bytes,
        info_by_name: dict[str, zipfile.ZipInfo],
    ) -> None:
        if not isinstance(manifest, dict) or set(manifest) != EXPECTED_MANIFEST_KEYS:
            raise NSSProjectAssetBundleError("MANIFEST_FIELD_SET_INVALID", "manifest.json does not match APP-01 package v1.0 fields")
        if not isinstance(project, dict) or (set(project) - OPTIONAL_PROJECT_KEYS) != EXPECTED_PROJECT_KEYS:
            raise NSSProjectAssetBundleError("PROJECT_FIELD_SET_INVALID", "project.json does not match APP-01 project v1.0 fields")
        if manifest.get("schema_version") != MANIFEST_SCHEMA or project.get("schema_version") != PROJECT_SCHEMA:
            raise NSSProjectAssetBundleError("PROJECT_SCHEMA_UNSUPPORTED", "only APP-01 project/manifest schema 1.0 is accepted")
        if project.get("units") != "mm" or manifest.get("units") != "mm":
            raise NSSProjectAssetBundleError("PROJECT_UNITS_UNSUPPORTED", "G2 project asset bridge requires project units=mm")
        for key in ("project_id", "name", "revision", "units", "created_at", "updated_at", "app_version"):
            if manifest.get(key) != project.get(key):
                raise NSSProjectAssetBundleError("PROJECT_MANIFEST_MISMATCH", f"manifest/project mismatch at {key}")
        if not isinstance(project.get("project_id"), str) or not project["project_id"].strip():
            raise NSSProjectAssetBundleError("PROJECT_ID_INVALID", "project_id must be a non-empty string")
        if not isinstance(project.get("revision"), int) or isinstance(project.get("revision"), bool) or project["revision"] < 0 or not isinstance(manifest.get("revision"), int) or isinstance(manifest.get("revision"), bool):
            raise NSSProjectAssetBundleError("PROJECT_REVISION_INVALID", "project revision must be a non-negative integer")
        if not isinstance(project.get("name"), str) or not project["name"].strip():
            raise NSSProjectAssetBundleError("PROJECT_NAME_INVALID", "project name must be non-empty")
        if not isinstance(project.get("source_assets"), dict):
            raise NSSProjectAssetBundleError("PROJECT_ASSET_INDEX_INVALID", "project.source_assets must be an object")
        if not isinstance(project.get("boundaries"), dict) or not isinstance(project.get("style_entries"), list):
            raise NSSProjectAssetBundleError("PROJECT_REFERENCES_INVALID", "project boundaries/styles have invalid containers")
        if not isinstance(project.get("regions"), list) or not isinstance(project.get("stock_specs"), list):
            raise NSSProjectAssetBundleError("PROJECT_REGIONS_OR_STOCK_INVALID", "project regions/stock_specs have invalid containers")
        if not isinstance(project.get("journal"), list):
            raise NSSProjectAssetBundleError("PROJECT_JOURNAL_INVALID", "project journal must be an array")
        if not isinstance(manifest.get("assets"), list) or not isinstance(manifest.get("directory_contract"), list):
            raise NSSProjectAssetBundleError("MANIFEST_ASSET_INDEX_INVALID", "manifest assets/directory_contract have invalid containers")
        if (
            not all(isinstance(item, str) for item in manifest["directory_contract"])
            or len(manifest["directory_contract"]) != len(set(manifest["directory_contract"]))
            or set(manifest["directory_contract"]) != EXPECTED_DIRECTORY_CONTRACT
        ):
            raise NSSProjectAssetBundleError("DIRECTORY_CONTRACT_MISMATCH", "manifest directory contract differs from APP-01 package v1.0")
        if not isinstance(manifest.get("qa_states"), dict) or not isinstance(manifest.get("engine_port"), dict):
            raise NSSProjectAssetBundleError("MANIFEST_STATUS_INVALID", "manifest QA/engine status metadata is invalid")

        journal_entries = []
        for line_number, line in enumerate(journal_raw.splitlines(), start=1):
            if not line.strip():
                continue
            journal_entries.append(_strict_json(line, f"history/journal.jsonl line {line_number}"))
        if journal_entries != project["journal"]:
            raise NSSProjectAssetBundleError("PROJECT_JOURNAL_MISMATCH", "history/journal.jsonl differs from project.json journal")

        self._validate_asset_inventory(manifest["assets"], project["source_assets"], info_by_name)
        self._validate_project_references(project)

    def _validate_asset_inventory(
        self,
        manifest_assets: list,
        project_assets: dict,
        info_by_name: dict[str, zipfile.ZipInfo],
    ) -> None:
        if len(project_assets) > MAX_ASSET_COUNT or len(manifest_assets) > MAX_ASSET_COUNT:
            raise NSSProjectAssetBundleError("PROJECT_ASSET_COUNT_EXCEEDED", "project contains too many source assets")
        expected_by_id: dict[str, dict] = {}
        expected_paths: set[str] = set()
        for asset_id, asset in project_assets.items():
            if not isinstance(asset, dict) or set(asset) != EXPECTED_ASSET_KEYS:
                raise NSSProjectAssetBundleError("PROJECT_ASSET_FIELDS_INVALID", f"source asset {asset_id} has an invalid field set")
            if asset.get("asset_id") != asset_id:
                raise NSSProjectAssetBundleError("PROJECT_ASSET_ID_MISMATCH", f"source asset key does not match asset_id: {asset_id}")
            kind = asset.get("kind")
            if not isinstance(kind, str) or kind not in ALLOWED_SOURCE_PREFIX:
                raise NSSProjectAssetBundleError("PROJECT_ASSET_KIND_UNSUPPORTED", f"unsupported APP-01 source asset kind: {kind}")
            if not isinstance(asset.get("name"), str) or not asset["name"] or Path(asset["name"]).name != asset["name"] or "/" in asset["name"] or "\\" in asset["name"] or "\x00" in asset["name"]:
                raise NSSProjectAssetBundleError("PROJECT_ASSET_NAME_INVALID", f"source asset name is unsafe: {asset_id}")
            digest = asset.get("sha256")
            if not isinstance(digest, str) or not HEX64.fullmatch(digest):
                raise NSSProjectAssetBundleError("PROJECT_ASSET_SHA_INVALID", f"source asset SHA-256 is invalid: {asset_id}")
            size = asset.get("byte_size")
            if not isinstance(size, int) or isinstance(size, bool) or size <= 0 or size > self.max_asset_bytes:
                raise NSSProjectAssetBundleError("PROJECT_ASSET_SIZE_INVALID", f"source asset byte_size is invalid: {asset_id}")
            if asset.get("immutable") is not True:
                raise NSSProjectAssetBundleError("MUTABLE_SOURCE_ASSET_REJECTED", f"source asset must be immutable: {asset_id}")
            if not isinstance(asset.get("media_type"), str) or not asset["media_type"].strip() or any(char in asset["media_type"] for char in ("\r", "\n")):
                raise NSSProjectAssetBundleError("PROJECT_ASSET_MEDIA_TYPE_INVALID", f"source asset media_type is invalid: {asset_id}")
            if not isinstance(asset.get("provenance"), str) or not asset["provenance"].strip():
                raise NSSProjectAssetBundleError("PROJECT_ASSET_PROVENANCE_INVALID", f"source asset provenance is invalid: {asset_id}")
            package_path = asset.get("package_path")
            safe_path = _safe_member_name(package_path)
            if not safe_path.startswith(ALLOWED_SOURCE_PREFIX[kind]):
                raise NSSProjectAssetBundleError("PROJECT_ASSET_PATH_KIND_MISMATCH", f"source asset path does not match kind: {asset_id}")
            if safe_path in expected_paths:
                raise NSSProjectAssetBundleError("DUPLICATE_PROJECT_ASSET_PATH", f"multiple assets share package_path: {safe_path}")
            if kind == "cad" and PurePosixPath(safe_path).suffix.lower() != ".dxf":
                raise NSSProjectAssetBundleError("UNSUPPORTED_CAD_FORMAT", "G2 native source resolver accepts DXF only; DWG is not silently converted")
            expected_paths.add(safe_path)
            expected_by_id[asset_id] = {
                "asset_id": asset_id,
                "kind": kind,
                "package_path": safe_path,
                "sha256": digest.lower(),
                "byte_size": size,
            }

        manifest_by_id: dict[str, dict] = {}
        for item in manifest_assets:
            if not isinstance(item, dict) or set(item) != EXPECTED_MANIFEST_ASSET_KEYS:
                raise NSSProjectAssetBundleError("MANIFEST_ASSET_FIELDS_INVALID", "manifest asset entry has an invalid field set")
            asset_id = item.get("asset_id")
            if (
                not isinstance(asset_id, str)
                or not isinstance(item.get("kind"), str)
                or not isinstance(item.get("package_path"), str)
                or not isinstance(item.get("sha256"), str)
                or not isinstance(item.get("byte_size"), int)
                or isinstance(item.get("byte_size"), bool)
                or asset_id in manifest_by_id
            ):
                raise NSSProjectAssetBundleError("DUPLICATE_MANIFEST_ASSET_ID", "manifest contains duplicate or invalid asset IDs")
            manifest_by_id[asset_id] = item
        if manifest_by_id != expected_by_id:
            raise NSSProjectAssetBundleError("PROJECT_MANIFEST_ASSET_INVENTORY_MISMATCH", "manifest asset inventory does not exactly match project.source_assets")
        package_source_files = {
            name for name, info in info_by_name.items()
            if not info.is_dir() and name.startswith("source/")
        }
        if package_source_files != expected_paths:
            raise NSSProjectAssetBundleError("UNLISTED_SOURCE_PACKAGE_MEMBER", "source/ ZIP files do not exactly match the manifest/project asset inventory")
        for asset_id, item in expected_by_id.items():
            info = info_by_name.get(item["package_path"])
            if info is None or info.is_dir():
                raise NSSProjectAssetBundleError("PROJECT_ASSET_FILE_MISSING", f"source asset bytes are missing: {asset_id}")
            if info.file_size != item["byte_size"]:
                raise NSSProjectAssetBundleError("PROJECT_ASSET_SIZE_MISMATCH", f"source asset size differs from project metadata: {asset_id}")

    def _validate_project_references(self, project: dict) -> None:
        assets = project["source_assets"]
        boundary_ids = set(project["boundaries"])
        style_ids: set[str] = set()
        stock_ids: set[str] = set()
        for key, boundary in project["boundaries"].items():
            if not isinstance(boundary, dict) or boundary.get("boundary_id") != key:
                raise NSSProjectAssetBundleError("BOUNDARY_ID_MISMATCH", f"boundary key/id mismatch: {key}")
            source_id = boundary.get("source_asset_id")
            if not isinstance(source_id, str) or source_id not in assets or assets[source_id]["kind"] != "cad":
                raise NSSProjectAssetBundleError("BOUNDARY_SOURCE_ASSET_INVALID", f"boundary has no verified CAD source asset: {key}")
            if boundary.get("source_units") not in ("mm", "cm", "m", "inch", "feet", "unitless"):
                raise NSSProjectAssetBundleError("BOUNDARY_SOURCE_UNITS_INVALID", f"boundary source units are invalid: {key}")
            if not _finite_matrix(boundary.get("transform")):
                raise NSSProjectAssetBundleError("BOUNDARY_TRANSFORM_INVALID", f"boundary transform is not a finite 3x3 matrix: {key}")
        for entry in project["style_entries"]:
            if not isinstance(entry, dict) or not isinstance(entry.get("entry_id"), str):
                raise NSSProjectAssetBundleError("STYLE_ENTRY_INVALID", "style entry is missing entry_id")
            if entry["entry_id"] in style_ids:
                raise NSSProjectAssetBundleError("DUPLICATE_STYLE_ENTRY", f"duplicate style entry: {entry['entry_id']}")
            style_ids.add(entry["entry_id"])
            source_id = entry.get("source_asset_id")
            if not isinstance(source_id, str) or source_id not in assets or assets[source_id]["kind"] != "reference":
                raise NSSProjectAssetBundleError("STYLE_SOURCE_ASSET_INVALID", f"style entry has no reference asset: {entry['entry_id']}")
            if not isinstance(entry.get("source_sha256"), str) or entry["source_sha256"].lower() != assets[source_id]["sha256"].lower():
                raise NSSProjectAssetBundleError("STYLE_SOURCE_HASH_MISMATCH", f"style entry source SHA differs from reference asset: {entry['entry_id']}")
        for spec in project["stock_specs"]:
            if not isinstance(spec, dict) or not isinstance(spec.get("spec_id"), str):
                raise NSSProjectAssetBundleError("STOCK_SPEC_INVALID", "stock specification is missing spec_id")
            if spec["spec_id"] in stock_ids:
                raise NSSProjectAssetBundleError("DUPLICATE_STOCK_SPEC", f"duplicate stock spec: {spec['spec_id']}")
            stock_ids.add(spec["spec_id"])
        for region in project["regions"]:
            if not isinstance(region, dict):
                raise NSSProjectAssetBundleError("REGION_INVALID", "region entry is not an object")
            if not isinstance(region.get("boundary_id"), str) or region["boundary_id"] not in boundary_ids:
                raise NSSProjectAssetBundleError("REGION_BOUNDARY_REFERENCE_INVALID", "region references a missing boundary")
            if not isinstance(region.get("style_entry_id"), str) or region["style_entry_id"] not in style_ids:
                raise NSSProjectAssetBundleError("REGION_STYLE_REFERENCE_INVALID", "region references a missing style entry")
            if not isinstance(region.get("stock_ids"), list) or any(not isinstance(stock_id, str) or stock_id not in stock_ids for stock_id in region["stock_ids"]):
                raise NSSProjectAssetBundleError("REGION_STOCK_REFERENCE_INVALID", "region references a missing stock specification")

    def _read_and_verify_assets(
        self,
        archive: zipfile.ZipFile,
        info_by_name: dict[str, zipfile.ZipInfo],
        project: dict,
    ) -> dict[str, bytes]:
        raw_assets: dict[str, bytes] = {}
        for asset_id, asset in project["source_assets"].items():
            raw = self._read_member(archive, info_by_name, asset["package_path"], self.max_asset_bytes)
            if len(raw) != asset["byte_size"]:
                raise NSSProjectAssetBundleError("PROJECT_ASSET_SIZE_MISMATCH", f"source asset byte count mismatch: {asset_id}")
            if sha256(raw).hexdigest().lower() != asset["sha256"].lower():
                raise NSSProjectAssetBundleError("PROJECT_ASSET_HASH_MISMATCH", f"source asset SHA-256 mismatch: {asset_id}")
            raw_assets[asset_id] = raw
        return raw_assets

    def _build_resolver_root(self, raw_assets: dict[str, bytes], project: dict) -> None:
        self._temporary = tempfile.TemporaryDirectory(prefix="nss-g2-project-assets-")
        root = Path(self._temporary.name)
        style_asset_ids = {entry["source_asset_id"] for entry in project["style_entries"]}
        manifest_entries: list[dict] = []
        content_entries: dict[tuple[str, str], dict] = {}
        refs: dict[str, ProjectAssetRef] = {}

        for asset_id, asset in project["source_assets"].items():
            raw = raw_assets[asset_id]
            digest = asset["sha256"].lower()
            if asset["kind"] == "cad":
                if asset["media_type"].lower() not in ("application/dxf", "application/octet-stream"):
                    raise NSSProjectAssetBundleError("ASSET_MEDIA_TYPE_MISMATCH", f"CAD asset media_type is not DXF/octet-stream: {asset_id}")
                asset_kind = "source_cad"
                media_type = "application/dxf"
            else:
                image_type = _image_media_type(raw)
                if asset_id in style_asset_ids and image_type:
                    declared_media_type = asset["media_type"].lower()
                    if declared_media_type not in ("application/octet-stream", image_type):
                        raise NSSProjectAssetBundleError("ASSET_MEDIA_TYPE_MISMATCH", f"style image media_type conflicts with its file signature: {asset_id}")
                    asset_kind = "style_image"
                    media_type = image_type
                else:
                    asset_kind = "unclassified_reference"
                    media_type = image_type or asset["media_type"]
            uri = f"nss-asset://{asset_kind}/{digest}"
            key = (asset_kind, digest)
            if key not in content_entries:
                suffix = ".dxf" if asset_kind == "source_cad" else _safe_suffix(asset["name"])
                relative_path = f"assets/{asset_kind}/{digest}{suffix}"
                destination = root / PurePosixPath(relative_path)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(raw)
                entry = {
                    "uri": uri,
                    "relative_path": relative_path,
                    "sha256": digest,
                    "media_type": media_type,
                    "asset_kind": asset_kind,
                }
                content_entries[key] = entry
                manifest_entries.append(entry)
            else:
                if content_entries[key]["media_type"] != media_type:
                    raise NSSProjectAssetBundleError("DUPLICATE_CONTENT_MEDIA_TYPE_MISMATCH", f"same content has conflicting media types: {asset_id}")
            refs[asset_id] = ProjectAssetRef(
                asset_id=asset_id,
                uri=uri,
                sha256=digest,
                asset_kind=asset_kind,
                media_type=media_type,
                size_bytes=len(raw),
                package_path=asset["package_path"],
            )

        manifest_entries.sort(key=lambda entry: entry["uri"])
        manifest_bytes = json.dumps(
            {"schema_version": "1.0", "assets": manifest_entries},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        (root / "asset-manifest.json").write_bytes(manifest_bytes)
        self._asset_root = root
        self._manifest_sha256 = sha256(manifest_bytes).hexdigest()
        self.asset_refs = refs

    def asset_uri_for_id(self, asset_id: str) -> str:
        ref = self.asset_refs.get(asset_id)
        if ref is None:
            raise NSSProjectAssetBundleError("PROJECT_ASSET_ID_UNKNOWN", f"unknown source asset ID: {asset_id}")
        return ref.uri

    def source_asset_for_boundary(self, boundary_id: str) -> ProjectAssetRef:
        project = self._require_project()
        boundary = project["boundaries"].get(boundary_id)
        if boundary is None:
            raise NSSProjectAssetBundleError("BOUNDARY_ID_UNKNOWN", f"unknown boundary ID: {boundary_id}")
        ref = self.asset_refs[boundary["source_asset_id"]]
        if ref.asset_kind != "source_cad":
            raise NSSProjectAssetBundleError("BOUNDARY_SOURCE_KIND_MISMATCH", "boundary source did not resolve as source_cad")
        return ref

    def style_profile_for_entry(self, entry_id: str) -> dict:
        project = self._require_project()
        entry = next((item for item in project["style_entries"] if item["entry_id"] == entry_id), None)
        if entry is None:
            raise NSSProjectAssetBundleError("STYLE_ENTRY_UNKNOWN", f"unknown style entry ID: {entry_id}")
        ref = self.asset_refs[entry["source_asset_id"]]
        if ref.asset_kind != "style_image":
            raise NSSProjectAssetBundleError("STYLE_REFERENCE_NOT_IMAGE", "style source asset is not a verified image")
        digest = ref.sha256.lower()
        deterministic_profile_id = str(
            uuid.uuid5(STYLE_PROFILE_NAMESPACE, f"g0-style-profile:{digest}")
        )
        try:
            profile = resolve_style_profile({
                "source_image_sha256": digest,
                "profile_id": deterministic_profile_id,
            })
        except G0ExecutionPlanError as exc:
            raise NSSProjectAssetBundleError(exc.code, str(exc)) from exc
        profiles_path = Path(__file__).resolve().parents[2] / "development" / "records" / "G0-FIVE-JUNCTIONS" / "profiles.json"
        profile_version = "sha256:" + sha256(profiles_path.read_bytes()).hexdigest()
        return {
            **profile,
            "profile_version": profile_version,
            "source_asset_uri": ref.uri,
            "source_asset_size_bytes": ref.size_bytes,
        }

    def stock_spec_evidence(self) -> list[dict]:
        return self.supplier_evidence

    def asset_resolver(self) -> NSSAssetResolver:
        return NSSAssetResolver(
            self.asset_root,
            expected_manifest_sha256=self.manifest_sha256,
            max_asset_bytes=self.max_asset_bytes,
        )

    def verification_summary(self) -> dict:
        project = self._require_project()
        return {
            "project_package_integrity": "PASS",
            "source_asset_count": len(self.asset_refs),
            "source_asset_bytes": "SHA256_AND_SIZE_VERIFIED",
            "project_qa_states": "UNTRUSTED_METADATA",
            "engine_port_claim": "UNTRUSTED_METADATA",
            "supplier_evidence": "NOT_VERIFIED",
            "production_generation": "BLOCKED",
            "project_id": project["project_id"],
            "g1_project_id": self.g1_project_id,
            "project_revision": project["revision"],
            "units": project["units"],
        }
