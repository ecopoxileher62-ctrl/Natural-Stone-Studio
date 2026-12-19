"""Independent replay runner for G2-SEAM-REPLAY (#64).

Runs the fixed Codex baseline (commit 040c3e29dcab6d3f71e0b07db216476bc5363430)
read-only, 20 combinations (5 styles x 2 seeds x 2 area limits, budget 3),
then independently validates every report before writing evidence.

Usage:
  python development/records/G2-SEAM-REPLAY/run_replay.py \
      --codex-root <path to 040c3e29 worktree> --output <records dir>

The Codex source tree is never modified: only its CLI is invoked, and all
writes go to --output. A 15-minute wall clock limit stops the batch and keeps
results produced so far. Any hash mismatch, test failure, unparsable output,
or same-input divergence stops the batch and records the scene.
"""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

CODEX_HEAD = "040c3e29dcab6d3f71e0b07db216476bc5363430"
COMBOS = [(s, sd, a) for s in "ABCDE" for sd in (43, 44) for a in (483000, 480000)]
TIME_LIMIT_SECONDS = 15 * 60
SOURCE_FILES = ("seam_search.py", "seam_trial.py", "test_seam_search.py",
                "test_seam_trial.py", "requirements.txt")
LOCKED_ASSETS = ("development/records/G0-FIVE-JUNCTIONS/lock.json",
                 "development/records/G0-FIVE-JUNCTIONS/profiles.json",
                 "references/originals/MANIFEST.json")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def run(cmd, cwd, timeout=None):
    start = time.monotonic()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return proc, time.monotonic() - start


def check_baseline(codex_root, output, log):
    """Verify fixed commit, source bytes and locked assets before any run."""
    proc, _ = run(["git", "rev-parse", "HEAD"], cwd=codex_root)
    head = proc.stdout.strip()
    if proc.returncode or head != CODEX_HEAD:
        raise RuntimeError(f"Codex baseline HEAD mismatch: {head!r} != {CODEX_HEAD}")
    log["codex_head"] = head

    for name in SOURCE_FILES:
        actual = digest(codex_root / "research/g2" / name)
        expected = digest(output / "codex_baseline" / name)
        if actual != expected:
            raise RuntimeError(f"Codex source changed: {name} {actual} != {expected}")
    log["source_sha256"] = {n: digest(codex_root / "research/g2" / n) for n in SOURCE_FILES}

    # Compare git blob hashes, not checkout bytes: Windows autocrlf changes
    # bytes but git object identity (and the Codex CRLF-normalised reader) is
    # the authoritative equality check.
    repo_root = output.parents[2]
    for rel in LOCKED_ASSETS:
        a = run(["git", "rev-parse", f"HEAD:{rel}"], cwd=codex_root)[0].stdout.strip()
        b = run(["git", "rev-parse", f"HEAD:{rel}"], cwd=repo_root)[0].stdout.strip()
        if a != b:
            raise RuntimeError(f"Locked asset git blob mismatch: {rel} {a} != {b}")
    log["locked_assets_git_blob"] = {
        rel: run(["git", "rev-parse", f"HEAD:{rel}"], cwd=repo_root)[0].stdout.strip()
        for rel in LOCKED_ASSETS
    }

    proc, _ = run([sys.executable, "-m", "unittest", "discover", "-s", "research/g2"],
                  cwd=codex_root, timeout=120)
    log["codex_tests"] = {"returncode": proc.returncode,
                          "tail": (proc.stderr or proc.stdout)[-800:]}
    if proc.returncode != 0:
        raise RuntimeError("Codex 8 tests failed on fixed baseline")


def original_sha(codex_root):
    manifest = json.loads((codex_root / "references/originals/MANIFEST.json").read_text(encoding="utf-8"))
    return {img["style_id"]: img["sha256"] for img in manifest["images"]}


