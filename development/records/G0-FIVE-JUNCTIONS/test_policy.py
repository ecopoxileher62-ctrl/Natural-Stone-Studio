"""Junction counterexamples and rotation/scale invariance."""
import unittest
from shapely.geometry import LineString
from shapely.affinity import rotate,scale
from junctions import audit

def lines(*pairs):return [LineString(x) for x in pairs]

class JunctionTests(unittest.TestCase):
    def test_interior_crossing(self):
        paths=lines([(-1,0),(1,0)],[(0,-1),(0,1)])
        self.assertTrue(audit(paths,1)['intersections'])
    def test_node(self):
        paths=lines(*[[(0,0),p] for p in [(1,0),(-1,0),(0,1),(0,-1)]])
        self.assertEqual(len(audit(paths,1)['four']),1)
        self.assertTrue(audit(paths[:-1],1)['ok'])
    def test_near(self):
        for distance in (.18,.39,.55):
            a=(0,0); b=(distance,0)
            paths=lines([a,b],[a,(-1,1)],[a,(-1,-1)],[b,(distance+1,1)],[b,(distance+1,-1)])
            for k in (1,400):
                sample=[rotate(scale(l,k,k,origin=(0,0)),37,origin=(0,0)) for l in paths]
                self.assertEqual(audit(sample,k)['ok'],distance>.45)
    def test_overlap(self):
        self.assertFalse(audit(lines([(0,0),(2,0)],[(1,0),(3,0)]),1)['ok'])
    def test_short_nonparallel(self):
        a=(0,0);b=(.22,0)
        paths=lines([a,b],[a,(-1,0)],[a,(0,1)],[b,(1,1)],[b,(1,-1)])
        self.assertTrue(audit(paths,1)['near'])
    def test_crossing_inside_curve(self):
        paths=lines([(0,0),(3,0),(2,1),(1,-1)])
        self.assertFalse(audit(paths,1)['ok'])
