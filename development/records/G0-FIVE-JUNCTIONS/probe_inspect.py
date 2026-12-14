"""Show where the layout inspection fails after a stone split.

The large sample inspects the written layout with the locked inspector.
This probe runs that inspector on a produced folder and prints the trace,
so a failure is a line of code rather than an assertion.

Usage:
    py -3.12 probe_inspect.py <folder>
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "AB-VISUAL-RESTORE"))

from five import inspect, read  # noqa: E402


def main() -> int:
    folder = Path(sys.argv[1])
    data = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
    paths = read(folder, data)
    try:
        report = inspect(data, paths)
    except Exception:
        traceback.print_exc()
        return 1
    print("failures:", json.dumps(report.get("failures"), ensure_ascii=False))
    print("net_blocked:", report.get("net_blocked"))
    print("faces:", report.get("faces"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