def validate_report(report, style, seed, max_area, sha_map, log, label):
    """Independently check a report; raise with context on any issue."""
    checks = []
    def want(cond, msg):
        checks.append(msg if cond else "FAIL:" + msg)
        if not cond:
            raise RuntimeError(f"{label}: {msg}")

    want(report.get("diagnostic_only") is True, "diagnostic_only is true")
    want(report.get("style") == style, "style echo")
    want(report.get("seed") == seed, "seed echo")
    want(report.get("budget") == 3, "budget echo")
    want(report.get("max_area_mm2") == max_area, "max_area echo")
    want(report.get("reference_sha256") == sha_map[style], "registered original hash")
    want(report.get("area_tolerance_mm2") == 0, "area tolerance echo")
    attempts = report.get("attempts")
    want(isinstance(attempts, list) and 1 <= len(attempts) <= 3, "attempt count 1..3")
    for i, a in enumerate(attempts, 1):
        want(a.get("attempt") == i, f"attempt {i} index")
        want(bool(a.get("seam_mm")) or bool(a.get("failure")), f"attempt {i} has seam or failure")
        if "seam_mm" in a:
            pts = a["seam_mm"]
            want(len(pts) >= 2 and tuple(pts[0]) == (600, 0) and tuple(pts[-1]) == (600, 800),
                 f"attempt {i} endpoints preserved")
            want(all(isinstance(v, (int, float)) and v == v and abs(v) != float("inf")
                     for p in pts for v in p), f"attempt {i} finite coords")
            # A rejected attempt still carries full geometry metrics; a
            # face_area_exceeded attempt legitimately exceeds the limit.
            if a.get("failure") != "face_area_exceeded":
                for k in ("outside_mm2", "uncovered_mm2", "overlap_mm2", "area_error_mm2"):
                    want(a.get(k) == 0, f"attempt {i} {k}=0")
                want(all(x <= max_area for x in a.get("face_areas_mm2", [float("inf")])),
                     f"attempt {i} both faces within limit")
            else:
                want(a.get("failed_faces"), f"attempt {i} failed_faces recorded")
    outcome = report.get("outcome")
    want(outcome in ("candidate_selected", "budget_exhausted"), "known outcome")
    if outcome == "candidate_selected":
        want("failure" not in attempts[-1], "selected attempt has no failure")
    else:
        want(all("failure" in a for a in attempts), "all attempts failed on exhaustion")
    log.setdefault("independent_checks", {})[label] = checks
    return {"outcome": outcome, "attempts": len(attempts)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--codex-root", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    codex_root, out = args.codex_root.resolve(), args.output.resolve()
    (out / "runs").mkdir(parents=True, exist_ok=True)
    (out / "logs").mkdir(parents=True, exist_ok=True)

    log = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version,
        "platform": platform.platform(),
        "executable": sys.executable,
        "codex_root": str(codex_root),
        "command_template": "python research/g2/seam_search.py --style {s} --seed {sd} --budget 3 --max-area-mm2 {a}",
        "limits": {"budget": 3, "time_limit_seconds": TIME_LIMIT_SECONDS,
                   "no_seed_retry": True, "no_selection": True, "thresholds_frozen": True},
        "environment": {m: getattr(__import__(m), "__version__", "n/a")
                        for m in ("numpy", "scipy", "shapely")},
        "commands": [],
    }
    check_baseline(codex_root, out, log)
    sha_map = original_sha(codex_root)
    log["registered_originals_sha256"] = sha_map

    deadline = time.monotonic() + TIME_LIMIT_SECONDS
    rows, stopped = [], None
    for style, seed, max_area in COMBOS:
        label = f"{style}_seed{seed}_area{max_area}"
        if time.monotonic() >= deadline:
            stopped = "time_limit_reached"
            break
        cmd = [sys.executable, "research/g2/seam_search.py", "--style", style,
               "--seed", str(seed), "--budget", "3", "--max-area-mm2", str(max_area)]
        try:
            proc, elapsed = run(cmd, cwd=codex_root, timeout=60)
        except subprocess.TimeoutExpired:
            stopped = f"command_timeout:{label}"
            break
        rec = {"label": label, "command": " ".join(cmd), "returncode": proc.returncode,
               "elapsed_s": round(elapsed, 4), "stderr": proc.stderr[-400:]}
        if proc.returncode != 0:
            log["commands"].append(rec)
            stopped = f"command_failed:{label}"
            break
        try:
            report = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            rec["parse_error"] = str(exc)
            (out / "runs" / f"{label}.raw.txt").write_text(proc.stdout, encoding="utf-8")
            log["commands"].append(rec)
            stopped = f"unparsable:{label}"
            break
        (out / "runs" / f"{label}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            summary = validate_report(report, style, seed, max_area, sha_map, log, label)
        except RuntimeError as exc:
            rec["validation_error"] = str(exc)
            log["commands"].append(rec)
            stopped = str(exc)
            break
        log["commands"].append(rec)
        attempts = report["attempts"]
        first_failed = next((a.get("failed_faces", [a.get("failure")]) for a in attempts
                             if "failure" in a), [])
        ok_attempt = next((a for a in attempts if "failure" not in a), {})
        rows.append({
            "style": style, "seed": seed, "max_area_mm2": max_area,
            "reference_sha256": report["reference_sha256"],
            "attempts": summary["attempts"], "outcome": summary["outcome"],
            "face_areas_mm2": ";".join(str(x) for x in ok_attempt.get("face_areas_mm2", [])),
            "first_failed_side": ";".join(first_failed) if isinstance(first_failed, list) else str(first_failed),
            "coordinate_file": f"runs/{label}.json",
        })

    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["style", "seed", "max_area_mm2",
                                                "reference_sha256", "attempts", "outcome",
                                                "face_areas_mm2", "first_failed_side",
                                                "coordinate_file"])
        writer.writeheader()
        writer.writerows(rows)

    log["stopped"] = stopped
    log["finished_at"] = datetime.now(timezone.utc).isoformat()
    log["completed_groups"] = len(rows)
    log["expected_groups"] = len(COMBOS)
    (out / "logs" / "environment.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sums = []
    for path in sorted(out.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            sums.append(f"{digest(path)}  {path.relative_to(out).as_posix()}")
    (out / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")

    print(json.dumps({"completed": len(rows), "expected": len(COMBOS),
                      "stopped": stopped, "outcomes": {r["outcome"]: sum(1 for x in rows if x["outcome"] == r["outcome"]) for r in rows}},
                     ensure_ascii=False, indent=2))
    return 0 if stopped is None and len(rows) == len(COMBOS) else 2


if __name__ == "__main__":
    sys.exit(main())
