"""Export a plan whose boundary is curved, holed or mixed.

The source drawings are the registered G0 curve cases; the layouts are the
real engine output recorded for them, so the test exercises the export path
without a new generation run.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ._bootstrap import REPO_ROOT

import ezdxf

from nss_app.services import planar

CURVE_INPUTS = (REPO_ROOT / "development/records/G0-CURVE-SUPPORT/work/curve-inputs")
FIXTURES = REPO_ROOT / "tests/application/fixtures/curved"
CASES = {
    "arc": ("arc.dxf", 38, {"ARC": 1, "LINE": 3}),
    "bulge": ("bulge.dxf", 39, {"LWPOLYLINE": 1}),
    "hole": ("hole.dxf", 39, {"LWPOLYLINE": 1, "CIRCLE": 1}),
}


class CurvedExportTests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.target = Path(self.folder.name) / "plan.dxf"

    def source(self, name):
        return (CURVE_INPUTS / name).read_bytes()

    def layout(self, name):
        return [json.loads((FIXTURES / f"{name}_layout.json").read_bytes())]

    def test_curved_sources_export(self):
        for name, (drawing, faces, kinds) in CASES.items():
            with self.subTest(case=name):
                raw = self.source(drawing)
                layouts = self.layout(name)
                report = planar.export_plan(raw, layouts, self.target)
                self.assertTrue(self.target.exists())
                self.assertTrue(report["curved_boundary"])
                self.assertEqual(report["faces"], faces)
                document = ezdxf.readfile(self.target)
                self.assertEqual(document.units, 4)
                space = document.modelspace()
                outline = [e for e in space if e.dxf.layer == planar.OUTLINE]
                joints = [e for e in space if e.dxf.layer == planar.JOINT]
                labels = [e for e in space if e.dxf.layer == planar.LABEL]
                counts = {}
                for entity in outline:
                    counts[entity.dxftype()] = counts.get(entity.dxftype(), 0) + 1
                self.assertEqual(counts, kinds)
                self.assertEqual(len(labels), faces)
                self.assertEqual(len(joints), report["seams"])
                self.assertEqual(len({e.dxf.text for e in labels}), faces)

    def test_curved_boundary_keeps_its_true_geometry(self):
        raw = self.source("arc.dxf")
        planar.export_plan(raw, self.layout("arc"), self.target)
        document = ezdxf.readfile(self.target)
        arcs = [e for e in document.modelspace()
                if e.dxf.layer == planar.OUTLINE and e.dxftype() == "ARC"]
        self.assertEqual(len(arcs), 1)
        source = ezdxf.readfile(str(CURVE_INPUTS / "arc.dxf"))
        original = [e for e in source.modelspace() if e.dxftype() == "ARC"][0]
        self.assertAlmostEqual(arcs[0].dxf.radius, original.dxf.radius, places=9)
        self.assertAlmostEqual(arcs[0].dxf.center.x, original.dxf.center.x, places=9)
        self.assertAlmostEqual(arcs[0].dxf.start_angle, original.dxf.start_angle, places=9)

    def test_bulge_survives_the_export(self):
        raw = self.source("bulge.dxf")
        planar.export_plan(raw, self.layout("bulge"), self.target)
        document = ezdxf.readfile(self.target)
        polylines = [e for e in document.modelspace()
                     if e.dxf.layer == planar.OUTLINE and e.dxftype() == "LWPOLYLINE"]
        self.assertEqual(len(polylines), 1)
        self.assertTrue(polylines[0].has_arc, "the bulge segment must not be flattened away")

    def test_a_second_unrelated_region_is_refused(self):
        raw = self.source("arc.dxf")
        document = ezdxf.readfile(str(CURVE_INPUTS / "arc.dxf"))
        document.modelspace().add_lwpolyline(
            [(9000, 9000), (9100, 9000), (9100, 9100), (9000, 9100)], close=True)
        extra = Path(self.folder.name) / "extra.dxf"
        document.saveas(extra)
        with self.assertRaises(ValueError):
            planar.export_plan(extra.read_bytes(), self.layout("arc"), self.target)
        self.assertFalse(self.target.exists())

    def test_empty_plan_is_still_refused(self):
        with self.assertRaises(ValueError):
            planar.export_plan(self.source("arc.dxf"), [], self.target)


if __name__ == "__main__":
    unittest.main()
