"""Independent regression checks on committed CAD. No candidate search."""
import json
import unittest

import ezdxf
from shapely.geometry import LineString, Point
from shapely import union_all

from check_neighbours import LABEL, LAYER, REFERENCE, closed, digest, load_cases
from dxf_output_gate import _entity_lines
from resolve_p05 import ROOT, GRADER, decode, measured

OUT = ROOT/'machining-neighbours'


class FrozenPairs(unittest.TestCase):
    def test_legacy_registration(self):
        for report in json.loads((OUT/'readback.json').read_bytes()):
            _, _, hashes = load_cases(report['style'], OUT)
            self.assertEqual(hashes, report['hashes'])
        _, original, _ = load_cases('A',OUT,initial=True)
        failure = json.loads((OUT/'P09.json').read_bytes())['failure']
        self.assertTrue(decode(failure['full']).equals(decode(failure['local'])))
        self.assertEqual([measured(decode(failure[k]),GRADER)['effective_edges']
                          for k in ['local','full']], [8,9])
        self.assertEqual(len(original['P09'][0]),5)

    def test_pairs_and_missing_seam(self):
        for report in json.loads((OUT/'readback.json').read_bytes()):
            pair = report['neighbours']
            path = OUT/pair['file']
            self.assertEqual(digest(path),pair['hashes'])
            entities = ezdxf.readfile(path).modelspace()
            lines = [LineString(_entity_lines(e)) for e in entities if e.dxf.layer==REFERENCE]
            extras = [LineString(_entity_lines(e)) for e in entities if e.dxf.layer==LAYER]
            labels = [(e.dxf.text,Point(e.dxf.align_point.x,e.dxf.align_point.y))
                      for e in entities if e.dxf.layer==LABEL]
            self.assertCountEqual([name for name,_ in labels],pair['pair_measurements'])
            self.assertEqual(len(closed(union_all(lines),2)),2)
            faces = closed(union_all(lines+extras),pair['labels'])
            for name,point in labels:
                f, = [f for f in faces if f.contains(point)]
                self.assertTrue(f.equals(decode(report['pieces'][name]['wkb'])))
                self.assertFalse(measured(f,GRADER)['hard_failures'])
            with self.assertRaises(AssertionError):
                closed(union_all(lines+extras[1:]),pair['labels'])

    def test_p05_and_diagnostic_flags(self):
        data = json.loads((OUT/'ring-start.json').read_bytes())
        self.assertEqual(len(data['results']),31)
        for i in range(1,7):
            self.assertTrue(data['results'][f'P05-{i:02}']['within_gate_for_every_start'])
        self.assertCountEqual(data['outside_gate'],['P41-03','P49-01','P49-02','P35-01'])


if __name__=='__main__':
    unittest.main()
