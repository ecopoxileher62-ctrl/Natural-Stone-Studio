"""Negative controls against actual locked geometry, without resynthesis."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from tools.audit_field_topology import audit

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT/'development/records/AB-VISUAL-RESTORE/a-field/locked'


class TopologyTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SAMPLES/'43/geometry.json').read_bytes())

    def test_five_archived_networks(self):
        for seed in range(43, 48):
            with self.subTest(seed=seed):
                result = audit(json.loads((SAMPLES/str(seed)/'geometry.json').read_bytes()))
                self.assertEqual(result['faces'], 38)
                self.assertEqual(result['delta_mm2'], 0)

    def test_corruptions(self):
        for kind in ('endpoint', 'duplicate', 'missing', 'owner', 'area', 'nan'):
            with self.subTest(kind=kind):
                data = deepcopy(self.data)
                edge = data['edges'][0]
                if kind == 'endpoint':
                    edge['points'][0][0] += 1
                elif kind == 'duplicate':
                    data['edges'].append(deepcopy(edge))
                elif kind == 'missing':
                    data['edges'].pop(0)
                elif kind == 'owner':
                    edge['owners'] = [0, 0]
                elif kind == 'area':
                    data['width'] += 1
                else:
                    edge['points'][1][0] = float('nan')
                with self.assertRaises(ValueError):
                    audit(data)


if __name__ == '__main__':
    unittest.main()
