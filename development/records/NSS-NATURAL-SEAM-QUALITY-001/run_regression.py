"""Five style fixed regression for the public shared-seam curvature rule.

Task NSS-NATURAL-SEAM-QUALITY-001 (Natural Stone Studio).

The regression set is the accepted five style samples themselves, taken from
the frozen result packages through ``verified.json``.  Every sample keeps its
seed, its boundary, its style parameters and its accepted layout; only the
shared seams that break the public rule are re-coordinated.

The runner writes, for every sample, the before and after curvature gate
result, the junction audit, the graded hard gates, the style identity numbers
and the coordination log, plus a single HTML page that shows every sample
before and after.
"""
from __future__ import annotations

import base64
import html
import json
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIVE = HERE.parent / "G0-FIVE-JUNCTIONS"

import apply_rule  # noqa: E402
import seam_quality  # noqa: E402


def accepted_map():
    """The accepted five style samples, exactly as verified.json points to them."""
    import re
    verified = json.loads((FIVE / "verified.json").read_bytes())
    out = {}
    for code, item in verified.items():
        if not re.fullmatch(r"[A-E]\d{2}", code):
            continue
        out[code] = item["folder"]
    return out


def run_batch(source_root, destination, thresholds, workers=4):
    destination = Path(destination)
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    mapping = accepted_map()
    results = {}

    def one(code):
        group = mapping[code]
        style = code[0]
        seed = int(code[1:])
        source = Path(source_root) / group
        target = destination / code
        started = time.monotonic()
        report = apply_rule.apply_rule(source, target, style, seed, thresholds, label=code)
        report["seconds"] = time.monotonic() - started
        return code, report

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for code, report in pool.map(one, sorted(mapping)):
            results[code] = report
            before = report["before"]
            after = report["after"]
            print(code, "straight", before["straight_internal_seams"], "->", after["straight_internal_seams"],
                  "| long", before["long_straight_seams"], "->", after["long_straight_seams"],
                  "| bow", before["below_style_bow"], "->", after["below_style_bow"],
                  "| fixed", report["coordination"]["fixed"],
                  "| unresolved", len(report["coordination"]["unresolved"]),
                  "| junction", before["junction_ok"], "->", after["junction_ok"],
                  flush=True)
    return results


def gallery(destination, results):
    """One offline page with every sample before and after."""
    destination = Path(destination)
    parts = ['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
             '<title>ABCDE 内部共享分缝自然曲率 修复前后对照</title><style>',
             'body{margin:0;background:#111418;color:#e8edf2;',
             'font:14px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif}',
             'header{padding:26px 32px;border-bottom:1px solid #2a3038;background:#171b21}',
             'header h1{margin:0 0 6px;font-size:22px}',
             'header p{margin:0;color:#9aa7b4}',
             '.wrap{padding:22px 32px 60px}',
             'h2{font-size:16px;margin:28px 0 12px;color:#c9d6e2}',
             '.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px}',
             '.card{background:#1b2027;border:1px solid #2a3038;border-radius:8px;overflow:hidden}',
             '.card img{display:block;width:100%;height:260px;object-fit:contain;background:#fff}',
             '.meta{padding:9px 12px;color:#9aa7b4;font-size:12px}',
             '.meta b{color:#e8edf2}',
             '.ok{color:#8ff0b3}.bad{color:#ffb3bd}',
             'table{border-collapse:collapse;width:100%;margin-top:10px;font-size:12px}',
             'td,th{border:1px solid #2a3038;padding:4px 8px;text-align:left}',
             '</style></head><body>',
             '<header><h1>ABCDE 内部共享分缝自然曲率 修复前后对照</h1>',
             '<p>公共曲率质量门（任务 NSS-NATURAL-SEAM-QUALITY-001）在共享缝协调层生效；'
             '每例使用已验收锁定样本，种子、边界、风格参数与布局不变。</p></header><div class="wrap">']
    for style in "ABCDE":
        codes = sorted(k for k in results if k[0] == style)
        if not codes:
            continue
        parts.append(f"<h2>风格 {style}</h2>")
        for code in codes:
            report = results[code]
            before = report["before"]
            after = report["after"]
            parts.append("<div style='margin-bottom:22px'>")
            parts.append("<table><tr><th>指标</th><th>修复前</th><th>修复后</th></tr>")
            for name, key in (("内部纯直线缝", "straight_internal_seams"),
                              ("明显长直段", "long_straight_seams"),
                              ("弯深低于风格区间", "below_style_bow"),
                              ("机械化波浪", "mechanical_waves"),
                              ("高频抖动", "jitter_seams"),
                              ("假折点", "fake_kinks"),
                              ("四岔节点", "junction_four")):
                b = before.get(key, 0)
                a = after.get(key, 0)
                cls = "ok" if a == 0 else "bad"
                parts.append(f"<tr><td>{name}</td><td>{b}</td><td class='{cls}'>{a}</td></tr>")
            parts.append("</table><div class='pair'>")
            for tag, name in (("修复前", "sample-before.png"), ("修复后", "sample.png")):
                path = Path(destination) / code / name
                if path.exists():
                    data = base64.b64encode(path.read_bytes()).decode()
                    mime = "image/png" if path.suffix == ".png" else "image/jpeg"
                    parts.append(f"<div class='card'><img src='data:{mime};base64,{data}'>"
                                 f"<div class='meta'><b>{code} {tag}</b><br>"
                                 f"重塑 {report['coordination']['fixed']} 条共享缝，"
                                 f"未解决 {len(report['coordination']['unresolved'])} 条</div></div>")
            parts.append("</div></div>")
    parts.append("</div></body></html>")
    out = Path(destination).parent / "ABCDE-曲率修复前后对照.html"
    out.write_text("".join(parts), encoding="utf-8")
    return out


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path,
                        help="Folder that holds the frozen accepted result groups")
    parser.add_argument("destination", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    thresholds = seam_quality.load_thresholds(HERE / "thresholds.json")
    results = run_batch(args.source_root, args.destination, thresholds, args.workers)
    summary = {code: {k: report[k] for k in ("before", "after", "coordination", "graded", "style_metrics")}
               for code, report in results.items()}
    (args.destination / "regression.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    page = gallery(args.destination, results)
    print("gallery", page)


if __name__ == "__main__":
    main()
