import tempfile
import unittest
from pathlib import Path
from shapely.geometry import box,LineString
import ezdxf
from regions import load_boundary,polygon,readback
from fixtures import write

class RegionTests(unittest.TestCase):
    def test_open_ring_and_bowtie(self):
        for points in [[(0,0),(5,0),(5,5),(0,5)],[(0,0),(5,5),(5,0),(0,5),(0,0)]]:
            with self.assertRaises(ValueError):
                polygon(dict(type='Polygon',coordinates=[points]))

    def test_dxf_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'trial.dxf'
            for units,closed,bulge in [(1,True,0),(4,False,0),(4,True,.3)]:
                doc=ezdxf.new('R2018')
                doc.units=units
                doc.modelspace().add_lwpolyline([(0,0,0),(10,0,bulge),(5,8,0)],format='xyb',close=closed)
                doc.saveas(p)
                with self.assertRaises(ValueError):load_boundary(p)

    def test_hole_and_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'inputs'
            write(src)
            p=load_boundary(src/'C.dxf')
        self.assertEqual(len(p.interiors),1)
        self.assertEqual(p.area,6560000)
        self.assertEqual(p.bounds[:2],(19324.125,-8730.25))

    def test_unjoined_contact(self):
        frame=LineString([(0,0),(10,0),(10,10),(0,10),(0,0)])
        seam=LineString([(5,0),(5,10)])
        self.assertEqual(readback([frame,seam],box(0,0,10,10),(0,0),2)['cad_faces'],2)
        for bad in [[frame,seam,seam],[frame,LineString([(5,0),(5,9.999999)])],[frame]]:
            with self.assertRaises(ValueError):readback(bad,box(0,0,10,10),(0,0),2)

    def test_invalid_hole(self):
        with self.assertRaises(ValueError):
            polygon(dict(type='Polygon',coordinates=[list(box(0,0,5,5).exterior.coords),
                list(box(4,4,6,6).exterior.coords)]))

if __name__=='__main__':unittest.main()
