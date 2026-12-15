"""M8-10 global coordination and transactional quality gate.

This is an integration layer over supplied candidate stone geometries. It does
not claim to generate the final natural-flagstone topology yet.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Iterable

from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

from .grading import GradeDistributionOptimizer, GradingConfig


class Severity(str, Enum):
    HARD_ERROR = "HARD_ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


@dataclass(frozen=True)
class QualityIssue:
    code: str
    severity: Severity
    message: str


@dataclass(frozen=True)
class EngineInput:
    boundary: object
    stones: Mapping[str, object]
    seam_geometry: object | None = None
    adjacency: tuple[tuple[str, str], ...] = ()
    seam_width_mm: float = 0.0
    revision_label: str = "candidate"
    topology: object | None = None

    def __post_init__(self):
        if self.seam_width_mm < 0:
            raise ValueError("seam width cannot be negative")
        if not self.stones:
            raise ValueError("at least one candidate stone is required")


@dataclass(frozen=True)
class QualityReport:
    passed: bool
    issues: tuple[QualityIssue, ...]
    stone_count: int
    covered_area_mm2: float
    seam_area_mm2: float
    missing_area_mm2: float
    overlap_area_mm2: float
    grade_report: object

    @property
    def hard_errors(self) -> tuple[QualityIssue, ...]:
        return tuple(i for i in self.issues if i.severity == Severity.HARD_ERROR)


@dataclass(frozen=True)
class EngineResult:
    accepted: bool
    revision_id: str | None
    report: QualityReport
    stones: Mapping[str, object]


class GlobalQualityCoordinator:
    """One non-compensatory gate: any hard error rejects the whole revision."""
    def __init__(self, grading_config: GradingConfig | None = None,
                 area_tolerance_mm2: float = 1e-3):
        if area_tolerance_mm2 < 0:
            raise ValueError("area tolerance cannot be negative")
        self.grader = GradeDistributionOptimizer(grading_config)
        self.area_tolerance = area_tolerance_mm2

    def evaluate(self, request: EngineInput) -> QualityReport:
        issues: list[QualityIssue] = []
        boundary = request.boundary
        if boundary.is_empty or not boundary.is_valid or boundary.area <= 0 or boundary.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError("boundary must be a valid non-empty Polygon or MultiPolygon")
        valid_stones = {}
        for sid, geom in request.stones.items():
            if geom.is_empty or not geom.is_valid or geom.area <= 0:
                issues.append(QualityIssue(f"STONE_INVALID:{sid}", Severity.HARD_ERROR, "石材几何为空、无效或面积为零"))
                continue
            if geom.geom_type not in ("Polygon",):
                issues.append(QualityIssue(f"STONE_NOT_SINGLE_POLYGON:{sid}", Severity.HARD_ERROR, "单块石材必须是单一连通 Polygon"))
                continue
            if not boundary.covers(geom) and geom.difference(boundary).area > self.area_tolerance:
                issues.append(QualityIssue(f"STONE_OUTSIDE_BOUNDARY:{sid}", Severity.HARD_ERROR, "石材超出工程边界；不得静默裁切"))
                continue
            valid_stones[sid] = geom
        valid_geoms = list(valid_stones.values())
        union = unary_union(valid_geoms)
        sum_area = sum(float(g.area) for g in valid_geoms)
        overlap = max(0.0, sum_area - float(union.area))
        if overlap > self.area_tolerance:
            issues.append(QualityIssue("STONE_OVERLAP", Severity.HARD_ERROR, f"石材重叠面积 {overlap:.6f} mm²"))
        seam = request.seam_geometry
        if seam is None:
            seam_area = 0.0
            seam_union = union
        else:
            if seam.is_empty or not seam.is_valid:
                issues.append(QualityIssue("SEAM_GEOMETRY_INVALID", Severity.HARD_ERROR, "接缝几何无效"))
                seam_area = 0.0
                seam_union = union
            else:
                if not boundary.covers(seam):
                    issues.append(QualityIssue("SEAM_OUTSIDE_BOUNDARY", Severity.HARD_ERROR, "接缝区域超出工程边界"))
                seam_area = float(seam.intersection(boundary).area)
                seam_overlap = float(seam.intersection(union).area)
                if seam_overlap > self.area_tolerance:
                    issues.append(QualityIssue("STONE_SEAM_OVERLAP", Severity.HARD_ERROR, f"石材与接缝重叠 {seam_overlap:.6f} mm²"))
                seam_union = unary_union([union, seam.intersection(boundary)])
        missing = max(0.0, float(boundary.area) - float(seam_union.area))
        outside_union = float(seam_union.difference(boundary).area)
        if missing > self.area_tolerance:
            issues.append(QualityIssue("PARTITION_GAP", Severity.HARD_ERROR, f"石材与接缝未覆盖面积 {missing:.6f} mm²"))
        if outside_union > self.area_tolerance:
            issues.append(QualityIssue("PARTITION_OUTSIDE", Severity.HARD_ERROR, "铺装分区超出工程边界"))
        if request.topology is not None:
            from .topology import validate_closed_regions
            for error in request.topology.validate(set(valid_stones)):
                issues.append(QualityIssue(f"TOPOLOGY:{error}", Severity.HARD_ERROR, error))
            for error in validate_closed_regions(boundary, valid_stones, request.topology):
                issues.append(QualityIssue(f"CLOSED_REGION:{error}", Severity.HARD_ERROR, error))
            # Public natural curvature rule: no internal shared seam may read
            # as a straight line, for any style.
            from .seam_curvature_gate import audit_seams, seams_from_topology
            curvature = audit_seams(seams_from_topology(request.topology))
            for report in curvature["offenders"]:
                issues.append(QualityIssue(
                    f"SEAM_CURVATURE:{report.seam_id}", Severity.HARD_ERROR,
                    f"内部共享分缝 {report.seam_id} 不符合自然曲率规则："
                    f"{','.join(report.failures)}；连续直段 {report.straight_run_mm:.1f} mm，"
                    f"弯深比 {report.bow_ratio:.4f}"))
        grading_results, grade_report = self.grader.evaluate(
            valid_stones, request.adjacency, topology=request.topology,
        )
        for err in grade_report.hard_errors:
            issues.append(QualityIssue(f"GRADE:{err}", Severity.HARD_ERROR, err))
        for warning in grade_report.warnings:
            issues.append(QualityIssue(warning, Severity.WARNING, warning))
        if request.seam_width_mm == 0 and seam_area > self.area_tolerance:
            issues.append(QualityIssue("ZERO_WIDTH_HAS_SEAM_AREA", Severity.HARD_ERROR, "0 mm 接缝模式不应存在正面积接缝区"))
        passed = not any(i.severity == Severity.HARD_ERROR for i in issues)
        return QualityReport(passed, tuple(issues), len(request.stones), float(union.area), seam_area,
                             missing, overlap, grade_report)


class RevisionStore:
    """In-memory immutable revision ledger; failed candidates never replace accepted state."""
    def __init__(self):
        self._revisions: dict[str, EngineInput] = {}
        self._current: str | None = None

    @property
    def current_revision(self) -> str | None:
        return self._current

    def commit(self, request: EngineInput, report: QualityReport) -> str:
        if not report.passed:
            raise ValueError("cannot commit a revision with hard quality errors")
        canonical = {
            "label": request.revision_label,
            "boundary_wkb": request.boundary.wkb_hex,
            "stones": {k: v.wkb_hex for k, v in sorted(request.stones.items())},
            "seam_wkb": request.seam_geometry.wkb_hex if request.seam_geometry is not None else None,
            "seam_width_mm": request.seam_width_mm,
        }
        revision_id = sha256(json.dumps(canonical, sort_keys=True).encode()).hexdigest()[:16]
        self._revisions.setdefault(revision_id, request)
        self._current = revision_id
        return revision_id

    def get(self, revision_id: str) -> EngineInput:
        return self._revisions[revision_id]


class PavingEngine:
    def __init__(self, grading_config: GradingConfig | None = None):
        self.quality = GlobalQualityCoordinator(grading_config)
        self.revisions = RevisionStore()

    def validate_and_commit(self, request: EngineInput) -> EngineResult:
        report = self.quality.evaluate(request)
        if not report.passed:
            return EngineResult(False, None, report, request.stones)
        revision_id = self.revisions.commit(request, report)
        return EngineResult(True, revision_id, report, request.stones)

    def generate_seed_candidate(self, boundary, generator_config=None):
        """Generate and gate a first curved-chord candidate for convex sites.

        The method is experimental and intentionally refuses concave/multi-part
        sites rather than silently clipping or inventing topology.
        """
        from .seed_generator import CurvedChordSeedGenerator
        generated = CurvedChordSeedGenerator(generator_config).generate(boundary)
        items = list(generated.stones.items())
        adjacency = []
        for i, (sid_a, geom_a) in enumerate(items):
            for sid_b, geom_b in items[i+1:]:
                shared = geom_a.boundary.intersection(geom_b.boundary)
                if shared.length > 1e-5:
                    adjacency.append((sid_a, sid_b))
        from .topology import build_shared_seam_topology
        topology = build_shared_seam_topology(boundary, generated.stones)
        request = EngineInput(boundary=boundary, stones=generated.stones,
                              adjacency=tuple(adjacency), seam_width_mm=0.0,
                              revision_label="curved-chord-seed", topology=topology)
        return generated, self.validate_and_commit(request)
    def generate_global_graph_candidate(self, boundary, generator_config=None, *, shape_seams=True, seed=None):
        """Run the M9-05 grade-aware global graph generator through topology and quality gates.

        Returns the raw generator result, shaped result, preserved semantic topology,
        and EngineResult. Visual calibration remains a separate acceptance gate.
        """
        from .global_graph_generator import generate_global_graph
        from .topology_owner import build_owner_aware_topology
        from .seam_shaper import shape_shared_seams
        generated = generate_global_graph(boundary, generator_config)
        topology = build_owner_aware_topology(boundary, generated.stones)
        shaped = None
        stones = generated.stones
        if shape_seams:
            shaping_seed = seed if seed is not None else generated.seed
            reference_shape = getattr(generator_config, "reference_shape", None)
            if reference_shape is not None:
                from .reference_seams import fit_reference_shared_spans
                fitted = fit_reference_shared_spans(topology, reference_shape)
                if fitted is not topology:
                    # Fit the broad reference-like spans first, then shape the
                    # remaining shared seams with the same low-frequency
                    # profile. A zero-only pass silently left most seams in
                    # the raw scaffold state whenever even one fitted span
                    # succeeded.
                    candidate = shape_shared_seams(boundary, stones, fitted, seed=shaping_seed,
                                                    restrained=True)
                    if not candidate.warnings:
                        shaped = candidate
            if shaped is None:
                shaped = shape_shared_seams(boundary, stones, topology, seed=shaping_seed,
                                            restrained=reference_shape is not None)
            stones = shaped.stones
            topology = shaped.topology or build_owner_aware_topology(boundary, stones)
        adjacency = sorted({
            tuple(sorted(use.stone_id for use in seam.uses))
            for seam in topology.seams.values()
            if not seam.is_boundary and len(seam.uses) == 2
        })
        request = EngineInput(boundary=boundary, stones=stones,
                              adjacency=tuple(adjacency), seam_width_mm=0.0,
                              revision_label="m9-04-global-graph", topology=topology)
        result = self.validate_and_commit(request)
        return generated, shaped, topology, result

