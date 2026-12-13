"""Read archived P09 artifacts; no candidate search."""
import csv
import json
import unittest
from shapely import from_wkb, union_all

from check_neighbours import closed, read_overlay
from dxf_output_gate import _junction_degrees
from export_p09 import CUTS, verify
from p09_curves import DEST, context, GRID, lines_of


def saved(name):
    return json.loads((DEST/name).read_bytes())


class P09(unittest.TestCase):
    def test_registered_dxf(self):
        expected=saved('verified.json')
        actual=verify(DEST,cycles=False)
        for key in ('hashes','source','owners','paired_labels','whole_faces','new','old'):
            self.assertEqual(expected[key],actual[key])
        self.assertEqual((actual['paired_labels'],actual['whole_faces']),(11,132))
        self.assertEqual(set(actual['measured']),set(expected['measured']))
        for key,m in actual['measured'].items():
            self.assertFalse(m['hard_failures'])
            self.assertEqual(m['circular_edges'],expected['measured'][key]['circular_edges'])
            self.assertEqual(expected['measured'][key]['directed_starts'],
                             2*(len(from_wkb(m['wkb']).exterior.coords)-1))

    def test_beyond_pair_four_way(self):
        *_,fixed,rim,prior,p05,amp,background=context()
        failed=saved('rejections.json')['four_way']
        row=next(r for r in saved('search.json')['candidates'] if r['path']==failed['path'])
        lines=lines_of(row)
        whole=union_all(background+lines+fixed,grid_size=GRID)
        self.assertEqual(_junction_degrees(whole)[tuple(failed['node'])],4)
        with self.assertRaises(AssertionError):
            closed(whole,132)

    def test_table_and_no_duplicate_seams(self):
        with (DEST/'P09-pieces.csv').open(encoding='utf-8-sig') as fp:
            table=list(csv.reader(fp))[1:]
        self.assertEqual([row[0] for row in table],[f'P09-R{i:02}' for i in range(1,6)])
        self.assertAlmostEqual(sum(float(r[1]) for r in table),1.054799,places=5)
        cuts=read_overlay(DEST/CUTS)
        self.assertEqual(len(cuts),7)
        self.assertAlmostEqual(sum(s.length for s in cuts),union_all(cuts).length,places=5)
        # Losing a cut must not be accepted as the requested five-piece layout.
        parent=context()[0]
        with self.assertRaises(AssertionError):
            closed(union_all([parent.boundary,*cuts[1:]]),5)


if __name__=='__main__':
    unittest.main()
