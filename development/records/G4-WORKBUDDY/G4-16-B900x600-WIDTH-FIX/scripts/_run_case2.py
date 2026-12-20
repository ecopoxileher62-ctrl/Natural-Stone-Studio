"""Generic single-seed replay via planar_worker.generate (the app entry point).

Env: NSS_STYLE, NSS_STOCK=length,width, NSS_SEED, NSS_RUN_LABEL.
Uses the app's own directory/seed handling; seed recovery disabled so only the
requested seed is tried. Source is the recorded 120 m2 B region.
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
    style = os.environ.get("NSS_STYLE", "B")
    length, width = (float(x) for x in os.environ.get("NSS_STOCK", "900,600").split(","))
    seed = int(os.environ.get("NSS_SEED", "43"))
    label = os.environ.get("NSS_RUN_LABEL", "case")
    RUN = WT / "development/records/G4-CODEX/G4-15/matrix-extra/B-900x600/runs/1484a878f9e74989b004fa6cc6091ba8/1"
    out = WT / "_replay" / f"{style}-{int(length)}x{int(width)}-seed{seed}-{label}"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copy2(RUN / "source.dxf", out / "source.dxf")
    req = json.loads((RUN / "request.json").read_text())
    req.update(style=style, size=[length, width], seed=seed)
    (out / "request.json").write_text(json.dumps(req, indent=2), encoding="utf8")

    import planar_worker as PW
    if os.environ.get("NSS_NO_RECOVERY", "0") != "1":
        PW.SEED_RECOVERY = (1, -1, 2, -2)  # default app behavior
    else:
        PW.SEED_RECOVERY = ()
    t0 = time.perf_counter()
    try:
        PW.generate(out)
        ok, err = True, ""
    except Exception as exc:
        ok, err = False, f"{type(exc).__name__}: {exc}"
    elapsed = time.perf_counter() - t0

    summary = dict(label=label, style=style, stock=[max(length, width), min(length, width)],
                   seed=seed, ok=ok, error=err, seconds=round(elapsed, 1))
    rep = out / "failed-seeds" / f"{seed}-report.json"
    if not rep.exists():
        rep = out / "actual/report.json"
    if rep.exists():
        d = json.loads(rep.read_text(encoding="utf8"))
        summary["local_pass"] = d.get("local_pass")
        summary["violations"] = d.get("violations")
        summary["grade_area"] = d.get("grade_area")
        summary["grade_distribution"] = d.get("grade_distribution")
        summary["native_unchanged"] = d.get("native_unchanged")
        summary["cad_delta_mm2"] = d.get("cad_delta_mm2")
    scale = out / "scale-plan.json"
    if scale.exists():
        summary["piece_count"] = json.loads(scale.read_text())["piece_count"]
    (out / "harness.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps({k: summary[k] for k in ("ok", "style", "stock", "seed", "seconds",
          "local_pass", "piece_count", "grade_area") if k in summary}, ensure_ascii=False))
    if summary.get("violations"):
        print("VIOLATIONS:", len(summary["violations"]))


if __name__ == "__main__":
    main()
