"""Regression for perimeter sites, area bands and simultaneous small-site exchanges."""
from pathlib import Path
import sys
import unittest

import numpy as np
from shapely.geometry import Polygon, box

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parents[1]/'development/records/G0-LIVE-REGION')]
from arc_sites import curved_runs, ranked_bounds
from paving_controls import mixed_targets


class BoundarySites(unittest.TestCase):
    def test_smooth_annulus_capacity_and_no_stock_reduction(self):
        from arc_sites import boundary_capacity
        from shapely.geometry import Point
        outer, hole = [Point(0, 0).buffer(r, quad_segs=32) for r in (3000, 2200)]
        paths = [list(hole.exterior.coords), list(outer.exterior.coords)]
        self.assertTrue(list(curved_runs(outer))[0].is_ring)
        self.assertGreater(boundary_capacity(paths, 20), 20)
        self.assertEqual(boundary_capacity(paths, 100), 100)
        self.assertEqual(boundary_capacity(paths[1:], 20), 20)

    def test_convex_spans_do_not_depend_on_source_winding(self):
        from arc_sites import convex_spans
        x = np.arange(-3,4)
        pts = list(zip(x, 2-.04*x*x)) + [(3,0),(-3,0)]
        a,b = [list(convex_spans(Polygon(path))) for path in (pts,pts[::-1])]
        self.assertEqual(len(a),1)
        self.assertAlmostEqual(a[0].length,b[0].length)

    def test_straight_subdivisions_are_not_arcs(self):
        shape = Polygon([(0,0),(5,0),(5,1),(4,1),(3,1),(2,1),(1,1),(0,1)])
        self.assertFalse(list(curved_runs(shape)))
        self.assertFalse(list(curved_runs(box(0,0,1,1))))

    def test_arc_crossing_ring_origin(self):
        x = np.arange(-3,4)
        points = list(zip(x, 2-.04*x*x)) + [(3,0),(-3,0)]
        shape = Polygon(points[3:]+points[:3])
        runs = list(curved_runs(shape))
        self.assertEqual(len(runs),1)
        self.assertEqual(len(runs[0].coords),7)

    def test_area_targets_are_not_piece_counts(self):
        lengths = np.array([8.,2.,4.,5.,3.])
        areas = np.array([35.,7.,20.,30.,8.])
        low, high = ranked_bounds(lengths,areas,[3.5,6.],[.15,.65])
        self.assertEqual(set(np.flatnonzero(low==0)),{1,4})
        self.assertEqual(set(np.flatnonzero(np.isinf(high))),{0})
        self.assertTrue((low<=high).all())

    def test_small_cluster_moves_without_rescaling(self):
        sizes = np.arange(1.,11.)
        adjacency = {(0,1):[0,1], (1,2):[1,3], (2,3):[3,9]}
        after = mixed_targets(sizes,adjacency)
        self.assertGreater(after[1],2)
        self.assertLessEqual(after[3],2)
        np.testing.assert_array_equal(sorted(after),sizes)

    def test_sharp_tangent_return_reserves_two_oblique_seams(self):
        from arc_sites import taper_sites
        from shapely.affinity import rotate
        from shapely.geometry import Point
        # Tangent arc followed by a narrow neck. The square arrangement
        # places its third site beyond the neck.
        t = np.linspace(0, np.pi / 2, 101)
        arc = list(zip(1050*np.sin(t), 1050*(1-np.cos(t))))
        shape = Polygon(arc + [(980,1800),(1100,3000),(6000,3000),(6000,0)])
        for angle in (0, 47):
            domain = rotate(shape,angle,origin=(0,0))
            sites, support = taper_sites(domain,765)
            self.assertTrue(all(domain.contains(Point(q)) for q in sites))
            for i, pair in enumerate(((1,2),(2,3)),1):
                ends = support[list(pair)]
                np.testing.assert_allclose(np.linalg.norm(ends-sites[0],axis=1),
                                           np.linalg.norm(ends-sites[i],axis=1))
