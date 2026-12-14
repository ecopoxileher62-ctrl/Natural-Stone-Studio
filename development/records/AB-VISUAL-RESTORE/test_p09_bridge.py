"""Read-only checks on the archived visual trial."""
import unittest
import json
import re
from base64 import b64decode
from math import dist
from p09_bridge import OUT,ROOT
from p09_tangent_flow import run_sample


class BridgeTrial(unittest.TestCase):
    def test_dxf(self):
        run_sample()
        data=json.loads((OUT/'verified.json').read_bytes())
        self.assertFalse(data['visual_accepted'] or data['released'])
        self.assertEqual(data['fixture_only']['blocked'],['P05-02'])
        self.assertEqual(len(data['readback']),5)
        row=json.loads((OUT/'joined.json').read_bytes())
        self.assertFalse(row['errors'])
        x,y,z=row['nodes']
        self.assertGreater(min(dist(x,y),dist(y,z)),200)
        for m in row['checks']:
            self.assertTrue(5<=m['effective_edges']<=8 and 5<=m['circular_edges']<=8)
            self.assertFalse(m['hard_failures'])

    def test_reference_and_cad(self):
        html=(OUT/'compare.html').read_text(encoding='utf-8')
        refs=re.findall('base64,([a-zA-Z0-9+/=]+)',html)
        files=[ROOT.parents[2]/'references/originals/A/REF-A-original.webp',
               *[OUT/n for n in ('sample.png','fan.png','frozen.png','detail.png')]]
        self.assertEqual(len(refs),len(files))
        for p,content in zip(files,refs):
            self.assertTrue(p.read_bytes()==b64decode(content),p.name)


if __name__=='__main__':
    unittest.main()
