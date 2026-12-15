"""Adversarial checks: mutate isolated copies, never repository originals."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('checker', ROOT / 'tools/verify_governance.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'repo'
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns('.git', '__pycache__'))

    def change_json(self, name, change):
        p = self.root / name
        data = json.loads(p.read_text(encoding='utf-8'))
        change(data)
        p.write_text(json.dumps(data), encoding='utf-8')

    def fails(self):
        with self.assertRaises((ValueError, OSError)):
            checker.verify(self.root)

    def test_clean(self):
        self.assertTrue(checker.verify(self.root).startswith('PASS'))

    def test_windows_crlf_checkout(self):
        # Simulate core.autocrlf=true: frozen text files are stored as LF blobs
        # but checked out with CRLF on Windows.
        for name in ('governance/BASELINE-IDENTITIES.json',
                     'docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md'):
            p = self.root / name
            data = p.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
            p.write_bytes(data)
        self.assertTrue(checker.verify(self.root).startswith('PASS'))

    def test_crlf_does_not_hide_lock_change(self):
        p = self.root / 'governance/BASELINE-IDENTITIES.json'
        data = json.loads(p.read_text(encoding='utf-8'))
        data['images'][0]['revision'] = 'tampered'
        p.write_bytes((json.dumps(data) + '\n').replace('\n', '\r\n').encode('utf-8'))
        self.fails()

    def test_original_changed(self):
        p = self.root / 'references/originals/A/REF-A-original.webp'
        data = bytearray(p.read_bytes()); data[20] ^= 1; p.write_bytes(data)
        self.fails()

    def test_manifest_relabelled(self):
        self.change_json('references/originals/MANIFEST.json', lambda d: d['images'][0].update(style_id='B'))
        self.fails()

    def test_lock_replaced_with_manifest(self):
        for name in ['references/originals/MANIFEST.json','governance/BASELINE-IDENTITIES.json']:
            self.change_json(name, lambda d: d['images'][0].update(sha256='0'*64))
        self.fails()

    def test_spec_changed(self):
        p = self.root / 'docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md'
        p.write_text(p.read_text(encoding='utf-8')+'\nchanged', encoding='utf-8')
        self.fails()

    def test_broken_entry_link(self):
        p=self.root/'START-HERE.md'
        p.write_text(p.read_text(encoding='utf-8')+'\n[Missing](absent.md)', encoding='utf-8')
        self.fails()

    def test_early_parallel_writes(self):
        self.change_json('governance/PROJECT-STATE.json', lambda d: d.update(parallel_product_writes_allowed=True))
        self.fails()

    def test_inconsistent_gate(self):
        # Always introduce a mismatch, including after the actual project advances to G2.
        state=json.loads((self.root/'governance/PROJECT-STATE.json').read_text(encoding='utf-8'))
        different=next(g for g in ('G0','G1','G2','G3','G4','G5','G6') if g!=state['active_gate'])
        self.change_json('CURRENT-VERSION.json', lambda d: d.update(active_gate=different))
        self.fails()

    def test_premature_gate_with_matching_version(self):
        # Even matching metadata cannot advance past a missing predecessor.
        def mutate(d):
            d['active_gate']='G6'
            d['gate_results']['G5']='NOT VERIFIED'
            d['gate_results']['G6']='NOT VERIFIED'
        self.change_json('governance/PROJECT-STATE.json', mutate)
        self.change_json('CURRENT-VERSION.json', lambda d: d.update(active_gate='G6'))
        self.fails()

    def test_pass_without_evidence(self):
        self.change_json('governance/PROJECT-STATE.json', lambda d: d['readiness'].update(visual='PASS'))
        self.fails()

    def test_manifest_path_escape(self):
        self.change_json('references/originals/MANIFEST.json', lambda d: d['images'][0].update(repository_path='../../x'))
        self.fails()

if __name__ == '__main__':
    unittest.main()
