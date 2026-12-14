"""Full G0 baseline snapshot before any core change.

Runs the real generation path on every fixed curve fixture over several
seeds and records the pass/fail verdict plus the width of every stone that
breaks the grading limit. The snapshot is the reference used to decide
whether a later change is a net improvement or only a trade-off shift.

Usage:
    py -3.12 baseline_snapshot.py <out.json> [--seeds 3,7,11,23,31,43,47,59]
"""
from __future__ import annotations

import json
import subprocess
import sys
import shutil
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
FIXTURES = SUPPORT / "work" / "curve-inputs"

DEFAULT_SEEDS = [3, 7, 11, 23, 31, 43, 47, 59]
FIXTURE_ORDER = ["arc.dxf", "bulge.dxf", "hole.dxf", "spline.dxf",
                 "ellipse.dxf", "concave_hole.dxf"]


def run_case(fixture: Path, seed: int, net: list[float], n: int = 38,
             style: str = "A", keep: Path | None = None) -> dict:
    out = keep or (Path(tempfile.mkdtemp(prefix="g0base_")) / "case")
    if out.exists():
        shutil.rmtree(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(HERE / "curve_trial.py"), str(fixture), style,
           str(seed), str(n), str(out), "--net", str(net[0]), str(net[1])]
    started = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    record = {
        "fixture": fixture.name,
        "seed": seed,
        "style": style,
        "returncode": proc.returncode,
        "seconds": round(time.monotonic() - started, 2),
    }
    report = out / "report.json"
    failure = out / "failure.txt"
    if failure.exists():
        record["error"] = failure.read_text(encoding="utf-8", errors="replace").strip()
    if report.exists():
        data = json.loads(report.read_text(encoding="utf-8"))
        record["local_pass"] = bool(data.get("local_pass"))
        record["junctions_ok"] = bool(data.get("junctions", {}).get("ok"))
        violations = data.get("violations") or []
        record["violation_count"] = len(violations)
        record["violations"] = [
            {
                "id": v.get("id"),
                "edges": v.get("edges"),
                "width": None if v.get("width") is None else round(float(v["width"]), 3),
                "aspect": None if v.get("aspect") is None else round(float(v["aspect"]), 3),
                "stock": v.get("stock"),
            }
            for v in violations
        ]
        record["grade_area"] = data.get("grade_area")
        record["route"] = data.get("route")
    if keep is None:
        shutil.rmtree(out.parent, ignore_errors=True)
    return record


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    seeds = DEFAULT_SEEDS
    for a in sys.argv[1:]:
        if a.startswith("--seeds"):
            seeds = [int(s) for s in a.split("=", 1)[1].split(",") if s]
    out_path = Path(args[0]) if args else HERE / "baseline_before.json"
    net = [1170.0, 570.0]
    records = []
    for name in FIXTURE_ORDER:
        fixture = FIXTURES / name
        if not fixture.exists():
            records.append({"fixture": name, "error": "fixture missing"})
            continue
        for seed in seeds:
            print(f"[baseline] {name} seed={seed}", flush=True)
            records.append(run_case(fixture, seed, net))
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "net_mm": net,
        "seeds": seeds,
        "records": records,
    }
    passed = sum(1 for r in records if r.get("local_pass"))
    crashed = sum(1 for r in records if "error" in r)
    summary["totals"] = {
        "cases": len(records),
        "pass": passed,
        "fail": sum(1 for r in records if r.get("local_pass") is False),
        "crash": crashed,
    }
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary["totals"], ensure_ascii=False))
    print(f"[baseline] written to {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
