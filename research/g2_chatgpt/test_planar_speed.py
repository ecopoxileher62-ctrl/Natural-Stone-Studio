"""Differential checks against frozen routines, with fixed inputs only."""
import sys
import unittest
from time import monotonic
import numpy as np
from shapely.geometry import Polygon
from stone_limit_worker import LIVE
import planar_speed as fast


def load_tests(loader, tests, pattern):
    # Discovery may have imported another generation of the grading code.
    # The frozen engine explicitly requires a clean interpreter.
    if __name__ == "__main__":
        return tests
    import subprocess

    def run_isolated():
        result = subprocess.run([sys.executable, __file__, "-v"], capture_output=True,
                                text=True, timeout=120)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
    return unittest.TestSuite([unittest.FunctionTestCase(run_isolated)])


class EquivalenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(LIVE))
        import curve_trial
        cls.engine = curve_trial

    def test_power_clip_order(self):
        from prototype import power_cells
        domain = Polygon([(0,0),(12,0),(12,8),(7,8),(7,5),(0,5)])
        rng = np.random.default_rng(43)
        sites = rng.uniform(0,8,(90,2))
        for weights in [np.zeros(90), rng.uniform(-1,1,90)]:
            args = sites, weights, domain
            self.assertEqual([c.wkb for c in power_cells(*args)],
                             [c.wkb for c in fast.power_cells(*args)])

    def test_fit_all_fields(self):
        from stock_fit_continuous import exact_stock_fit
        for pts in [[(0,0),(1200,0),(1200,600),(0,600)],
                    [(100,1),(1020,20),(1150,670),(99,500),(10,200)],
                    [(0,0),(1300,1),(1501,1200),(200,1400)]]:
            for net in [(1170,570),(1200,600)]:
                self.assertEqual(exact_stock_fit(pts,*net,tolerance=0),
                                 fast.batched_fit(pts,*net,tolerance=0))

    def test_full_scaffold(self):
        import json
        import regions
        profile = json.loads((regions.LOCKED/"profiles.json").read_bytes())["A"]
        domain = Polygon([(0,0),(3000,0),(3000,2000),(0,2000)])
        args = domain,38,43,profile,monotonic()+60
        cells, unit = regions.scaffold(*args)
        actual, _ = fast.scaffold(*args)
        self.assertEqual([c.wkb for c in cells],[c.wkb for c in actual])
        pts,adj,areas = regions.extract(cells,domain,38)
        other,links,values = fast.extract(actual,domain,38)
        self.assertEqual(list(adj.items()),list(links.items()))
        np.testing.assert_array_equal(pts,other)
        np.testing.assert_array_equal(areas,values)
        params = pts,adj,3000,2000,38,unit,areas/unit**2,regions.ALIGNED,(1170,570),domain
        np.testing.assert_array_equal(regions.optimize(*params),fast.optimize(*params))


if __name__ == "__main__":
    unittest.main()
