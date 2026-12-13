"""Independently verify final small-board reservation checkpoints."""

import json
from pathlib import Path
import sys

from shapely import from_wkb

from allocate import RETILE, area_deviation, area_shares, check_full
from followup import load, write


def verify(out):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions

    classifier = GradeClassifier()
    check_args = ((PavingEngine, EngineInput), build_shared_seam_topology, validate_closed_regions)
    cases = {'A': ('A-extra-small-geometry.json', 'A-edge-wide-geometry.json'),
             'B': ('B-next-noded-geometry.json', 'B-edge-geometry.json')}
    result = {}
    for style, (before, after) in cases.items():
        reference = load(RETILE / before)
        candidate = load(out / after)
        boundary = from_wkb(bytes.fromhex(candidate['boundary_wkb']))
        assert candidate['boundary_wkb'] == reference['boundary_wkb']
        protected = []
        for key, raw in reference['stones'].items():
            grade = classifier.classify(key, from_wkb(bytes.fromhex(raw)))
            if grade.valid and grade.grade.value == 'S':
                assert candidate['stones'][key] == raw
                protected.append(key)
        stones = {key: from_wkb(bytes.fromhex(raw)) for key,raw in candidate['stones'].items()}
        topology, quality = check_full(boundary, stones, *check_args)
        shares = area_shares(stones, classifier, boundary.area)
        assert quality['engine_accepted'] and not quality['closed_errors'] and not quality['four_way_nodes_mm']
        assert area_deviation(shares) <= 1e-10
        groups = {}
        for key, stone in stones.items():
            grade = classifier.classify(key, stone)
            groups[key] = grade.grade.value
        recorded = {}
        for center in quality['small_cluster_violations']:
            ids = {use.stone_id for seam in topology.seams.values()
                   if center in {use.stone_id for use in seam.uses} for use in seam.uses} - {center}
            recorded[center] = {key: groups[key] for key in sorted(ids)}
        result[style] = {'fixture': after, 'area_shares': shares, 'quality': quality,
                         'cluster_neighborhoods': recorded, 'preserved_small_stone_ids': sorted(protected),
                         'passed_geometry_and_areas': True,
                         'passed_spacing': not quality['small_cluster_violations']}
    return result


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    root = Path(__file__).resolve().parent
    result = verify(root)
    write(root / 'verification.json', result)
    print(json.dumps(result, indent=2))
