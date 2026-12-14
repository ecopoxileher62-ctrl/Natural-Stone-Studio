"""Geometry counterexamples for the diagnostic boundary kernel."""
import unittest
from shapely.geometry import LineString, box
from prototype import reconstruct


class ReconstructionTests(unittest.TestCase):
    def setUp(self):
        self.domain = box(0,0,10,10)
        boundary = [(0,0),(5,0),(10,0),(10,10),(5,10),(0,10),(0,0)]
        self.lines = [LineString([a,b]) for a,b in zip(boundary,boundary[1:])]
        self.lines.append(LineString([(5,0),(5,10)]))

    def test_partition_and_orientation(self):
        for lines in (self.lines,[LineString(list(p.coords)[::-1]) for p in self.lines]):
            faces, errors = reconstruct(lines,self.domain,2)
            self.assertFalse(any(errors.values()),errors)
            self.assertEqual(sum(p.area for p in faces),100)

    def test_open_seam(self):
        lines = [self.domain.boundary,LineString([(5,0),(5,9)])]
        _, errors = reconstruct(lines,self.domain,2)
        self.assertTrue(errors['line_fragments'])
        self.assertTrue(errors['face_count'])

    def test_overlap(self):
        _, errors = reconstruct([box(0,0,6,10).boundary,box(4,0,10,10).boundary],self.domain,2)
        self.assertTrue(errors['overlap'])

    def test_missing_coverage(self):
        _, errors = reconstruct([box(0,0,5,10).boundary],self.domain,1)
        self.assertTrue(errors['coverage'])

    def test_intruding_hole(self):
        domain = box(0,0,10,10).difference(box(4,4,6,6))
        _, errors = reconstruct([box(0,0,10,10).boundary],domain,1)
        self.assertTrue(any(errors.values()))


if __name__ == '__main__':
    unittest.main()
