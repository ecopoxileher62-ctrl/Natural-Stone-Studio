import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
spec = importlib.util.spec_from_file_location('session_start', ROOT / 'tools/session_start.py')
startup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(startup)


class StartupLogTests(unittest.TestCase):
    """Startup must never abort because one signed log deviates from the schema."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.dir = self.root / 'development/updates'
        self.dir.mkdir(parents=True)

    def write(self, name, payload):
        (self.dir / name).write_text(payload, encoding='utf-8')

    def test_alias_keys_are_accepted(self):
        self.write('a.json', json.dumps({
            'actor': 'ChatGPT', 'endpoint': 'ChatGPT GitHub connector',
            'session_instance': 'not exposed', 'task': 'UX-SCOPE',
            'timestamp': '2026-12-13T00:50:00+08:00'}))
        entries, malformed = startup.read_update_logs(self.root)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]['author_name'], 'ChatGPT')
        self.assertEqual(entries[0]['session_id'], 'not exposed')
        self.assertEqual(malformed, [])

    def test_unreadable_log_is_reported_not_fatal(self):
        self.write('broken.json', '{not json')
        entries, malformed = startup.read_update_logs(self.root)
        self.assertEqual(entries, [])
        self.assertEqual(len(malformed), 1)
        self.assertIn('broken.json', malformed[0]['path'])

    def test_incomplete_log_is_reported(self):
        self.write('partial.json', json.dumps({'author_name': 'WorkBuddy'}))
        entries, malformed = startup.read_update_logs(self.root)
        self.assertEqual(entries, [])
        self.assertEqual(len(malformed), 1)
        self.assertIn('missing fields', malformed[0]['reason'])


if __name__ == '__main__':
    unittest.main()
