import numpy as np
from reference_partition import distribute_neighbors
from layout_mix import propose


def test_field_permutation_preserves_profile_anchor_and_topology():
    sites = np.array([(x, y) for y in range(4) for x in range(4)], float)
    adj = {}
    for k in range(9):
        i = k + k//3
        ring = [i, i+1, i+5, i+4, i]
        for a,b in zip(ring, ring[1:]):
            adj.setdefault(tuple(sorted((a,b))), []).append(k)
    target = np.array([.65,.71,.75,.8,.92,1.,1.1,1.3,1.6])
    ref = dict(median_adjacent_ratio=1.8, small_pair_fraction=.02)
    before = target.copy()
    result = distribute_neighbors(target, adj, ref, sites=sites)
    assert not np.array_equal(result, before)
    np.testing.assert_array_equal(target, before)
    np.testing.assert_array_equal(np.sort(result), before)
    assert result.argmax() == before.argmax()
    shifted = distribute_neighbors(target, adj, ref, sites=sites*1200+30000)
    np.testing.assert_array_equal(shifted, result)


def test_field_objective_does_not_change_small_case_or_scale():
    plan = dict(stock_mm=[1800,1200],piece_count=144)
    stats = dict(count=144,error=.14,gap=16.)
    trial = propose(plan,stats,144,"standard",0)
    assert trial["field_mix"] and trial["piece_count"] == 144
    assert propose(plan,dict(stats,count=20),20,"standard",0) is None
    assert not propose(plan,stats,144,"large",0).get("field_mix")
