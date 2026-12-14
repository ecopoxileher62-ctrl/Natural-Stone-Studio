#!/usr/bin/env python3
"""Validate Natural Stone Studio G1 JSON Schemas, fixtures and reference integrity.

Requires jsonschema==4.24.0 (pinned in the governance workflow).
This validates the interchange contract only; it does not run the geometry engine.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "architecture" / "G1" / "schemas"
EXAMPLES = ROOT / "architecture" / "G1" / "examples"


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def errors_for(schema: dict[str, Any], instance: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [
        f"{'/'.join(map(str, error.absolute_path)) or '$'}: {error.message}"
        for error in validator.iter_errors(instance)
    ]


def require_valid(schema: dict[str, Any], instance: dict[str, Any], label: str) -> None:
    errors = errors_for(schema, instance)
    if errors:
        raise AssertionError(f"{label} should be valid:\n" + "\n".join(errors))


def require_invalid(schema: dict[str, Any], instance: dict[str, Any], label: str) -> None:
    errors = errors_for(schema, instance)
    if not errors:
        raise AssertionError(f"{label} should be rejected, but validator accepted it")


def check_request_semantics(request: dict[str, Any]) -> None:
    targets = request["parameters"]["grade_area_targets"]["target"]
    total = sum(float(targets[key]) for key in ("P", "M", "S"))
    if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise AssertionError(f"P/M/S target ratios must sum to 1.0, got {total}")
    ranges = request["parameters"]["grade_area_targets"]["accepted_ranges"]
    for grade in ("P", "M", "S"):
        low, high = ranges[grade]
        if not low <= targets[grade] <= high:
            raise AssertionError(f"{grade} target is outside its accepted range")


def check_result_references(
    result: dict[str, Any], request: dict[str, Any]
) -> None:
    geometry = result["geometry"]
    nodes = {item["id"]: item for item in geometry["nodes"]}
    seams = {item["id"]: item for item in geometry["seams"]}
    boundary_segments = {
        item["id"]: item for item in geometry["boundary_segments"]
    }
    faces = {item["id"]: item for item in geometry["faces"]}

    for label, items in (
        ("node", geometry["nodes"]),
        ("seam", geometry["seams"]),
        ("boundary segment", geometry["boundary_segments"]),
        ("face", geometry["faces"]),
    ):
        ids = [item["id"] for item in items]
        if len(ids) != len(set(ids)):
            raise AssertionError(f"duplicate {label} IDs")

    request_region_ids = {
        region["id"] for region in request["boundary"]["regions"]
    }
    for face in faces.values():
        if face["region_id"] not in request_region_ids:
            raise AssertionError(f"face {face['id']} references an unknown region")
        uses = face["boundary_uses"]
        if len(uses) < 3:
            raise AssertionError(f"face {face['id']} has fewer than three boundary uses")

        oriented_edges: list[tuple[str, str]] = []
        for use in uses:
            ref_id = use["reference_id"]
            direction = use["direction"]
            if use["reference_kind"] == "seam":
                edge = seams.get(ref_id)
                if edge is None:
                    raise AssertionError(f"face {face['id']} references missing seam {ref_id}")
                if face["id"] not in edge["adjacent_face_ids"]:
                    raise AssertionError(f"seam {ref_id} does not list incident face {face['id']}")
            else:
                edge = boundary_segments.get(ref_id)
                if edge is None:
                    raise AssertionError(
                        f"face {face['id']} references missing boundary segment {ref_id}"
                    )
                if edge["incident_face_id"] != face["id"]:
                    raise AssertionError(
                        f"boundary segment {ref_id} has wrong incident face"
                    )
            start = edge["start_node_id"]
            end = edge["end_node_id"]
            oriented_edges.append((start, end) if direction == 1 else (end, start))

        for index, (_, end) in enumerate(oriented_edges):
            next_start, _ = oriented_edges[(index + 1) % len(oriented_edges)]
            if end != next_start:
                raise AssertionError(
                    f"face {face['id']} boundary cycle is open between "
                    f"node {end} and node {next_start}"
                )

    seam_use_map: dict[str, list[str]] = {key: [] for key in seams}
    boundary_use_map: dict[str, list[str]] = {key: [] for key in boundary_segments}
    for face in faces.values():
        for use in face["boundary_uses"]:
            target = (
                seam_use_map
                if use["reference_kind"] == "seam"
                else boundary_use_map
            )
            target[use["reference_id"]].append(face["id"])

    for seam_id, seam in seams.items():
        expected = set(seam["adjacent_face_ids"])
        actual = set(seam_use_map[seam_id])
        if len(seam_use_map[seam_id]) != 2 or actual != expected:
            raise AssertionError(
                f"seam {seam_id} must be referenced once by each of its two adjacent faces"
            )

    for segment_id, segment in boundary_segments.items():
        uses = boundary_use_map[segment_id]
        if uses != [segment["incident_face_id"]]:
            raise AssertionError(
                f"boundary segment {segment_id} must be referenced exactly once by its incident face"
            )

    for adjacency in geometry["adjacency"]:
        face_a = adjacency["face_a_id"]
        face_b = adjacency["face_b_id"]
        seam_id = adjacency["shared_seam_id"]
        if face_a not in faces or face_b not in faces or seam_id not in seams:
            raise AssertionError("adjacency references an unknown face or seam")
        if set(seams[seam_id]["adjacent_face_ids"]) != {face_a, face_b}:
            raise AssertionError("adjacency face pair does not match the shared seam")

    for node_id, node in nodes.items():
        expected = {
            seam_id
            for seam_id, seam in seams.items()
            if node_id in (seam["start_node_id"], seam["end_node_id"])
        }
        if set(node["incident_seam_ids"]) != expected:
            raise AssertionError(
                f"node {node_id} incident_seam_ids do not match the canonical seam graph"
            )


def main() -> int:
    request_schema = load_json(SCHEMAS / "generation-request.schema.json")
    result_schema = load_json(SCHEMAS / "generation-result.schema.json")

    Draft202012Validator.check_schema(request_schema)
    Draft202012Validator.check_schema(result_schema)

    valid_request = load_json(EXAMPLES / "generation-request.valid.json")
    invalid_request = load_json(EXAMPLES / "generation-request.invalid-min-edges.json")
    valid_result = load_json(EXAMPLES / "generation-result.valid.json")
    invalid_result = load_json(EXAMPLES / "generation-result.invalid-gate.json")

    require_valid(request_schema, valid_request, "valid generation request")
    require_invalid(request_schema, invalid_request, "invalid generation request")
    require_valid(result_schema, valid_result, "valid generation result")
    require_invalid(result_schema, invalid_result, "invalid generation result")

    check_request_semantics(valid_request)
    check_result_references(valid_result, valid_request)

    print("PASS: Draft 2020-12 meta-schema validation (request/result)")
    print("PASS: positive/negative request and result fixtures")
    print("PASS: P/M/S target sum and accepted-range semantics")
    print("PASS: face boundary cycles, seam uniqueness/references, adjacency and node incidence")
    print("NOTE: this is interchange-contract validation, not runtime geometry or visual acceptance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
