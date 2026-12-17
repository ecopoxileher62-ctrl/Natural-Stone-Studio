"""G2 independent 120 m2 basemark using the frozen G0 five-style engine.

Single seed, single generate() invocation. No seed scan, no retry, no
parameter sweep, no G0 source/style/original mutation. This is a NEW,
independently registered basemark; it is NOT the historical A-120m2-seed23
sample and must never be represented as such.

Usage: python run_basemark_120m2.py <seed> <output_dir> [budget_seconds]

budget_seconds is only the frozen engine's execution timeout guard; it does
not alter geometry, thresholds, style, seed or any algorithm parameter.
"""
from __future__ import annotations

import hashlib
import json
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCKED = HERE.parent / "G0-FIVE-JUNCTIONS"
sys.path.insert(0, str(LOCKED))
sys.path.insert(0, str(LOCKED.parent / "AB-VISUAL-RESTORE"))
sys.path.insert(0, str(LOCKED.parent / "G0-LIVE-REGION"))

import large_sample  # noqa: E402
from audit_construction_dxf import audit as audit_dxf  # noqa: E402

STYLE = "A"
SIDE_MM = 16766  # A aspect ratio -> 16766 x 7153 mm = 119.93 m2, matches seed23 geometry scale
SEED_NOTE = "Independent G2 basemark seed; frozen engine single-shot, no scan."


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    if len(sys.argv) not in (3, 4):
        print("usage: run_basemark_120m2.py <seed> <output_dir> [budget_seconds]", file=sys.stderr)
        return 64
    seed = int(sys.argv[1])
    out = Path(sys.argv[2]).resolve()
    budget = float(sys.argv[3]) if len(sys.argv) == 4 else 420.0
    if out.exists():
        print("output_dir already exists; refusing to overwrite", file=sys.stderr)
        return 64
    out.mkdir(parents=True)

    w, h, n = large_sample.large_case(STYLE, SIDE_MM)
    params = {
        "style": STYLE,
        "seed": seed,
        "side_mm": SIDE_MM,
        "width_mm": w,
        "height_mm": h,
        "stone_count_target": n,
        "area_m2": round(w * h / 1e6, 4),
        "invocation": "single large_sample.generate(), no recover(), no seed scan",
        "engine": "frozen G0 five-style d15 engine (G0-FIVE-JUNCTIONS/large_sample.py)",
        "budget_seconds": budget,
        "note": SEED_NOTE,
    }
    (out / "run-params.json").write_text(
        json.dumps(params, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ONE generate call. No recover(), no fallback seed.
    try:
        report = large_sample.generate(STYLE, seed, out, w, h, n, budget=budget)
    except Exception as exc:  # preserve the real failure sample, no retry/scan
        failure = {
            "basemark_id": f"G2-BASEMARK-A-{SIDE_MM}x{round(h)}-SEED{seed}",
            "status": "FAILED",
            "exception": repr(exc),
            "traceback": traceback.format_exc(),
            "params": params,
            "note": "Single-shot failure preserved; no seed scan, no retry, no threshold change.",
        }
        (out / "basemark-failure.json").write_text(
            json.dumps(failure, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": "FAILED", "exception": repr(exc)}, ensure_ascii=False))
        return 2

    # Independent DXF structural audit on the produced construction DXF.
    dxf = out / "construction.dxf"
    dxf_audit = None
    if dxf.exists():
        dxf_audit = audit_dxf(dxf, report["width_mm"], report["height_mm"])
        (out / "dxf-audit.json").write_text(
            json.dumps(dxf_audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "basemark_id": f"G2-BASEMARK-A-{SIDE_MM}x{round(h)}-SEED{seed}",
        "not_seed23": True,
        "seed23_relationship": "Independent new basemark at the same field scale; distinct seed; NOT the historical A-120m2-seed23 sample.",
        "params": params,
        "generator_local_pass": bool(report.get("local_pass")),
        "generator_seconds": report.get("seconds"),
        "stones": report.get("stones"),
        "faces": report.get("faces"),
        "unclosed": report.get("unclosed"),
        "duplicate_mm": report.get("duplicate_mm"),
        "delta_mm2": report.get("delta_mm2"),
        "failures": report.get("failures"),
        "net_blocked": report.get("net_blocked"),
        "dxf_audit_pass": bool(dxf_audit and dxf_audit.get("pass")),
        "dxf_audit": dxf_audit,
    }
    (out / "basemark-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sums = {
        p.relative_to(out).as_posix(): sha256(p)
        for p in sorted(out.rglob("*")) if p.is_file() and p.name != "SHA256SUMS.json"
    }
    (out / "SHA256SUMS.json").write_text(
        json.dumps(sums, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "local_pass": summary["generator_local_pass"],
        "dxf_audit_pass": summary["dxf_audit_pass"],
        "stones": summary["stones"],
        "seams": (dxf_audit or {}).get("seam_entities"),
        "area_m2": params["area_m2"],
        "failures": summary["failures"],
    }, ensure_ascii=False))
    return 0 if (summary["generator_local_pass"] and summary["dxf_audit_pass"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
