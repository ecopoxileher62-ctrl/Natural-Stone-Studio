"""Exercise the export gate using actual two-region engine records."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import ezdxf
from ._bootstrap import REPO_ROOT
from nss_app.services import planar


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.source = (REPO_ROOT / "application/fixtures/two_small_regions.dxf").read_bytes()
        self.runs = REPO_ROOT / "development/records/UI-02"
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.target = Path(self.folder.name) / "plan.dxf"

    def layouts(self, run):
        return [json.loads((self.runs / run / str(i) / "layout.json").read_bytes()) for i in (1, 2)]

    def test_actual_plan(self):
        report = planar.export_plan(self.source, self.layouts("A43"), self.target)
        self.assertEqual([r["region"] for r in report["regions"]], [1, 2])
        self.assertEqual(sum(r["cells"] for r in report["regions"]), 76)
        self.assertTrue(all(r["closure_error_mm2"] <= 1e-5 for r in report["regions"]))
        doc = ezdxf.readfile(self.target)
        self.assertEqual(doc.units, 4)
        self.assertEqual(len(doc.modelspace().query("TEXT")), 76)
        self.assertEqual({k: doc.layers.get(k).color for k in planar.LAYERS}, planar.LAYERS)

    def test_invalid_data_preserves_existing_drawing(self):
        self.target.write_bytes(b"previous")
        for failure in ("duplicate", "missing", "number"):
            with self.subTest(failure=failure):
                layouts = self.layouts("A43")
                seams = layouts[0]["seams"]
                if failure == "duplicate":
                    seams.append(seams[0])
                if failure == "missing":
                    seams.pop()
                if failure == "number":
                    faces = layouts[0]["faces"]
                    faces[0]["number"] = faces[1]["number"]
                with self.assertRaises(ValueError):
                    planar.export_plan(self.source, layouts, self.target)
                self.assertEqual(self.target.read_bytes(), b"previous")
