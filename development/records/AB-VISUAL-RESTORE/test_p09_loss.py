"""Read-only tests against the fixed P09 loss and stock DXFs."""
from copy import deepcopy
import json
import unittest

from shapely import from_wkb

from check_neighbours import digest
from export_p09 import PAIR,CUTS,DEST,verify
from export_p09_loss import PROOF,verify_proof
from p09_stock_loss import HERE, FIXTURE, usable, evaluate, source_parts


def load(name):
    return json.loads((HERE/name).read_bytes())


class StockRegression(unittest.TestCase):
    def test_inputs_and_limit(self):
        self.assertEqual(usable(*FIXTURE),[1170.,570.])
        for bad in (-1,300,float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                usable(0,bad)
        old=source_parts()['P09-R05']
        limit=evaluate(old,0.,0.)['max_combined_per_side_mm']
        self.assertAlmostEqual(limit,1.17864,places=5)
        self.assertTrue(evaluate(old,.678,.5)['continuous_fit'])
        self.assertFalse(evaluate(old,.679,.5)['continuous_fit'])

    def test_shapes_and_inverse_registration(self):
        data=load('verified.json')
        self.assertIsNone(data['actual_vendor_inputs'])
        self.assertFalse(data['published_for_construction'])
        self.assertEqual(data['placement_hash'],digest(HERE/PROOF))
        parts={k:from_wkb(m['wkb']) for k,m in data['measured'].items() if k.startswith('P09-')}
        self.assertEqual(verify_proof(parts,HERE,data['placement']),data['readback'])
        tr=deepcopy(data['placement'])
        tr['P09-R05']['translation_mm'][0]+=1
        with self.assertRaises(AssertionError):
            verify_proof(parts,HERE,tr)
        self.assertEqual(len(parts),5)
        self.assertTrue(all(evaluate(p,*FIXTURE)['continuous_fit'] for p in parts.values()))
        p=parts['P09-R05']
        self.assertFalse(evaluate(p,*FIXTURE)['manifest_fit'])
        self.assertTrue(evaluate(p,5,10.999)['continuous_fit'])
        self.assertFalse(evaluate(p,5,11.001)['continuous_fit'])
        self.assertEqual(data['fixture_only']['blocked'],['P05-02'])

    def test_fixed_pair(self):
        data=load('verified.json')
        original=json.loads((DEST/'verified.json').read_bytes())
        for name in (PAIR,CUTS):
            self.assertEqual(digest(HERE/name),data['hashes'][name])
            self.assertEqual(digest(DEST/name),original['hashes'][name])
        actual=verify(HERE,cycles=False,candidate=load('curved.json')['selected'])
        self.assertEqual(actual['owners'],original['owners'])
        self.assertEqual(actual['paired_labels'],11)
        self.assertEqual(actual['whole_faces'],132)
        self.assertEqual(actual['new'],data['new'])
        self.assertLess(actual['new']['longest_run_mm']['5'],original['new']['longest_run_mm']['5'])


if __name__=='__main__':
    unittest.main()
