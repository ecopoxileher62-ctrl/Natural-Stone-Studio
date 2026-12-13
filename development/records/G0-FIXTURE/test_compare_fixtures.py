import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from shapely.geometry import LineString, box

from compare_fixtures import compare_fixture, read_fixtures


def fixture(style='STYLE_DENSE'):
    polygon = box(0, 0, 10, 10).wkb_hex
    seam = LineString([(0, 0), (0, 10)]).wkb_hex
    uses = [{'seam_id': 'B1', 'stone_id': 'G1', 'direction': 1}]
    return {
        'style': style, 'seed': 1022, 'image_sha256': 'a' * 64, 'digest': 'old',
        'errors': [], 'flags': {}, 'stones': {'G1': polygon},
        'topology': {'boundary_geometry': polygon, 'inferred': True,
                     'stone_uses': {'G1': uses}, 'seams': {'B1': {'geometry': seam, 'uses': uses}}},
    }


class FixtureComparisonTests(unittest.TestCase):
    def setUp(self):
        self.reference = fixture()
        self.candidate = copy.deepcopy(self.reference)

    def compare(self):
        return compare_fixture(self.reference, self.candidate)

    def test_small_delta_and_changed_digest_pass(self):
        self.candidate['digest'] = 'new'
        self.candidate['stones']['G1'] = box(0, 0, 10.000002, 10).wkb_hex
        result = self.compare()
        self.assertEqual(result['issues'], [])
        self.assertFalse(result['wkb_digest_equal'])

    def test_substituted_stone_id_fails_at_same_count(self):
        self.candidate['stones']['G2'] = self.candidate['stones'].pop('G1')
        self.assertIn("stones: missing=['G1'], extra=['G2']", self.compare()['issues'])

    def test_missing_seam_fails(self):
        self.candidate['topology']['seams'].clear()
        self.assertTrue(any("seams: missing=['B1']" in issue for issue in self.compare()['issues']))

    def test_seam_use_direction_change_fails(self):
        self.candidate['topology']['seams']['B1']['uses'][0]['direction'] = -1
        self.assertIn('B1: seam attributes or uses changed', self.compare()['issues'])

    def test_delta_above_tolerance_fails_before_rounding(self):
        self.candidate['stones']['G1'] = box(0, 0, 10.0000101, 10).wkb_hex
        self.assertTrue(any('exceeds' in issue for issue in self.compare()['issues']))

    def test_invalid_geometry_fails(self):
        self.candidate['stones']['G1'] = '00'
        self.assertTrue(any(issue.startswith('G1:') for issue in self.compare()['issues']))

    def test_reference_identity_change_fails(self):
        self.candidate['image_sha256'] = 'b' * 64
        self.assertIn('image_sha256 changed', self.compare()['issues'])

    def test_missing_and_duplicate_styles_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'fixture.jsonl'
            raw = json.dumps(self.reference) + '\n'
            for text, message in ((raw, 'expected'), (raw + raw, 'duplicate')):
                with self.subTest(message=message):
                    path.write_text(text, encoding='utf-8')
                    with self.assertRaisesRegex(ValueError, message):
                        read_fixtures(path)

    def test_cli_exit_codes_for_difference_and_missing_style(self):
        comparator = Path(__file__).with_name('compare_fixtures.py')
        second = fixture('STYLE_LARGE')
        self.candidate['seed'] += 1
        with tempfile.TemporaryDirectory() as tmp:
            reference, candidate = (Path(tmp) / name for name in ('a.jsonl', 'b.jsonl'))
            reference.write_text('\n'.join(map(json.dumps, (self.reference, second))), encoding='utf-8')
            for rows, expected in (((self.candidate, second), 1), ((self.candidate,), 2)):
                with self.subTest(exit=expected):
                    candidate.write_text('\n'.join(map(json.dumps, rows)), encoding='utf-8')
                    result = subprocess.run([sys.executable, str(comparator), str(reference), str(candidate)],
                                            capture_output=True, timeout=10)
                    self.assertEqual(result.returncode, expected, result.stderr)
