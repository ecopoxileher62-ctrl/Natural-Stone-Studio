"""G4 visual comparison output for one five-style 120 m2 sample.

Reads the real generation artefacts and renders three kinds of view:

1. ``full.png``      - the whole 120 m2 field, every stone filled and
   outlined, drawn from the real ``geometry.json`` produced by the frozen
   engine.
2. ``detail-*.png``  - real local details taken from the same geometry.
3. ``compare.png``   - the registered original image on the left and the
   real software output on the right at the same millimetres per pixel.

The registered original is only rescaled for display; it is never cropped,
redrawn, painted over or replaced. The software side is always the real
generated geometry, never a preview image, an archive replay or a mock.

The comparison uses the accepted case of the style as the physical extent
of the original image: the frozen engine learned each style from a picture
of that case, so the same case extent is the only honest scale at which
the two can be put side by side.

Usage:
    python render_style_comparison.py <style> <sample_dir> <out_dir> [reference]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[4]
LOCKED = REPO / "development" / "records" / "G0-FIVE-JUNCTIONS"
if str(LOCKED) not in sys.path:
    sys.path.insert(0, str(LOCKED))
from five import CASES  # noqa: E402

ORIGINALS = REPO / "references" / "originals"

STONE_FILL = (222, 214, 200)
STONE_EDGE = (58, 52, 44)
DETAIL_COUNT = 3
DETAIL_SPAN_MM = 4200.0


def _font(size: int):
    for name in ("msyh.ttc", "simhei.ttf", "arial.ttf"):
        candidate = Path("C:/Windows/Fonts") / name
        if candidate.is_file():
            try:
                return ImageFont.truetype(str(candidate), size)
            except OSError:
                continue
    return ImageFont.load_default()


def load_stones(geometry: dict) -> list[dict]:
    """Rebuild every stone outline from the real generation edges."""
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full

    lines = [LineString(edge["points"]) for edge in geometry["edges"]]
    polygons, _, _, _ = polygonize_full(lines)
    stones = []
    for polygon in polygons.geoms:
        if not polygon.is_valid or polygon.area <= 0.0:
            continue
        stones.append({
            "exterior": list(polygon.exterior.coords),
            "area": polygon.area,
            "centroid": (polygon.centroid.x, polygon.centroid.y),
        })
    return stones


def _outline(stone: dict) -> list[tuple[float, float]]:
    return [(float(x), float(y)) for x, y in stone["exterior"]]


def _draw(image: Image.Image, stones: list[dict], scale: float,
          origin: tuple[float, float], height_px: int) -> None:
    pen = ImageDraw.Draw(image)

    def to_px(point):
        return (20 + (point[0] - origin[0]) * scale,
                height_px - 20 - (point[1] - origin[1]) * scale)

    for stone in stones:
        pen.polygon([to_px(p) for p in _outline(stone)], fill=STONE_FILL)
    for stone in stones:
        outline = _outline(stone)
        pen.line([to_px(p) for p in outline] + [to_px(outline[0])],
                 fill=STONE_EDGE, width=3)


def render_full(stones: list[dict], width_mm: float, height_mm: float,
                target_px: int = 2200) -> Image.Image:
    """The whole field drawn from the real stone outlines."""
    margin = 40
    scale = (target_px - 2 * margin) / width_mm
    height_px = int(round(height_mm * scale)) + 2 * margin
    image = Image.new("RGB", (target_px, height_px), (250, 249, 246))
    pen = ImageDraw.Draw(image)

    def to_px(point):
        return (margin + point[0] * scale,
                height_px - margin - point[1] * scale)

    for stone in stones:
        pen.polygon([to_px(p) for p in _outline(stone)], fill=STONE_FILL)
    for stone in stones:
        outline = _outline(stone)
        pen.line([to_px(p) for p in outline] + [to_px(outline[0])],
                 fill=STONE_EDGE, width=3)
    return image


def render_region(stones: list[dict], origin: tuple[float, float],
                  span_mm: tuple[float, float], target_px: int = 1100
                  ) -> Image.Image:
    """A real region of the field, at a given millimetres-per-pixel scale."""
    span_x, span_y = span_mm
    scale = (target_px - 40) / span_x
    height_px = int(round(span_y * scale)) + 40
    image = Image.new("RGB", (target_px, height_px), (250, 249, 246))
    _draw(image, stones, scale, origin, height_px)
    return image


def render_detail(stones: list[dict], width_mm: float, height_mm: float,
                  center: tuple[float, float], span_mm: float = DETAIL_SPAN_MM,
                  target_px: int = 1100) -> Image.Image:
    """A real local detail of the field around a given centre."""
    half = span_mm / 2.0
    origin = (center[0] - half, center[1] - half)
    return render_region(stones, origin, (span_mm, span_mm), target_px)


def pick_detail_centres(stones: list[dict]) -> list[tuple[float, float]]:
    """Pick real, well-separated places that carry many stones."""
    if not stones:
        return [(0.0, 0.0)]
    bins: dict[tuple[int, int], list[dict]] = {}
    cell = DETAIL_SPAN_MM
    for stone in stones:
        key = (int(stone["centroid"][0] // cell), int(stone["centroid"][1] // cell))
        bins.setdefault(key, []).append(stone)
    ranked = sorted(bins.items(), key=lambda item: (-len(item[1]), item[0]))
    chosen: list[tuple[float, float]] = []
    for (_key, group) in ranked:
        cx = sum(s["centroid"][0] for s in group) / len(group)
        cy = sum(s["centroid"][1] for s in group) / len(group)
        if all((cx - px) ** 2 + (cy - py) ** 2 > (DETAIL_SPAN_MM * 1.2) ** 2
               for px, py in chosen):
            chosen.append((cx, cy))
        if len(chosen) >= DETAIL_COUNT:
            break
    return chosen


def find_reference(style: str, explicit: str | None) -> Path | None:
    if explicit:
        candidate = Path(explicit)
        if candidate.is_file():
            return candidate
    folder = ORIGINALS / style
    if not folder.is_dir():
        return None
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() in (".webp", ".png", ".jpg", ".jpeg"):
            return path
    return None


def build_comparison(reference_path: Path, reference: Image.Image,
                     output: Image.Image, title: str, subtitle: str,
                     scale_note: str) -> Image.Image:
    """Original image on the left, real software output on the right.

    Both sides are drawn at the same millimetres per pixel, so the stone
    size can be compared directly instead of being a scale illusion.
    """
    label_height = 96
    gap = 40
    left = reference.copy()
    right = output.copy()

    width = left.width + gap + right.width
    canvas = Image.new("RGB", (width, max(left.height, right.height) + label_height),
                       (255, 255, 255))
    canvas.paste(left, (0, 0))
    canvas.paste(right, (left.width + gap, 0))
    panel_height = max(left.height, right.height)
    pen = ImageDraw.Draw(canvas)
    font = _font(30)
    small = _font(22)
    pen.text((12, panel_height + 10), "登记原图 " + reference_path.name,
             fill=(20, 20, 20), font=font)
    pen.text((12, panel_height + 48), scale_note, fill=(90, 90, 90), font=small)
    pen.text((left.width + gap + 12, panel_height + 10),
             "软件真实输出", fill=(20, 20, 20), font=font)
    pen.text((left.width + gap + 12, panel_height + 48), title,
             fill=(90, 90, 90), font=small)
    pen.text((left.width + gap + 12, panel_height + 74), subtitle,
             fill=(90, 90, 90), font=small)
    return canvas


def main() -> int:
    if len(sys.argv) < 4:
        print("usage: render_style_comparison.py <style> <sample_dir> "
              "<out_dir> [reference]", file=sys.stderr)
        return 64
    style = sys.argv[1]
    sample = Path(sys.argv[2]).resolve()
    out = Path(sys.argv[3]).resolve()
    reference_arg = sys.argv[4] if len(sys.argv) > 4 else None
    out.mkdir(parents=True, exist_ok=True)

    geometry_path = sample / "geometry.json"
    if not geometry_path.is_file():
        print("no geometry.json in " + str(sample), file=sys.stderr)
        return 2
    geometry = json.loads(geometry_path.read_text(encoding="utf-8"))
    width_mm = float(geometry["width"])
    height_mm = float(geometry["height"])
    stones = load_stones(geometry)
    if not stones:
        print("no stones rebuilt from the real geometry", file=sys.stderr)
        return 2

    full = render_full(stones, width_mm, height_mm)
    full.save(out / "full.png")

    centres = pick_detail_centres(stones)
    for index, centre in enumerate(centres, 1):
        render_detail(stones, width_mm, height_mm, centre).save(
            out / f"detail-{index}.png")

    reference = find_reference(style, reference_arg)
    if reference is not None:
        # The accepted case is the physical extent of the original picture
        # for this style, so the same extent of the real 120 m2 output is
        # the only honest side-by-side comparison.
        case_w, case_h, case_n = CASES[style]
        original = Image.open(reference).convert("RGB")
        mm_per_px = case_w / original.width
        crop_w = min(case_w, width_mm)
        crop_h = min(case_h, height_mm)
        # Take the crop from the middle of the real field.
        origin = ((width_mm - crop_w) / 2.0, (height_mm - crop_h) / 2.0)
        crop = render_region(stones, origin, (crop_w, crop_h),
                             target_px=max(1, int(round(crop_w / mm_per_px))))
        crop = crop.resize((original.width, max(1, int(round(crop.height *
                            original.width / crop.width)))),
                           Image.Resampling.LANCZOS)
        subtitle = (f"{len(stones)} 块 / {width_mm/1000.0:.1f}×{height_mm/1000.0:.1f} m"
                    f" / 种子 {geometry.get('seed')} · 同尺度截取 "
                    f"{crop_w:.0f}×{crop_h:.0f} mm")
        scale_note = (f"同一比例 {mm_per_px:.2f} mm/像素 · "
                      f"对照已验收用例 {case_w}×{case_h} mm / {case_n} 块")
        build_comparison(reference, original, crop,
                         f"{style} 风格 120 m² 实际铺装", subtitle,
                         scale_note).save(out / "compare.png")

    print(json.dumps({"style": style, "stones": len(stones),
                      "details": len(centres),
                      "reference": reference.name if reference else None,
                      "width_mm": width_mm, "height_mm": height_mm},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
