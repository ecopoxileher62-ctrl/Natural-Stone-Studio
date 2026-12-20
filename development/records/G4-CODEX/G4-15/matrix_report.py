from pathlib import Path
import json
import sys

d = Path(sys.argv[1])
rows = json.loads((d / "results-summary.json").read_bytes())
cases = {r["case"]: r for r in rows}
print("# 新 P/M/S 规则 · 120㎡多荒料诊断实测\n")
print("同一矩形 CAD，请求种子 43。实际种子含软件自动恢复。")
print("余量为实际最大面积石板的零容差旋转裁切瓶颈余量。最大板面积比为实测面积除以意向图最大完整板按荒料缩放后的面积。")
print("其余板分位差为移除双方最大板并按各自均值归一化后，21 个面积分位的平均绝对差，仅用于对照。")
print("并行耗时保留为实测记录。面积门通过与施工放行分别记录。\n")
print("| 风格 | 荒料 mm | 有效种子 | 秒 | 围合块数 | 分缝偏差 | 裁切余量 mm | 最大板面积比 | 其余板分位差 | P/M/S 面积门 |")
print("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
for style in "BCDE":
    for stock in ("1500x1000", "1200x1200", "900x600"):
        key = f"{style}-{stock}"
        r = cases.get(key)
        if r is None:
            print(f"| {style} | {stock} | — | — | — | — | — | — | — | 待取得本次回读 |")
            continue
        export = r.get("export")
        if not r["generated"] or not export:
            if r.get("failed_seeds"):
                failures = "、".join(str(item["seed"]) for item in r["failed_seeds"])
                print(f"| {style} | {stock} | {failures} | — | — | — | — | — | — | 几何门未通过，未取得可交付 DXF |")
                continue
            print(f"| {style} | {stock} | — | {r['seconds']:.2f} | — | — | — | — | — | 本次生成或回读失败 |")
            continue
        grade = r["grade_distribution"]
        parts = " / ".join(f"{grade['area_share'][p]:.1%}" for p in "PMS")
        status = "通过" if grade["passed"] else "未通过"
        print(f"| {style} | {stock} | {r['effective_seed']} | {r['seconds']:.2f} | "
              f"{export['faces']} | {export['deviations']} | {r['largest']['remaining_mm']:.2f} | "
              f"{r['largest_to_reference_area']:.3f} | {r['remaining_area_quantile_mae']:.3f} | "
              f"{parts}（{status}） |")
