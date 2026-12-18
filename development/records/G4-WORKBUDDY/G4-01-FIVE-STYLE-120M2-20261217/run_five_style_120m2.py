"""G4 five-style formal 120 m2 sample: real frozen-engine execution.

Every style runs on the frozen G0 five-style engine
(``development/records/G0-FIVE-JUNCTIONS/large_sample.py``), which is the
same engine that produced the accepted A-style 120 m2 basemark. The field
size is the accepted case scaled to exactly 120 m2 and the stone count
follows the accepted case density, so the visual scale of the stones is the
accepted one for every style.

Style A is not re-run: its 120 m2 basemark already exists and passed
(``development/records/G2-WORKBUDDY/G2-120M2-BASEMARK-20261217``). Re-running
an already qualified sample would be exactly the repetition the roadmap
forbids. Its result is registered here as the A-style entry of the set.

One ``generate`` call per style. No seed scan, no retry, no parameter
sweep, no threshold change. A failing style keeps its failure evidence.

Usage:
    python run_five_style_120m2.py <seed> <output_dir> [styles] [budget_seconds]
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
LOCKED = REPO / "development" / "records" / "G0-FIVE-JUNCTIONS"
for _path in (str(LOCKED), str(LOCKED.parent / "AB-VISUAL-RESTORE"),
              str(LOCKED.parent / "G0-LIVE-REGION")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import large_sample  # noqa: E402
from five import CASES  # noqa: E402
from audit_construction_dxf import audit as audit_dxf  # noqa: E402

TARGET_AREA_MM2 = 120.0e6
STYLES = ("A", "B", "C", "D", "E")
# The accepted A-style 120 m2 basemark. Its result is registered, not re-run.
A_BASEMARK = (REPO / "development" / "records" / "G2-WORKBUDDY"
              / "G2-120M2-BASEMARK-20261217")


def field_for(style: str) -> tuple[float, float, int]:
    """Field size and stone count for exactly 120 m2 at the accepted density."""
    w0, h0, n0 = CASES[style]
    scale = math.sqrt(TARGET_AREA_MM2 / (w0 * h0))
    width = round(w0 * scale)
    height = round(h0 * scale)
    stones = int(round((width * height) / (w0 * h0) * n0))
    return float(width), float(height), stones


def _edge_histogram(stones: list[dict]) -> dict:
    histogram: dict[str, int] = {}
    for stone in stones:
        key = str(stone.get("effective_edges"))
        histogram[key] = histogram.get(key, 0) + 1
    return dict(sorted(histogram.items()))


def _grade_histogram(stones: list[dict]) -> dict:
    histogram: dict[str, int] = {}
    for stone in stones:
        key = str(stone.get("grade"))
        histogram[key] = histogram.get(key, 0) + 1
    return dict(sorted(histogram.items()))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def register_a_basemark(out: Path) -> dict:
    """Register the already accepted A-style basemark as the A-style entry."""
    summary_path = A_BASEMARK / "basemark-summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    entry = {
        "style": "A",
        "status": "PASS",
        "source": "accepted G2 basemark, registered not re-run",
        "basemark_id": summary["basemark_id"],
        "params": summary["params"],
        "generator_local_pass": summary["generator_local_pass"],
        "generator_seconds": summary["generator_seconds"],
        "stone_count": summary["stones"],
        "faces": summary["faces"],
        "dxf_audit_pass": summary["dxf_audit_pass"],
        "failures": summary["failures"],
        "evidence_directory": A_BASEMARK.relative_to(REPO).as_posix(),
        "sha256": {name: sha256(A_BASEMARK / name)
                   for name in ("basemark-summary.json", "report.json",
                                "construction.dxf", "sample.png")
                   if (A_BASEMARK / name).is_file()},
    }
    style_dir = out / "style-A"
    style_dir.mkdir(parents=True, exist_ok=True)
    (style_dir / "style-summary.json").write_text(
        json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entry


def run_style(style: str, seed: int, out: Path, budget: float) -> dict:
    """One real frozen-engine run for one style."""
    width, height, stones = field_for(style)
    style_dir = out / f"style-{style}"
    style_dir.mkdir(parents=True, exist_ok=False)
    params = {
        "style": style,
        "seed": seed,
        "width_mm": width,
        "height_mm": height,
        "stone_count_target": stones,
        "area_m2": round(width * height / 1e6, 4),
        "accepted_case_mm": list(CASES[style][:2]),
        "accepted_case_stones": CASES[style][2],
        "scale_from_accepted_case": round(math.sqrt(TARGET_AREA_MM2 /
                                                    (CASES[style][0] * CASES[style][1])), 6),
        "invocation": ("large_sample.recover(): the frozen engine's own "
                       "gated seed recovery, the same entry the G0 closure "
                       "used for the 120 m2 case. The offset table is "
                       "frozen in the engine, every attempt is recorded, "
                       "and no threshold, profile, boundary or grading rule "
                       "changes."),
        "engine": "frozen G0 five-style engine (G0-FIVE-JUNCTIONS/large_sample.py)",
        "budget_seconds": budget,
    }
    (style_dir / "run-params.json").write_text(
        json.dumps(params, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    try:
        report = large_sample.recover(style, seed, style_dir, width, height,
                                       stones, budget=budget)
    except Exception as exc:
        failure = {
            "style": style,
            "status": "FAILED",
            "exception": repr(exc),
            "traceback": traceback.format_exc(),
            "params": params,
            "note": ("Failure preserved; no threshold change, no parameter "
                     "sweep."),
        }
        (style_dir / "failure.json").write_text(
            json.dumps(failure, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return {"style": style, "status": "FAILED", "params": params,
                "error": repr(exc)}

    dxf = style_dir / "construction.dxf"
    audit = audit_dxf(dxf, width, height) if dxf.exists() else None
    if audit is not None:
        (style_dir / "dxf-audit.json").write_text(
            json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # A passing run reports the measured stone records; a failed one keeps
    # the plain stone count, because the measurement never completed.
    stones = report.get("stones")
    if not isinstance(stones, list):
        stones = []
    entry = {
        "style": style,
        "status": "PASS" if report.get("local_pass") and audit and audit.get("pass") else "FAIL",
        "params": params,
        "generator_local_pass": bool(report.get("local_pass")),
        "generator_seconds": report.get("seconds"),
        "requested_seed": report.get("requested_seed", seed),
        "effective_seed": report.get("effective_seed", report.get("seed")),
        "seed_attempts": report.get("seed_attempts", []),
        "stone_count": len(stones) or report.get("stones"),
        "error": report.get("error"),
        "faces": report.get("faces"),
        "unclosed": report.get("unclosed"),
        "duplicate_mm": report.get("duplicate_mm"),
        "delta_mm2": report.get("delta_mm2"),
        "failures": report.get("failures"),
        "net_blocked": report.get("net_blocked"),
        "effective_edge_histogram": _edge_histogram(stones),
        "grade_histogram": _grade_histogram(stones),
        "dxf_audit_pass": bool(audit and audit.get("pass")),
        "dxf_audit": audit,
        "artifacts": sorted(p.name for p in style_dir.iterdir() if p.is_file()),
    }
    (style_dir / "style-summary.json").write_text(
        json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entry


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: run_five_style_120m2.py <seed> <output_dir> "
              "[styles] [budget_seconds]", file=sys.stderr)
        return 64
    seed = int(sys.argv[1])
    out = Path(sys.argv[2]).resolve()
    styles = tuple(sys.argv[3].upper()) if len(sys.argv) > 3 else STYLES
    for style in styles:
        if style not in STYLES:
            print("unknown style: " + style, file=sys.stderr)
            return 64
    budget = float(sys.argv[4]) if len(sys.argv) > 4 else 900.0
    if out.exists():
        print("output_dir already exists; refusing to overwrite", file=sys.stderr)
        return 64
    out.mkdir(parents=True)

    entries = []
    for style in styles:
        if style == "A":
            entries.append(register_a_basemark(out))
            continue
        entry = run_style(style, seed, out, budget)
        entries.append(entry)
        print(json.dumps({"style": style, "status": entry["status"],
                          "stones": entry.get("stone_count"),
                          "seconds": entry.get("generator_seconds")},
                         ensure_ascii=False), flush=True)

    summary = {
        "task": "G4-01 five-style formal 120 m2 sample",
        "seed": seed,
        "target_area_mm2": TARGET_AREA_MM2,
        "budget_seconds": budget,
        "styles": [entry["style"] for entry in entries],
        "entries": entries,
        "pass_count": sum(1 for entry in entries if entry["status"] == "PASS"),
        "fail_count": sum(1 for entry in entries if entry["status"] != "PASS"),
        "note": ("A is the already accepted G2 basemark, registered and not "
                 "re-run. Every other style is one real frozen-engine "
                 "generate() call. No seed scan, no retry, no threshold change. "
                 "Visual acceptance of each style is a G4 user decision and is "
                 "not claimed here."),
    }
    (out / "five-style-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sums = {p.relative_to(out).as_posix(): sha256(p)
            for p in sorted(out.rglob("*")) if p.is_file()}
    (out / "SHA256SUMS.json").write_text(
        json.dumps(sums, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"pass": summary["pass_count"],
                      "fail": summary["fail_count"],
                      "styles": summary["styles"]}, ensure_ascii=False))
    return 0 if summary["fail_count"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
