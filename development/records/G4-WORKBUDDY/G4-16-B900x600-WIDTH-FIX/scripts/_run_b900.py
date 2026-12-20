"""Single-seed B 900x600 replay against the real app engine + worktree source.

Drives planar_worker.generate (the exact app entry point) with seed recovery
disabled so only seed 43 is tried. Generation body is __main__-guarded for
Windows spawn workers.
"""
import sys, os, json, time, shutil
from pathlib import Path

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
_PATHS = [WT / "research/g2_chatgpt",
          WT / "development/records/G0-LIVE-REGION",
          WT / "development/records/G0-FIVE-JUNCTIONS",
          WT / "development/records/AB-VISUAL-RESTORE"]
for _p in _PATHS:
    sys.path.insert(0, str(_p))
os.environ["PYTHONPATH"] = ";".join(str(p) for p in _PATHS) + (
    ";" + os.environ["PYTHONPATH"] if os.environ.get("PYTHONPATH") else "")


def main():
    label = os.environ.get("NSS_RUN_LABEL", "baseline")
    RUN = WT / ("development/records/G4-CODEX/G4-15/matrix-extra/B-900x600/runs/"
                "1484a878f9e74989b004fa6cc6091ba8/1")
    out = WT / "_replay" / f"B-900x600-seed43-{label}"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copy2(RUN / "source.dxf", out / "source.dxf")
    req = json.loads((RUN / "request.json").read_text(encoding="utf8"))
    req["seed"] = 43
    (out / "request.json").write_text(json.dumps(req, indent=2), encoding="utf8")

    import planar_worker as PW
    PW.SEED_RECOVERY = ()  # only the requested seed; no fallback to 44
    t0 = time.perf_counter()
    try:
        PW.generate(out)
        ok = True
    except Exception as exc:
        ok = False
        err = f"{type(exc).__name__}: {exc}"
    elapsed = time.perf_counter() - t0

    summary = dict(label=label, seed=43, ok=ok, seconds=round(elapsed, 1))
    if not ok:
        summary["error"] = err
    attempt = out / "seed-attempts.json"
    if attempt.exists():
        summary["attempts"] = json.loads(attempt.read_text(encoding="utf8"))
    rep = out / "failed-seeds/43-report.json"
    if not rep.exists():
        rep = out / "actual/report.json"
    if rep.exists():
        d = json.loads(rep.read_text(encoding="utf8"))
        summary["local_pass"] = d.get("local_pass")
        summary["violations"] = d.get("violations")
        summary["grade_area"] = d.get("grade_area")
        summary["grade_distribution"] = d.get("grade_distribution")
        summary["production_released"] = d.get("production_released")
    (out / "harness.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(summary, ensure_ascii=False)[:3000])


if __name__ == "__main__":
    main()
