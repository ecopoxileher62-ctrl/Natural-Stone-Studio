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

    def test_compound_candidates_respect_both_contacts(self):
        from planar_joint import compound_bows
        from shared_seam_runtime import thresholds, seam_quality
        rules = thresholds("B")
        endpoints = np.array([[312., 57.], [751., 232.]])
        candidates = list(compound_bows(endpoints, rules))
        self.assertTrue(candidates)
        for item in candidates:
            points = item["points"]
            np.testing.assert_array_equal(points[[0, -1]], endpoints)
            self.assertTrue(np.all(np.linalg.norm(np.diff(points, axis=0), axis=1) > 0))
        self.assertTrue(any(seam_quality.seam_metrics(item["points"], rules, "B")["passed"]
                            for item in candidates))
        self.assertEqual(list(compound_bows(endpoints[[0, 0]], rules)), [])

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

    def test_b_recenter_does_not_lose_small_cells(self):
        import five
        from shapely.geometry import Polygon
        pts, adj, areas, unit, route = partition(
            box(0, 0, 12000, 10000), 520, 44, self.styles["B"], time.monotonic()+120, None)
        self.assertEqual(route, "g0-rectangle")
        self.assertEqual(len(areas), 520)
        self.assertAlmostEqual(sum(areas)/1e6, 120.)
        for path in five.rings(adj, 520):
            self.assertGreaterEqual(len(path), 4)
            self.assertLessEqual(len(path), 8)
            self.assertTrue(Polygon(pts[path]).is_valid)

    def test_short_contacts_are_added_without_losing_existing_slides(self):
        from unittest.mock import patch
        from planar_joint import contact_plan
        edges = [dict(nodes=[3, 4], owners=[82], source_interval=[0, .2, .4]),
                 dict(nodes=[4, 5], owners=[82, 6]),
                 dict(nodes=[6, 7], owners=[7], source_interval=[0, .4, .6])]
        prior = [dict(nodes=[6, 7], owners=[7])]
        with patch("joint_select.arc_of", return_value=72.):
            plan = contact_plan(edges, [None], {82}, lambda *_: prior)
        self.assertEqual(plan[0]["movable"], [(1, 4)])
        self.assertEqual(plan[1:], prior)
        self.assertEqual(len(prior), 1)

    def test_shared_arc_candidates_keep_both_contacts(self):
        from planar_joint import profile_arcs
        from shared_seam_runtime import thresholds
        points = np.array([[1.2, 8.1], [488., 177.]])
        for key in "ABCDE":
            rules = thresholds(key)
            for item in profile_arcs(points, rules):
                xy = item["points"]
                np.testing.assert_array_equal(xy[[0, -1]], points)
                self.assertTrue(np.isfinite(xy).all())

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
