"""Extract the closed boundary of a drawing into a clean DXF.

A drawing that carries leader lines and text labels cannot be imported as it
is: the native reader walks every model-space entity and refuses anything
that is not a contour. This tool keeps the closed boundary only, so the same
field can be re-run through the engine and compared with the desktop.

Usage:
  python research/g2_chatgpt/extract_boundary.py <source.dxf> <target.dxf>
"""
import sys
from pathlib import Path

import ezdxf


def extract(source, target):
    document = ezdxf.readfile(source)
    out = ezdxf.new("R2010", units=document.units)
    kept = 0
    for entity in document.modelspace():
        if entity.dxftype() != "LWPOLYLINE" or not entity.closed:
            continue
        points = list(entity.get_points("xy"))
        if len(points) < 3:
            continue
        out.modelspace().add_lwpolyline(points, format="xy", close=True)
        kept += 1
    if kept == 0:
        raise ValueError("No closed boundary found")
    out.saveas(target)
    return kept


def main():
    source = Path(sys.argv[1]).resolve()
    target = Path(sys.argv[2]).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    kept = extract(source, target)
    print(f"kept {kept} closed boundary, wrote {target}")


if __name__ == "__main__":
    main()
