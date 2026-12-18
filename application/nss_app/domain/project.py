"""Versioned project state for the APP-01 prototype.

All user-facing edits go through a command (see commands.py). The stored state
is a project package as described by architecture/G1/PROJECT-PACKAGE.md.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from .canon import sha256_json

SCHEMA_VERSION = "1.0"
APP_VERSION = "APP-01-PROTOTYPE/0.1.0"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


@dataclass
class SourceAsset:
    asset_id: str
    kind: str  # cad | reference
    name: str
    sha256: str
    byte_size: int
    package_path: str
    media_type: str = "application/octet-stream"
    provenance: str = "user-import"
    immutable: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SourceAsset":
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


@dataclass
class Boundary:
    boundary_id: str
    source_asset_id: Optional[str]
    source_units: str
    transform: List[List[float]] = field(default_factory=lambda: [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]])
    rings: List[Dict[str, Any]] = field(default_factory=list)  # role outer|hole|obstacle, points [[x,y],...]
    unsupported_entities: List[str] = field(default_factory=list)
    issues: List[Dict[str, str]] = field(default_factory=list)
    validation: str = "NOT VERIFIED"
    source_mapping: str = "NOT VERIFIED — native source-interval mapping is G2/G3 work"

    def area_m2(self) -> float:
        area = 0.0
        for ring in self.rings:
            pts = ring.get("points", [])
            if len(pts) < 3:
                continue
            s = 0.0
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                s += x1 * y2 - x2 * y1
            a = abs(s) / 2.0
            area += a if ring.get("role") == "outer" else -a
        return area / 1_000_000.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Boundary":
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


@dataclass
class Region:
    region_id: str
    code: str
    name: str
    boundary_id: Optional[str] = None
    enabled: bool = True
    style_entry_id: Optional[str] = None
    stock_ids: List[str] = field(default_factory=list)
    params: Dict[str, Any] = field(
        default_factory=lambda: {
            "joint_width_mm": 0,
            "thickness_mm": None,
            "max_area_mm2": None,
            "grade_control_mode": "style_priority",
        }
    )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Region":
        obj = cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})
        obj.params = dict(obj.params)
        return obj


@dataclass
class StyleEntry:
    entry_id: str
    display_name: str
    source_asset_id: str
    source_sha256: str
    profile_id: str
    profile_version: str = "unlearned-v0"
    tags: List[str] = field(default_factory=list)
    status: str = "available"
    origin: str = "builtin-abcde"
    profile_summary: Dict[str, Any] = field(
        default_factory=lambda: {
            "confidence": "NOT VERIFIED",
            "note": "风格学习属于 Codex G2/G3；本原型只保存精确原图字节与身份，不伪造特征档案。",
        }
    )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StyleEntry":
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


@dataclass
class StockSpec:
    spec_id: str
    vendor: str = ""
    code: str = ""
    raw_l_mm: Optional[float] = None
    raw_w_mm: Optional[float] = None
    raw_h_mm: Optional[float] = None
    usable_l_mm: Optional[float] = None
    usable_w_mm: Optional[float] = None
    usable_h_mm: Optional[float] = None
    finished_thickness_mm: Optional[float] = None
    kerf_mm: Optional[float] = None
    allowance_mm: Optional[float] = None
    quantity: Optional[int] = None
    cutting_direction: str = "unspecified"
    allow_rotation: bool = True
    allow_mirror: bool = False
    notes: str = ""

    def missing(self) -> List[str]:
        required = {
            "vendor": self.vendor,
            "code": self.code,
            "raw_l_mm": self.raw_l_mm,
            "raw_w_mm": self.raw_w_mm,
            "raw_h_mm": self.raw_h_mm,
            "usable_l_mm": self.usable_l_mm,
            "usable_w_mm": self.usable_w_mm,
            "usable_h_mm": self.usable_h_mm,
            "finished_thickness_mm": self.finished_thickness_mm,
            "kerf_mm": self.kerf_mm,
            "allowance_mm": self.allowance_mm,
            "quantity": self.quantity,
        }
        return [k for k, v in required.items() if v is None or (isinstance(v, str) and not v.strip())]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StockSpec":
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


@dataclass
class Project:
    project_id: str
    name: str
    schema_version: str = SCHEMA_VERSION
    revision: int = 0
    units: str = "mm"
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)
    app_version: str = APP_VERSION
    regions: List[Region] = field(default_factory=list)
    boundaries: Dict[str, Boundary] = field(default_factory=dict)
    style_entries: List[StyleEntry] = field(default_factory=list)
    stock_specs: List[StockSpec] = field(default_factory=list)
    source_assets: Dict[str, SourceAsset] = field(default_factory=dict)
    workspace: Dict[str, Any] = field(default_factory=dict)
    journal: List[Dict[str, Any]] = field(default_factory=list)

    @classmethod
    def create(cls, name: str, units: str = "mm") -> "Project":
        return cls(project_id=new_id("PRJ"), name=name.strip() or "未命名项目", units=units)

    def state_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data.pop("journal", None)
        return data

    def state_hash(self) -> str:
        return sha256_json(self.state_dict())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Project":
        obj = cls(
            project_id=data["project_id"],
            name=data["name"],
            schema_version=data.get("schema_version", SCHEMA_VERSION),
            revision=int(data.get("revision", 0)),
            units=data.get("units", "mm"),
            created_at=data.get("created_at", utc_now()),
            updated_at=data.get("updated_at", utc_now()),
            app_version=data.get("app_version", APP_VERSION),
        )
        obj.regions = [Region.from_dict(r) for r in data.get("regions", [])]
        obj.boundaries = {k: Boundary.from_dict(v) for k, v in data.get("boundaries", {}).items()}
        obj.style_entries = [StyleEntry.from_dict(s) for s in data.get("style_entries", [])]
        obj.stock_specs = [StockSpec.from_dict(s) for s in data.get("stock_specs", [])]
        obj.source_assets = {k: SourceAsset.from_dict(v) for k, v in data.get("source_assets", {}).items()}
        obj.workspace = dict(data.get("workspace", {}))
        obj.journal = list(data.get("journal", []))
        return obj

    def region_status(self, region: Region) -> tuple[str, List[str]]:
        problems: List[str] = []
        boundary = self.boundaries.get(region.boundary_id or "")
        if boundary is None:
            problems.append("未导入边界")
        elif not boundary.rings or boundary.validation == "FAIL":
            problems.append("边界校验未通过")
        if not region.style_entry_id or not any(s.entry_id == region.style_entry_id for s in self.style_entries):
            problems.append("未选择意向图")
        if not region.stock_ids:
            problems.append("未选择荒料规格")
        else:
            for sid in region.stock_ids:
                spec = next((s for s in self.stock_specs if s.spec_id == sid), None)
                if spec is None:
                    problems.append("荒料规格已失效")
                elif spec.missing():
                    problems.append("荒料参数缺失：" + "、".join(spec.missing()))
        if not problems:
            return "READY", []
        return "BLOCKED", problems
