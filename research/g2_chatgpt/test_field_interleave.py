import json
import time
from concurrent.futures import Future
import pytest
from score_cleanup import wait_scores, ScoreCleanupError


def test_stalled_first_sweep_records_inflight_and_does_not_publish(tmp_path):
    future = Future()
    future.set_running_or_notify_cancel()
    with pytest.raises(ScoreCleanupError):
        wait_scores({future}, {future: 38}, time.monotonic()+100, 0, 48, tmp_path, idle=.01)
    trace = json.loads((tmp_path/"score-stall.json").read_bytes())
    assert trace["completed"] == 48 and trace["tasks"] == {"38":"running"}
    assert trace["sweep"] == 1 and not future.done()


def test_scoring_progress_keeps_waiting_tasks(tmp_path):
    ready, pending = Future(), Future()
    ready.set_result(3)
    done,left = wait_scores({ready,pending},{ready:1,pending:2},time.monotonic()+1,1,0,tmp_path)
    assert done == {ready} and left == {pending}
    assert not (tmp_path/"score-stall.json").exists()


def test_group_motion_protects_outline_and_peak():
    import curve_trial
    from field_interleave import redistribute
    import numpy as np
    from shapely.geometry import Polygon
    sites = np.array([(x*800.,y*800.) for y in range(6) for x in range(6)])
    graph = {}
    rings = []
    for i in range(25):
        k=i+i//5
        path=[k,k+1,k+7,k+6,k]
        rings.append(path)
        for a,b in zip(path,path[1:]):
            graph.setdefault(tuple(sorted((a,b))),[]).append(i)
    initial = sites.copy()
    areas = np.full(25,640000.)
    new = redistribute(sites,graph,areas,([0]*25,areas),"D",800.,{"median_adjacent_ratio":1.63})
    fixed = {k for e,v in graph.items() if len(v)==1 for k in e} | set(rings[0])
    np.testing.assert_array_equal(new[list(fixed)],initial[list(fixed)])
    np.testing.assert_array_equal(sites,initial)
    faces = [Polygon(new[path]) for path in rings]
    assert all(p.is_valid for p in faces)
    assert sum(p.area for p in faces)==pytest.approx(16e6)
    assert not np.array_equal(new,initial)


def test_locked_network_has_no_group_candidate(monkeypatch):
    import curve_trial
    import regions
    import field_interleave
    from shapely.geometry import box
    monkeypatch.setattr(regions, "stone", lambda lines: {"face":box(0,0,1,1)})
    data = {"style":"D", "joint_selection":{"shared_seam_unresolved":[{"owners":[0,1]}]},
            "edges":[{"nodes":[0,1],"owners":[0,1],"points":[[0,0],[0,1]]}]}
    assert field_interleave.anchored_partition(data, {"median_adjacent_ratio":1.6}, {}) is None
