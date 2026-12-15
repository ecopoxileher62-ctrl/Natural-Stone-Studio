"""Read-only regression checks for frozen pair geometry and count consistency."""
import json
import unittest

import ezdxf
from shapely.geometry import Polygon
from audit_fixed_rings import OUT, SRC, FIXTURES
from check_neighbours import decode, read_overlay, digest
from curve_machining import read, partition, geometry_metrics
from ring_edges import corners, count, TURN, WINDOW

VERIFIED=OUT/'verified'


def data(path):
    return json.loads(path.read_bytes())


class Rings(unittest.TestCase):
    def test_limits_and_collinear_control(self):
        self.assertEqual((TURN,WINDOW),(.15,140.))
        square=Polygon([(0,0),(400,0),(400,400),(0,400)])
        self.assertEqual(count(square),4)
        self.assertEqual(count(Polygon([(0,0),(200,0),(400,0),(400,400),(0,400)])),4)
        with self.assertRaises(ValueError):
            count(Polygon([(0,0),(400,400),(400,0),(0,400)]))

    def test_original_four(self):
        rows=data(OUT/'ring-regression.json')['rows']
        self.assertEqual([rows[k]['edges'] for k in FIXTURES],[5,8,8,8])
        original=data(SRC/'readback.json')[1]['pieces']
        failures=data(SRC/'ring-start.json')['results']
        for k in FIXTURES:
            p=decode(original[k]['wkb'])
            pts=list(p.exterior.coords)[:-1]
            for index in failures[k]['example_start_indices'].values():
                for ring in (pts,pts[::-1]):
                    candidate=Polygon(ring[index:]+ring[:index])
                    self.assertEqual(corners(p),corners(candidate))
                    self.assertTrue(p.equals(candidate))
            self.assertEqual(p.wkb_hex,original[k]['wkb'])

    def test_legacy_block_is_retained(self):
        failure=data(OUT/'preflight'/'overlay-regression.json')
        self.assertEqual(failure['failures'],{'P09-02':['OUTSIDE_5_TO_8']})
        self.assertEqual(data(VERIFIED/'overlay-regression.json')['restored_indices_A'],[4])

    def test_registered_layers(self):
        output=data(VERIFIED/'overlay-regression.json')
        self.assertFalse(output['failures'])
        self.assertEqual(sum(len(r['machined']) for r in output['reports']),31)
        for row in output['reports']:
            style=row['style']
            file=f'{style}-pair-check.dxf'
            evidence=data(VERIFIED/f'{style}-readback.json')
            self.assertEqual(digest(VERIFIED/file),evidence['candidate'])
            self.assertEqual(digest(SRC/file),evidence['source'])
            old,_,labels=read(ezdxf.readfile(SRC/file))
            ref,lines,ids=read(ezdxf.readfile(VERIFIED/file))
            cuts=read_overlay(VERIFIED/f'{style}-cuts-only.dxf')
            self.assertEqual([p.wkb for p in old],[p.wkb for p in ref])
            self.assertEqual([p.wkb for p in lines],[p.wkb for p in cuts])
            self.assertEqual(ids,labels)
            faces=partition(ref,cuts,ids)
            self.assertEqual(len(faces),12 if style=='A' else 10)
            self.assertLess(geometry_metrics(lines)['longest_run_mm']['5'],
                            evidence['old']['longest_run_mm']['5'])
            for k,m in row['machined'].items():
                self.assertFalse(m['hard_failures'])
                self.assertTrue(m['stock_fits'] and m['effective_width_mm']>=200 and m['aspect_ratio']<=2.6)
                self.assertTrue(5<=m['effective_edges']<=8 and 5<=m['circular_edges']<=8)
                if k in faces:
                    self.assertLess(faces[k].symmetric_difference(decode(m['wkb'])).area,.001)


if __name__=='__main__':
    unittest.main()
