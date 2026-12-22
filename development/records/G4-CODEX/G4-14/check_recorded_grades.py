"""Check that saved desktop grades and the scale plan agree with the style registry."""
from collections import Counter
import json
from pathlib import Path
import sys

from shapely.geometry import Polygon
from natural_stone_studio.core.grading import measure_stone
from grade_bands import band_edges_mm, band_reference, classify

root = Path(sys.argv[1])
for file in sorted(root.rglob("layout.json")):
    layout = json.loads(file.read_bytes())
    scale = layout["scale"]
    style = layout["request"]["style"]
    assert band_reference(style)["sha256"] == layout["request"]["reference"]
    assert list(band_edges_mm(style, scale["reference_long_mm"])) == scale["grade_edges_mm"]
    grade_counts = Counter()
    for face in layout["faces"]:
        measure = measure_stone(face["number"], Polygon(face["ring"]))
        grade = classify(measure.major_length_mm, style, scale["reference_long_mm"])
        assert grade == face["grade"], (file, face["number"], face["grade"], grade)
        grade_counts[grade] += 1
    report = layout["grade_distribution"]
    assert all(report["count_share"][key] == grade_counts[key] / len(layout["faces"])
               for key in "PMS")
    print(file.relative_to(root), style, scale["stock_mm"], scale["grade_edges_mm"],
          grade_counts, report["area_share"], report["passed"])
