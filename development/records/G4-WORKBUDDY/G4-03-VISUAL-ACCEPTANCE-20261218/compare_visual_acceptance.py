"""Three-panel visual acceptance check at one scale.

Left   the G0 visual-accepted sample (the standard)
Middle the software's default output
Right  the software's legacy-layout output

All three show the same physical extent at the same millimetres per pixel,
so the stone size, the size spread and the joint character can be compared
directly instead of being a scale illusion.

Usage:
    python compare_visual_acceptance.py <out.png>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/Natural-Stone-Studio")
sys.path.insert(0, str(REPO / "development/records/G0-FIVE-JUNCTIONS"))

from shapely.geometry import LineString
from shapely.ops import polygonize_full

STONE_FILL = (222, 214, 200)
STONE_EDGE = (58, 52, 44)
PAPER = (250, 249, 246)
LABEL = 96


def font(size):
    for name in ("msyh.ttc", "simhei.ttf", "arial.ttf"):
        path = Path("C:/Windows/Fonts") / name
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def load_stones(geometry_path: Path):
    data = json.loads(geometry_path.read_text(encoding="utf8"))
    lines = [LineString(e["points"]) for e in data["edges"]]
    polys, _, _, _ = polygonize_full(lines)
    stones = []
    for polygon in polys.geoms:
        if not polygon.is_valid or polygon.area <= 0:
            continue
        stones.append({"exterior": list(polygon.exterior.coords),
                       "area": polygon.area})
    return data, stones


def render(stones, width_mm, height_mm, crop, target_px):
    """The middle of the field, at the crop extent."""
    cw, ch = crop
    scale = (target_px - 40) / cw
    height_px = int(round(ch * scale)) + 40
    image = Image.new("RGB", (target_px, height_px), PAPER)
    pen = ImageDraw.Draw(image)
    ox = (width_mm - cw) / 2.0
    oy = (height_mm - ch) / 2.0

    def to_px(p):
        return (20 + (p[0] - ox) * scale, height_px - 20 - (p[1] - oy) * scale)

    for stone in stones:
        pen.polygon([to_px(p) for p in stone["exterior"]], fill=STONE_FILL)
    for stone in stones:
        ring = stone["exterior"]
        pen.line([to_px(p) for p in ring] + [to_px(ring[0])],
                 fill=STONE_EDGE, width=3)
    return image


def panel(title, subtitle, image):
    canvas = Image.new("RGB", (image.width, image.height + LABEL), (255, 255, 255))
    canvas.paste(image, (0, 0))
    pen = ImageDraw.Draw(canvas)
    pen.text((12, image.height + 10), title, fill=(20, 20, 20), font=font(28))
    pen.text((12, image.height + 48), subtitle, fill=(90, 90, 90), font=font(20))
    return canvas


def main():
    out = Path(sys.argv[1]).resolve()
    accepted = Path(sys.argv[2]).resolve()
    ref_run = Path(sys.argv[3]).resolve()
    legacy_run = Path(sys.argv[4]).resolve()
    crop_mm = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0

    acc_data, acc_stones = load_stones(accepted / "geometry.json")
    ref_data, ref_stones = load_stones(ref_run / "geometry.json")
    leg_data, leg_stones = load_stones(legacy_run / "geometry.json")

    # A common extent that fits every panel, so the three sides show the
    # same millimetres at the same size.
    if crop_mm:
        crop = (crop_mm, crop_mm)
    else:
        crop = (min(float(acc_data["width"]), float(ref_data["width"]),
                    float(leg_data["width"])),
                min(float(acc_data["height"]), float(ref_data["height"]),
                    float(leg_data["height"])))
    target = 1000

    p1 = panel(f"{accepted.name}",
               f"{len(acc_stones)} 块 / {acc_data['width']:.0f}×{acc_data['height']:.0f} mm "
               f"· 种子 {acc_data.get('seed')} · 已验收基线",
               render(acc_stones, acc_data["width"], acc_data["height"], crop, target))
    p2 = panel("软件真实输出 · 默认（参照布局）",
               f"{len(ref_stones)} 块 / {ref_data['width']:.0f}×{ref_data['height']:.0f} mm "
               f"· 同尺度截取 {crop[0]:.0f}×{crop[1]:.0f} mm",
               render(ref_stones, ref_data["width"], ref_data["height"], crop, target))
    p3 = panel("软件真实输出 · 传统布局",
               f"{len(leg_stones)} 块 / {leg_data['width']:.0f}×{leg_data['height']:.0f} mm "
               f"· 同尺度截取 {crop[0]:.0f}×{crop[1]:.0f} mm",
               render(leg_stones, leg_data["width"], leg_data["height"], crop, target))

    gap = 24
    width = sum(p.width for p in (p1, p2, p3)) + gap * 2
    height = max(p.height for p in (p1, p2, p3))
    canvas = Image.new("RGB", (width, height), (255, 255, 255))
    x = 0
    for part in (p1, p2, p3):
        canvas.paste(part, (x, 0))
        x += part.width + gap
    canvas.save(out)
    print(json.dumps({"out": str(out), "accepted_stones": len(acc_stones),
                      "reference_stones": len(ref_stones),
                      "legacy_stones": len(leg_stones),
                      "crop_mm": list(crop)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
