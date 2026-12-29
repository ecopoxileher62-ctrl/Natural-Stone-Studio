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


def test_room_trace_accounts_for_all_shared_arcs():
    import curve_trial  # Install frozen imports before loading planar_joint.
    from reference_arc_layout import score_layout
    points = np.array([(x*1000., y*1000.) for y in range(3) for x in range(3)])
    adj = {}
    for i in (0,1,3,4):
        ring = [i,i+1,i+4,i+3,i]
        for a,b in zip(ring,ring[1:]):
            adj.setdefault(tuple(sorted((a,b))), []).append(i-i//3)
    for style in "ABDE":
        trace = {}
        score_layout(points, adj, np.ones(4), trace=trace, style=style, measure_room=True)
        assert len(trace["curves"]) + len(trace["rejected"]) == 4
        assert trace["room"].shape == (4,)
        assert np.all((trace["room"] >= 0) & (trace["room"] <= 4))
        assert not set(trace["curves"]).intersection(trace["rejected"])


def test_saturated_rings_block_area_transfers(monkeypatch):
    import reference_arc_layout
    def saturated(points, adj, target, *, style, trace, measure_room):
        assert style == "D" and measure_room
        trace.update(room=np.zeros(len(target)), rejected={})
        return 0,0,0
    monkeypatch.setattr(reference_arc_layout, "score_layout", saturated)
    sites = np.array([(x,y) for y in range(2) for x in range(9)],float)
    adj = {}
    for i in range(8):
        ring = [i,i+1,i+10,i+9,i]
        for a,b in zip(ring,ring[1:]):
            adj.setdefault(tuple(sorted((a,b))), []).append(i)
    ref = dict(median_adjacent_ratio=1.8, small_pair_fraction=.02)
    target = np.linspace(.65,1.35,8)
    assert not np.array_equal(distribute_neighbors(target, adj, ref, sites=sites),target)
    np.testing.assert_array_equal(distribute_neighbors(target, adj, ref, sites=sites, arc_style="D"),target)


def test_feedback_is_not_reused_after_count_changes():
    plan = dict(stock_mm=[1800,1200], piece_count=55)
    stats = dict(count=55, error=.2, gap=5, board_room=[1]*55, board_area=[1.]*55)
    assert propose(plan,stats,55,"standard",0)["board_feedback"][0] == stats["board_room"]
    assert "board_feedback" not in propose(plan,stats,55,"standard",56)
