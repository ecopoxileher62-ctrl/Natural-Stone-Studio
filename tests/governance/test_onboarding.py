import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from session_start import select_actions
from verify_recovery import verify

class OnboardingTests(unittest.TestCase):
    def test_task_selection_uses_current_gate(self):
        actions=[dict(id='future',gate='G1',status='OPEN',priority=1),
                 dict(id='now',gate='G0',status='OPEN',priority=2)]
        self.assertEqual([a['id'] for a in select_actions(actions,'G0')],['now'])
        self.assertEqual([a['id'] for a in select_actions(actions,'G1')],['future'])
    def test_blocked_and_owned_tasks_are_not_suggested(self):
        actions=[dict(id=s,gate='G0',status=s,priority=1) for s in ('BLOCKED','IN PROGRESS','REVIEW','DONE')]
        self.assertEqual(select_actions(actions,'G0'),[])
    def test_recovered_artifact_identity(self):
        data=verify(ROOT)
        self.assertEqual(data['source_manifest_matched'],223)
        self.assertEqual(data['wheel_package_files_matched'],64)
    def test_corrupt_artifact_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)/'recovery/0.8.6';folder.mkdir(parents=True)
            (folder/'NSS-0.8.6-dev-reference-routing-fix.zip').write_bytes(b'wrong bytes')
            with self.assertRaises(ValueError):verify(Path(temp))
    def test_extraction_refuses_existing_workspace(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);(p/'keep.txt').write_text('preserve')
            with self.assertRaises(ValueError):verify(ROOT,p)
            self.assertEqual((p/'keep.txt').read_text(),'preserve')
    def test_prompt_has_no_frozen_gate_or_version(self):
        prompt=(ROOT/'docs/UNIVERSAL-START-PROMPT.md').read_text(encoding='utf-8')
        self.assertNotIn('0.8.6',prompt)
        self.assertNotIn('G0',prompt)
        self.assertIn('START-HERE.md',prompt)
