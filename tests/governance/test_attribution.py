import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('attribution',ROOT/'tools/verify_attribution.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

class AttributionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.r=Path(self.tmp.name);self.p='development/updates/test.json'
        (self.r/self.p).parent.mkdir(parents=True)
        self.data=dict(author_name='ChatGPT Work',endpoint='Work',session_id='test-session',task='TEST',branch='test',summary='test',issue=15,base_sha='a'*40,timestamp='2026-12-12T23:00:00+08:00',files=['a.py',self.p],validation=['NOT VERIFIED: no runtime'])
    def run_check(self,changes=None):
        (self.r/self.p).write_text(json.dumps(self.data))
        return a.check(self.r,changes or [('M','a.py'),('A',self.p)])
    def test_named(self):self.assertIn('PASS',self.run_check())
    def test_missing_name(self):
        self.data.pop('author_name')
        with self.assertRaises(ValueError):self.run_check()
    def test_no_new_log(self):
        with self.assertRaises(ValueError):self.run_check([('M','a.py')])
    def test_old_log_edited(self):
        with self.assertRaises(ValueError):self.run_check([('M',self.p)])
    def test_uncovered_file(self):
        self.data['files']=[self.p]
        with self.assertRaises(ValueError):self.run_check()
    def test_timezone_required(self):
        self.data['timestamp']='2026-12-12T23:00:00'
        with self.assertRaises(ValueError):self.run_check()

    def test_alias_keys_accepted(self):
        self.data.pop('author_name');self.data['actor']='ChatGPT'
        self.data.pop('session_id');self.data['session_instance']='instance-1'
        self.data['issue']='#28'
        self.assertIn('PASS',self.run_check())

    def test_placeholder_alias_rejected(self):
        self.data.pop('author_name');self.data['actor']='AI'
        with self.assertRaises(ValueError):self.run_check()
