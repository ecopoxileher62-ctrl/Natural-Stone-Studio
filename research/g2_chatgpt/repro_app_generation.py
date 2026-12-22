"""Reproduce the trial package's paving generation through the app path.

The application does not call the test bench: it builds its own request
and runs planar_worker.py in a child process. This drives the same entry
point with the same request shape, so the failure of the package shows up
here the way the user sees it.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / "runs" / "repro_app"

CHILD = '''\
import json, shutil, sys, time
from pathlib import Path

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
sys.path.insert(0, str(REPO / "application"))

from nss_app.services import planar

raw = (REPO / "application/fixtures/single_region_with_hole.dxf").read_bytes()
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
settings = {"all": {"style": "A", "size": [1500, 1000], "layout": "reference"}}
started = time.time()
try:
    planar.generate(raw, settings, OUT, 43, progress=lambda m: print("  ", m, flush=True))
except Exception as exc:
    print("FAILED:", type(exc).__name__, exc)
    for region in sorted(OUT.glob("*")):
        log = region / "worker.log"
        if log.exists():
            print("--- worker.log ---")
            print(log.read_text(encoding="utf8", errors="replace")[-4000:])
        attempts = region / "seed-attempts.json"
        if attempts.exists():
            print("--- seed-attempts.json ---")
            print(attempts.read_text(encoding="utf8")[:3000])
    raise SystemExit(1)
print("OK in %.1f s" % (time.time() - started))
'''


def main() -> int:
    script = HERE / "_repro_child.py"
    script.write_text(CHILD, encoding="utf-8")
    try:
        result = subprocess.run([sys.executable, str(script), str(REPO), str(OUT)],
                                cwd=str(REPO / "application"))
    finally:
        script.unlink(missing_ok=True)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
