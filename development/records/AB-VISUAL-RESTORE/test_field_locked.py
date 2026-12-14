"""Offline integrity, negative controls and release boundaries. No resynthesis."""
from copy import deepcopy
from unittest import TestCase
from field_locked import LOCK,verify,json,bootstrap

LOCKED=bootstrap()
from field_pipeline import compare,fingerprint


class LockTests(TestCase):
    def test_reject_drift(self):
        for filename in ['field_generator.py','a-field/style.json','a-field/locked/45/network.dxf']:
            changed=deepcopy(LOCKED)
            key=next(k for k in changed['files'] if k.endswith('/'+filename))
            changed['files'][key]='0'*64
            with self.assertRaisesRegex(RuntimeError,'Content drift'):
                verify(changed)
        wrong=deepcopy(LOCKED)
        wrong['packages']['numpy']='0'
        with self.assertRaisesRegex(RuntimeError,'Dependency drift'):
            verify(wrong)

    def test_reject_warp(self):
        orig=json.loads((LOCK.parent/'joint/43/geometry.json').read_bytes())
        altered=deepcopy(orig)
        e=next(e for e in altered['edges'] if len(e['points'])>3)
        e['points'][2][0]+=1
        with self.assertRaisesRegex(ValueError,'profile changed'):compare(orig,altered)
        e['owners'].reverse()
        self.assertNotEqual(fingerprint(orig),fingerprint(altered))

    def test_registered_networks(self):
        seen=set()
        replay=json.loads((LOCK.parent/'locked/replay.json').read_bytes())
        self.assertEqual(len(replay),len(LOCKED['cases']))
        for spec,record in zip(LOCKED['cases'],replay):
            seed=spec['params'][-1]
            folder=LOCK.parent/'locked'/str(seed)
            a=json.loads((folder/'audit.json').read_bytes())
            log=json.loads((folder/'result.json').read_bytes())
            b=json.loads((folder/'geometry.json').read_bytes())
            self.assertEqual(record['seed'],seed)
            self.assertEqual(record['base_edges'],spec['base_edges'])
            self.assertEqual(record['output_edges'],spec['output_edges'])
            self.assertEqual(fingerprint(b),spec['output_edges'])
            self.assertFalse(a['visual_accepted'] or a['construction_released'])
            self.assertLess(a['comparison']['max_normalized_shape_error'],1e-6)
            self.assertLessEqual(log['max_shift_mm'],42)
            self.assertFalse(a['failures'] or a['net_blocked'])
            self.assertEqual(a['faces'],38)
            self.assertEqual(a['delta_mm2'],0.)
            self.assertLess(abs(a['duplicate_mm']),1e-6)
            self.assertLess(len(log['after']['cluster_ids']),len(log['before']['cluster_ids']))
            self.assertIn('GRADE_AREA_RATIO_OUTSIDE_ACCEPTANCE',log['after']['warnings'])
            seen.add(fingerprint(b))
        self.assertEqual(len(seen),5)
