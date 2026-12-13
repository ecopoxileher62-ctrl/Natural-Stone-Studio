from pathlib import Path
from types import SimpleNamespace
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'G0-EDGE/scripts'))
from sample_contract import grade_areas, parse_run_args


class SampleContractTests(unittest.TestCase):
    def test_default_is_exactly_120_square_metres(self):
        args = parse_run_args(['candidate', 'repo', 'A', 'out'])
        self.assertEqual(args.dimensions_mm, (12_000, 10_000))
        self.assertEqual(args.output, Path('out'))

    def test_legacy_square_is_explicit(self):
        args = parse_run_args(['candidate', 'repo', 'B', '12000', 'out'])
        self.assertEqual(args.dimensions_mm, (12_000, 12_000))

    def test_custom_rectangle(self):
        args = parse_run_args(['candidate', 'repo', 'B', 'out', '--dimensions-mm', '3000', '2000'])
        self.assertEqual(args.dimensions_mm, (3000, 2000))

    def test_missing_domain_area_is_not_renormalized_and_invalid_grade_is_excluded(self):
        boundary = SimpleNamespace(area=100)
        stones = {key: SimpleNamespace(area=area) for key, area in [('large', 35), ('bad', 42), ('small', 13)]}
        provisional = {'large': ('P', True), 'bad': ('M', False), 'small': ('S', True)}

        def classify(key, _):
            grade, valid = provisional[key]
            return SimpleNamespace(grade=SimpleNamespace(value=grade), valid=valid,
                                   reasons=[] if valid else ['ASPECT_RATIO_TOO_HIGH'])

        result = grade_areas(boundary, stones, classify)
        self.assertEqual(result['area_ratio'], {'P': .35, 'M': 0, 'S': .13})
        self.assertEqual(result['area_ratio_unqualified'], .42)
        self.assertEqual(result['unqualified_stone_reasons'], {'bad': ['ASPECT_RATIO_TOO_HIGH']})
