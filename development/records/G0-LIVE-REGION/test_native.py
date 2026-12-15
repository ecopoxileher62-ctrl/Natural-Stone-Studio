import unittest
import ezdxf
import numpy as np
from shapely.geometry import LineString,Point
from native import collect,outline,FINE
from curve_fixtures import fixture
from curve_trial import project

class NativeTests(unittest.TestCase):
    def test_loops(self):
        for name in ('arc','spline','bulge','hole'):
            p,_=outline(collect(fixture(name).modelspace()))
            self.assertEqual(len(p.interiors),int(name=='hole'))

    def test_closed_ellipse(self):
        d=ezdxf.new()
        d.modelspace().add_ellipse((100,400),(900,600),.7)
        p,_=outline(collect(d.modelspace()))
        self.assertTrue(p.is_valid)

    def test_rational(self):
        d=ezdxf.new()
        e=d.modelspace().add_rational_spline([(0,0),(400,800),(800,600),(1200,100),(1600,300)],
                                            [1,.7,1.25,1,1],degree=3)
        reference=e.construction_tool()
        parts=collect([e])
        self.assertEqual(len(parts),2)
        for span in parts:
            params=span.samples(span.hi,span.lo,FINE)
            l=LineString([span.at(t) for t in params])
            for t in np.linspace(span.lo,span.hi,501):
                q=tuple(reference.point(t))[:2]
                np.testing.assert_allclose(span.at(t),q,atol=1e-8,rtol=0)
                self.assertLessEqual(l.distance(Point(q)),FINE)

    def test_incomplete_span(self):
        curves=collect(fixture('arc').modelspace())
        with self.assertRaises(ValueError):
            project(np.zeros((2,2)),curves,{(0,1):(0,.1,1)},np.zeros(2))

    def test_reject_invalid(self):
        for points in [[(0,0),(30,30),(30,0),(0,30)],[(0,0),(20,30),(40,0)]]:
            d=ezdxf.new()
            d.modelspace().add_lwpolyline(points,close=len(points)==4)
            with self.assertRaises(ValueError):outline(collect(d.modelspace()))
        d=ezdxf.new()
        for e in [d.modelspace().add_point((0,0)),d.modelspace().add_line((0,1,5),(2,0))]:
            with self.assertRaises(ValueError):collect([e])

if __name__=='__main__':unittest.main()
