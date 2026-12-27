"""Regression for bounded scoring shutdown and corner connectivity."""
from pathlib import Path
import sys
import threading
import unittest
import numpy as np
from shapely.geometry import Polygon
from shapely import union_all

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parents[1]/"development/records/G0-LIVE-REGION")]
from score_cleanup import close_scores
from reference_partition import open_corner_triangles


class WorkerAndCorner(unittest.TestCase):
    def test_shutdown_releases_only_pool_children(self):
        done = threading.Event()

        class Child:
            pid = 123
            def is_alive(self):
                return not done.is_set()

            def terminate(self):
                done.set()

        class Pool:
            _processes = {123: Child()}

            def shutdown(self, wait, cancel_futures):
                done.wait(2)

        self.assertEqual(close_scores(Pool(),timeout=.01), [123])
        self.assertTrue(done.is_set())

    def test_short_wall_switch_preserves_cover(self):
        import curve_trial
        from field_balance import rings
        pts = np.array([[0.,0.],[2.,0.],[2.5,0.],[4.,0.],[4.,2.],[4.,3.],[2.,3.],[0.,3.]])
        adj = {(0,1):[0],(1,2):[1],(2,3):[2],(3,4):[2],(4,5):[1],
               (5,6):[1],(6,7):[0],(0,7):[0],(1,6):[0,1],(2,4):[1,2]}
        new,graph = open_corner_triangles(pts,adj,1.,3)
        old_faces = [Polygon(pts[p]) for p in rings(adj,3)]
        new_faces = [Polygon(new[p]) for p in rings(graph,3)]
        self.assertEqual(sum(2 in row for row in graph.values()),4)
        self.assertTrue(union_all(new_faces).equals(union_all(old_faces)))
        self.assertEqual(sum(f.area for f in new_faces),12.)
        np.testing.assert_array_equal(new[3],pts[3])
