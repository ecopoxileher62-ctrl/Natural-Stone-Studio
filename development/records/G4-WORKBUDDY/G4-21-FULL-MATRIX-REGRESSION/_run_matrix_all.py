"""Run the whole style x stock matrix with the corner-budget repair and collect results."""
import json, os, subprocess, sys, time
from pathlib import Path

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
PY = r"D:/02Working software/CHATGPT/碎拼开发工作/_verify_v034/Natural-Stone-Studio/python/python.exe"
RUNNER = WT / "development/records/G4-WORKBUDDY/G4-19-A-SEAM-CORNER-REPAIR/scripts/_run_style.py"
MATRIX = WT / "development/records/G4-CODEX/G4-15/matrix-extra"
SOURCES = {}
for case in MATRIX.glob("*/runs/*/1"):
    style = case.parents[2].name.split("-")[0]
    if style not in SOURCES:
        SOURCES[style] = case
SOURCES.setdefault("A", WT / "development/records/G4-CODEX/G4-15/A-square-repaired/runs/2488e63568fb4fb39bf198d7e8c1b975/1")

CASES = []
for style in "ABCDE":
    for stock in ("1500x1000", "1200x1200", "900x600"):
        CASES.append((style, stock))
only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
if only:
    CASES = [c for c in CASES if c[0] in only or f"{c[0]}-{c[1]}" in only]

results = []
out_file = WT / "_matrix_results.json"
if out_file.exists():
    results = json.loads(out_file.read_text(encoding="utf8"))
done = {(r["style"], r.get("stock_label") or f"{r['stock'][0]:g}x{r['stock'][1]:g}")
        for r in results}

for style, stock in CASES:
    if (style, stock) in done:
        print("skip", style, stock, flush=True)
        continue
    src = SOURCES.get(style)
    if src is None:
        print("no source for", style, flush=True)
        continue
    label = f"matrix-{style}-{stock}"
    env = dict(os.environ)
    env.update(NSS_STYLE=style, NSS_STOCK=stock.replace("x", ","), NSS_SEED="43",
               NSS_RUN_LABEL=label, NSS_SRC_DIR=str(src))
    t0 = time.perf_counter()
    try:
        proc = subprocess.run([PY, str(RUNNER)], env=env, capture_output=True,
                              text=True, timeout=2400)
        out = proc.stdout.strip().splitlines()
        summary = {}
        for line in out:
            if line.startswith("{"):
                summary = json.loads(line)
    except subprocess.TimeoutExpired:
        summary = {"ok": False, "error": "timeout"}
    row = dict(summary)
    row.update(style=style, stock=stock, stock_label=stock,
               seconds=round(time.perf_counter() - t0, 1))
    results.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)
    out_file.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8")
print("DONE")
