"""Regression against the registered G0 cases, including owner identities."""
import json
from pathlib import Path
import sys
import time
import unittest

import numpy as np
from shapely.geometry import box

HERE = Path(__file__).resolve().parent
RECORDS = HERE.parents[1] / 'development/records'
sys.path[:0] = [str(HERE), str(RECORDS/'G0-LIVE-REGION')]
from reference_partition import partition, rectangle_cells


class ReferencePartition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import curve_trial
        cls.styles = json.loads((RECORDS/'G0-FIVE-JUNCTIONS/profiles.json').read_bytes())

    def test_frozen_layout(self):
        import five
        from g0_execution_plan import _load_style_cases
        for key, (w, h, n) in _load_style_cases().items():
            with self.subTest(style=key):
                profile = self.styles[key]
                import field_generator
                from unittest.mock import patch
                # Compare before the live gate removes triangular topology
                # (one G0 E owner has only three neighbours).
                with patch.object(field_generator, "cells", rectangle_cells):
                    pts, owners, areas = five.layout(w, h, n, profile, np.random.default_rng(999))
                unit = np.sqrt(w*h/n)
                pts = five.adjust(pts, owners, w, h, unit, profile)
                pts, _ = five.constrain(pts, owners, w, h, areas, unit)
                base, links, target = five.layout(w, h, n, profile, np.random.default_rng(999))
                base = five.adjust(base, links, w, h, unit, profile)
                base, _ = five.constrain(base, links, w, h, target, unit)
                self.assertEqual(owners, links)
                np.testing.assert_array_equal(pts, base)
                np.testing.assert_array_equal(areas, target)

    def test_large_e_keeps_simple_rings_and_owners(self):
        import five
        from shapely.geometry import Polygon
        from shapely import union_all
        domain = box(0, 0, 12000, 10000)
        pts, adj, areas, unit, route = partition(
            domain, 700, 43, self.styles["E"], time.monotonic()+120, None)
        self.assertEqual(route, "g0-rectangle")
        paths = five.rings(adj, len(areas))
        self.assertEqual(len(paths), 700)
        self.assertGreaterEqual(min(map(len, paths)), 4)
        self.assertLessEqual(max(map(len, paths)), 8)
        faces = [Polygon(pts[path]) for path in paths]
        self.assertTrue(all(p.is_valid for p in faces))
        self.assertLess(union_all(faces).symmetric_difference(domain).area, .01)
        self.assertLess(abs(sum(p.area for p in faces)-domain.area), .01)

    def test_native_hole(self):
        import regions
        import planar_speed
        from unittest.mock import patch
        domain = box(0, 0, 4000, 3000).difference(box(1200, 900, 2200, 1900))
        profile = self.styles['B']
        with patch.object(regions, 'power_cells', planar_speed.power_cells):
            cells, unit = regions.relax(domain, 48, 43, profile, time.monotonic()+120)
        original = regions.extract(cells, domain, 48)
        pts, adj, areas, _, route = partition(domain, 48, 43, profile, 0,
            lambda *args: (*original, unit, 'relaxed'))
        self.assertEqual(route, 'g0-relaxed')
        for edge, owners in adj.items():
            if len(owners) == 1:
                np.testing.assert_array_equal(pts[list(edge)], original[0][list(edge)])
        self.assertAlmostEqual(sum(areas), domain.area)
        np.testing.assert_array_equal(np.argsort(areas, kind='stable'),
                                      np.argsort(original[2], kind='stable'))
        self.assertGreater(areas.std(), original[2].std())


if __name__ == '__main__':
    unittest.main()
