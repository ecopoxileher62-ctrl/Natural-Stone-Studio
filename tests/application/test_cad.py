from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ._bootstrap import REPO_ROOT
from nss_app.domain.cad import UnitAmbiguous, parse_dxf

FIXTURES = REPO_ROOT / "tests" / "application" / "fixtures"


class CadImportTests(unittest.TestCase):
    def test_two_regions_holes_obstacles_and_unit_conversion(self) -> None:
        source = FIXTURES / "sample_two_regions.dxf"
        before = source.read_bytes()
        draft = parse_dxf(source)
        self.assertEqual(draft.source_units, "mm")
        self.assertEqual(draft.scale, 1.0)
        self.assertEqual(source.read_bytes(), before, "原始 CAD 字节不得被导入过程修改")
        roles = [ring["role"] for ring in draft.rings]
        self.assertEqual(roles.count("outer"), 2)
        self.assertIn("hole", roles)
        self.assertIn("obstacle", roles)
        self.assertEqual([issue["severity"] for issue in draft.issues], [])
        boundary = draft.to_boundary("BND", "ASSET")
        self.assertEqual(boundary["validation"], "PASS")
        self.assertEqual(boundary["source_units"], "mm")
        self.assertEqual(len(boundary["rings"]), 4)

    def test_open_ring_is_blocking(self) -> None:
        draft = parse_dxf(FIXTURES / "open_ring.dxf", "mm")
        self.assertEqual(draft.to_boundary("BND", "ASSET")["validation"], "FAIL")
        self.assertTrue(any(issue["code"] == "OPEN_RING" for issue in draft.issues))

    def test_ambiguous_units_require_explicit_choice(self) -> None:
        import ezdxf

        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "unitless.dxf"
            doc = ezdxf.new("R2010")
            doc.header["$INSUNITS"] = 0
            doc.modelspace().add_lwpolyline([(0, 0), (1, 0), (1, 1)], close=True)
            doc.saveas(str(target))
            with self.assertRaises(UnitAmbiguous):
                parse_dxf(target)
            draft = parse_dxf(target, "m")
            self.assertEqual(draft.scale, 1000.0)


if __name__ == "__main__":
    unittest.main()
