"""G3-28 boundary-class matrix: real frozen-G0 execution per class and seed.

roadmap Phase 3 requires the formal 120 m2 geometry sample to cover the
boundary classes rectangle / curve / L / U / narrow / multi-concave / tree
hole / multi-region with multiple deterministic seeds.

Every case is one real execution of the frozen G0 domain-aware engine.
No seed scan, no retry, no threshold relaxation and no best-run selection:
a class that fails keeps its bounded failure evidence.

Usage:
    python run_boundary_class_matrix.py <output_dir> [seed ...]
"""
from __future__ import annotations

from pathlib import Path
import json
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "research" / "g2_chatgpt"))
from boundary_class_matrix import (  # noqa: E402
    CLASS_ORDER,
    DEFAULT_SEEDS,
    class_stone_count,
    run_boundary_class_case,
    summarise_matrix,
    write_matrix_csv,
)

BUDGET_SECONDS = 900.0


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    output = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "matrix")
    seeds = [int(value) for value in sys.argv[2:]] or list(DEFAULT_SEEDS)
    output.mkdir(parents=True, exist_ok=True)
    cases = output / "cases"
    cases.mkdir(parents=True, exist_ok=True)

    records = []
    started = time.monotonic()
    for class_name in CLASS_ORDER:
        for seed in seeds:
            folder = cases / class_name / f"seed-{seed}"
            print(f"[{time.monotonic()-started:8.1f}s] running {class_name} seed={seed}", flush=True)
            try:
                record = run_boundary_class_case(
                    class_name,
                    seed,
                    output_directory=folder,
                    budget_seconds=BUDGET_SECONDS,
                    stone_count=class_stone_count(),
                )
            except Exception as exc:
                record = {
                    "class": class_name,
                    "seed": seed,
                    "stone_count": class_stone_count(),
                    "returncode": -1,
                    "stdout": "",
                    "stderr": traceback.format_exc(),
                    "failure": {
                        "error_code": getattr(exc, "code", type(exc).__name__),
                        "error": str(exc),
                    },
                }
                _write_json(folder / "case-record.json", record)
            records.append(record)
            report = record.get("report") or {}
            failure = record.get("failure") or {}
            print(
                f"    -> rc={record['returncode']} "
                f"local_pass={report.get('local_pass')} "
                f"faces={report.get('cad_faces')} "
                f"fail={failure.get('error_code')}",
                flush=True,
            )
            _write_json(output / "records.json", records)

    summary = summarise_matrix(records)
    summary["stone_count"] = class_stone_count()
    summary["target_area_mm2"] = 120_000_000.0
    summary["seeds"] = seeds
    summary["budget_seconds"] = BUDGET_SECONDS
    summary["elapsed_seconds"] = time.monotonic() - started
    _write_json(output / "matrix-summary.json", summary)
    write_matrix_csv(summary, output / "matrix-summary.csv")
    print(json.dumps({
        "case_total": summary["case_total"],
        "case_local_pass": summary["case_local_pass"],
        "case_failed": summary["case_failed"],
        "elapsed_seconds": summary["elapsed_seconds"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
