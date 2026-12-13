"""Recheck saved final small samples and prove B small-board identity."""

import json
from pathlib import Path
import sys

from shapely import from_wkb

from replay import ROOT, area_deviation, area_shares, check_full


def verify(out):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions

    inputs = {'A': 'A-extra-small-geometry.json', 'B': 'B-next-noded-geometry.json'}
    classifier = GradeClassifier()
    report = {}
    for style, name in inputs.items():
        raw = json.loads((out / name).read_text(encoding='utf-8'))
        boundary = from_wkb(bytes.fromhex(raw['boundary_wkb']))
        stones = {sid: from_wkb(bytes.fromhex(value)) for sid, value in raw['stones'].items()}
        _, quality = check_full(boundary, stones, (PavingEngine, EngineInput),
                                build_shared_seam_topology, validate_closed_regions)
        assert quality['engine_accepted'] and not quality['closed_errors'] and not quality['four_way_nodes_mm'], style
        shares = area_shares(stones, classifier, boundary.area)
        protected = []
        if style == 'B':
            old = json.loads((ROOT / 'B-area/geometry.json').read_text(encoding='utf-8'))['shaped_stones']
            for sid, value in old.items():
                grade = classifier.classify(sid, from_wkb(bytes.fromhex(value)))
                if grade.valid and grade.grade.value == 'S':
                    assert raw['stones'][sid] == value
                    protected.append(sid)
            trace = json.loads((ROOT / 'B-area/grade-trace.json').read_text(encoding='utf-8'))
            assert raw['stones']['RESTORED-S'] == trace[9]['polygon_wkb']
            protected.append('RESTORED-S')
        report[style] = {'layout': name, 'quality': quality, 'area_shares': shares,
                         'legacy_geometry_passed': True,
                         'area_grade_passed': area_deviation(shares) < 1e-10,
                         'pinned_small_boards': sorted(protected)}
    return report


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    output = Path(sys.argv[2])
    (output / 'verification.json').write_text(json.dumps(verify(output), indent=2) + '\n',
                                              encoding='utf-8', newline='\n')
