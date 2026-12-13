"""Compare archived output structure to the corresponding current original profile."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from shapely import from_wkb

from audit import HERE, ROOT, write


def quantiles(values):
    return [float(x) for x in np.quantile(values,(.10,.50,.90))]


def audit(style):
    from natural_stone_studio.core.morphology import measure_stone_morphology
    from natural_stone_studio.core.reference_learning import _orientation_histogram
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions

    edge = ROOT/'development/records/G0-EDGE/120'
    layout = json.loads((edge/f'{style}-120m2-geometry.json').read_bytes())
    ref = json.loads((ROOT/'development/records/G0-REF-PROBE/result.json').read_bytes())
    profile = next(row['profile'] for row in ref if row['requested_mode']=='auto' and row['profile']['style_id']==style)
    lock = json.loads((ROOT/'governance/BASELINE-IDENTITIES.json').read_bytes())
    original = next(row for row in lock['images'] if row['style_id']==style)
    digest = sha256((ROOT/original['repository_path']).read_bytes()).hexdigest()
    assert digest == original['sha256'] == profile['source_sha256']
    boundary = from_wkb(bytes.fromhex(layout['boundary_wkb']))
    stones = {key:from_wkb(bytes.fromhex(value)) for key,value in layout['stones'].items()}
    epsilon = profile['segmentation']['contour_approx_epsilon_perimeter']
    measured = [measure_stone_morphology(key,poly,boundary.area,simplify_ratio=epsilon) for key,poly in stones.items()]
    features = profile['feature_distributions']
    comparison = {key:{'reference':quantiles(features[key]),'archived':quantiles([row.feature(key) for row in measured])}
                  for key in ('aspect_ratio','solidity','compactness','corner_count','minimum_corner_angle_deg')}
    topology = build_shared_seam_topology(boundary,stones)
    neighbors = {key:set() for key in stones}
    for seam in topology.seams.values():
        if not seam.is_boundary and len(seam.uses)==2:
            a,b = (use.stone_id for use in seam.uses)
            neighbors[a].add(b)
            neighbors[b].add(a)
    bins = Counter(min(8,len(group)) for group in neighbors.values())
    output = {'style':style,'current_original_sha256':digest,'formal_area_m2':boundary.area/1e6,
              'quantile_order':['p10','p50','p90'],'outline_distribution':comparison,
              'stone_area_over_mean':{'reference':quantiles([x/np.mean(features['area_fraction']) for x in features['area_fraction']]),
                                      'archived':quantiles([x.area/(boundary.area/len(stones)) for x in stones.values()])},
              'orientation_histograms':{'reference':profile['edge_orientation_histogram_12'],
                                       'archived':_orientation_histogram(list(stones.values()))},
              'neighbor_degree_histograms_0_to_8_plus':{'reference':profile['neighbor_degree_histogram'],
                                                       'archived':[bins[i]/len(stones) for i in range(9)]},
              'archived_closure_errors':list(validate_closed_regions(boundary,stones,topology)),
              'visual_approval':False}
    write(f'{style}-style-probe.json',output)
    print(style,comparison['corner_count'],output['stone_area_over_mean'])


if __name__=='__main__':
    sys.path.insert(0,sys.argv[1])
    audit(sys.argv[2])
